"""Run Google's real SDK against a fake local server. No AI service is contacted."""

import json
import time
from types import SimpleNamespace

import pytest
from google.genai import types
from pydantic import ValidationError

from app.ai_schemas import Answer
from app.config import DEFAULT_DATA_DIR
from app.gemini import (
    GEMINI_URL,
    GeminiEmbedder,
    GeminiLLM,
    GeminiQuotaError,
    GeminiRequestLimit,
    GeminiRequests,
    seconds_until_daily_reset,
)
from app.provider_errors import get_error_code
from app.usage import LLMError
from evaluation import run_comparison

from .conftest import make_settings
from .test_providers import Reply, fake_api  # noqa: F401

pytestmark = pytest.mark.mocked


def gemini_settings(tmp_path, **changes):
    values = {
        "llm_provider": "gemini",
        "llm_api_key": "fake",
        "embedding_provider": "gemini",
        "allow_external_ai": True,
        "gemini_no_billing_confirmed": True,
        **changes,
    }
    return make_settings(tmp_path, **values)


def use_fake_server(requests, fake_api):  # noqa: F811
    options = requests.client._api_client._http_options
    assert options.base_url == GEMINI_URL
    options.base_url = f"{fake_api.url}/"


@pytest.fixture
def llm(tmp_path, fake_api):  # noqa: F811
    llm = GeminiLLM(gemini_settings(tmp_path))
    use_fake_server(llm.requests, fake_api)
    return llm


def gemini_reply(text='{"text": "γεια"}', finish_reason="STOP"):
    return {
        "candidates": [
            {
                "content": {"role": "model", "parts": [{"text": text}]},
                "finishReason": finish_reason,
            }
        ],
        "usageMetadata": {
            "promptTokenCount": 12,
            "candidatesTokenCount": 3,
            "thoughtsTokenCount": 4,
        },
    }


def gemini_error(code, status, details=()):
    return {
        "error": {
            "code": code,
            "status": status,
            "message": "private details",
            "details": list(details),
        }
    }


def test_generate_uses_the_schema_and_counts_tokens(llm, fake_api):  # noqa: F811
    fake_api.reply = gemini_reply('{"evidence": "none", "statements": []}')

    assert llm.generate("Rules", "Question", Answer).evidence == "none"

    path, body = fake_api.requests[0]
    assert path.endswith("/models/gemini-3.5-flash-lite:generateContent")
    assert body["systemInstruction"]["parts"][0]["text"] == "Rules"
    assert body["contents"][0]["parts"][0]["text"] == "Question"
    assert body["generationConfig"]["responseMimeType"] == "application/json"
    assert "statements" in json.dumps(body["generationConfig"]["responseJsonSchema"])
    assert body["generationConfig"]["maxOutputTokens"] == 8000
    assert (llm.usage.input_tokens, llm.usage.output_tokens) == (12, 7)


@pytest.mark.parametrize(
    "reply",
    [gemini_reply(finish_reason="MAX_TOKENS"), gemini_reply("not JSON"), {"candidates": []}],
    ids=["too-long", "invalid-json", "blocked"],
)
def test_incomplete_answers_are_rejected(llm, fake_api, reply):  # noqa: F811
    fake_api.reply = reply
    with pytest.raises((LLMError, ValidationError)) as error:
        llm.generate("", "Hi", Reply)
    assert get_error_code(error.value) == "provider_response"


@pytest.mark.parametrize(
    ("quota_id", "is_daily", "expected"),
    [
        ("GenerateRequestsPerDayPerProjectPerModel-FreeTier", True, "free_tier_daily"),
        ("GenerateRequestsPerMinutePerProjectPerModel", False, "free_tier_minute"),
    ],
)
def test_quota_error_pauses_requests(
    llm,
    fake_api,  # noqa: F811
    quota_id,
    is_daily,
    expected,
):
    fake_api.status = 429
    details = [{"violations": [{"quotaId": quota_id}]}]
    fake_api.reply = gemini_error(429, "RESOURCE_EXHAUSTED", details)

    for _ in range(3):
        with pytest.raises(GeminiQuotaError) as error:
            llm.generate("", "Hi", Reply)
        assert get_error_code(error.value) == expected

    # Only the first request was sent: there were no retries, and the rest were paused.
    assert len(fake_api.requests) == 1
    remaining = llm.requests.paused_until - time.time()
    limit = seconds_until_daily_reset() if is_daily else 60
    assert remaining == pytest.approx(limit, abs=5)

    # Requests work again after the pause.
    llm.requests.paused_until = 0
    fake_api.status = 200
    fake_api.reply = gemini_reply()
    assert llm.generate("", "Hi", Reply).text == "γεια"


@pytest.mark.parametrize(
    ("code", "status", "details", "expected"),
    [
        (400, "INVALID_ARGUMENT", [{"reason": "API_KEY_INVALID"}], "provider_auth"),
        (400, "INVALID_ARGUMENT", [], "provider_request"),
        (400, "FAILED_PRECONDITION", [], "free_tier_unavailable"),
        (402, "PAYMENT_REQUIRED", [], "free_tier_unavailable"),
        (403, "PERMISSION_DENIED", [], "free_tier_unavailable"),
        (404, "NOT_FOUND", [], "provider_model"),
        (503, "UNAVAILABLE", [], "provider_unavailable"),
    ],
)
def test_other_errors_are_clear_and_not_retried(
    llm,
    fake_api,  # noqa: F811
    code,
    status,
    details,
    expected,
):
    fake_api.status = code
    fake_api.reply = gemini_error(code, status, details)
    with pytest.raises(Exception) as error:
        llm.generate("", "Hi", Reply)
    assert get_error_code(error.value) == expected
    assert len(fake_api.requests) == 1


def test_request_limit_stops_before_sending(llm, fake_api):  # noqa: F811
    fake_api.reply = gemini_reply()
    llm.requests.max_count = 1
    llm.generate("", "Hi", Reply)
    with pytest.raises(GeminiRequestLimit):
        llm.generate("", "Hi", Reply)
    assert len(fake_api.requests) == 1


class FakeClock:
    def __init__(self):
        self.now = 1000.0
        self.sleeps = []

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


@pytest.mark.parametrize(
    ("requests_per_minute", "tokens_per_minute", "quota_requests", "tokens"),
    [(2, 1_000, 1, 10), (100, 1_000, 1, 500), (20, 10_000, 10, 100)],
    ids=["requests", "tokens", "embedded-texts"],
)
def test_waits_for_request_and_token_limits(
    monkeypatch, requests_per_minute, tokens_per_minute, quota_requests, tokens
):
    clock = FakeClock()
    monkeypatch.setattr("app.gemini.time.monotonic", lambda: clock.now)
    monkeypatch.setattr("app.gemini.time.sleep", clock.sleep)
    requests = GeminiRequests("fake", requests_per_minute, tokens_per_minute)

    # Each case allows exactly two requests in the first minute.
    for _ in range(3):
        requests.send(lambda: "ok", tokens=tokens, quota_requests=quota_requests)

    assert sum(clock.sleeps) == pytest.approx(61)
    assert requests.count == 3


def test_request_above_the_minute_limit_is_not_sent():
    requests = GeminiRequests("fake", requests_per_minute=10, tokens_per_minute=100)
    with pytest.raises(LLMError):
        requests.send(lambda: pytest.fail("This was sent"), tokens=101)
    assert requests.count == 0


def test_each_text_gets_its_own_embedding(tmp_path, fake_api):  # noqa: F811
    fake_api.reply = {"embeddings": [{"values": [1, 0]}, {"values": [0, 1]}]}
    embedder = GeminiEmbedder(gemini_settings(tmp_path))
    use_fake_server(embedder.requests, fake_api)

    assert embedder.embed(["one", "δύο"]) == [[1, 0], [0, 1]]
    embedder.embed(["one", "δύο"], is_query=True)

    documents, queries = [body["requests"] for _, body in fake_api.requests]
    assert [item["content"]["parts"] for item in documents] == [
        [{"text": "title: none | text: one"}],
        [{"text": "title: none | text: δύο"}],
    ]
    assert queries[1]["content"]["parts"] == [{"text": "task: search result | query: δύο"}]
    assert documents[0]["outputDimensionality"] == 768

    # A single vector for several texts must be rejected.
    fake_api.reply = {"embeddings": [{"values": [1, 0]}]}
    with pytest.raises(LLMError):
        embedder.embed(["one", "two"])


def test_environment_variables_cannot_change_the_service(tmp_path, monkeypatch):
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "true")
    monkeypatch.setenv("GOOGLE_API_KEY", "another-key")
    monkeypatch.setenv("GOOGLE_GEMINI_BASE_URL", "https://example.com")

    requests = GeminiLLM(gemini_settings(tmp_path)).requests
    client = requests.client._api_client

    assert not client.vertexai
    assert client.api_key == "fake"
    assert client._http_options.base_url == GEMINI_URL
    assert client._http_options.retry_options == types.HttpRetryOptions(attempts=1)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"gemini_no_billing_confirmed": False}, "billing"),
        ({"allow_external_ai": False}, "ALLOW_EXTERNAL_AI"),
        ({"llm_api_key": ""}, "LLM_API_KEY"),
        ({"llm_model": "another-model"}, "only support"),
        ({"embedding_model": "another-model"}, "only support"),
        ({"data_dir": DEFAULT_DATA_DIR}, "DATA_DIR"),
        ({"data_dir": "data"}, "DATA_DIR"),
        ({"llm_provider": "openai", "llm_model": "paid"}, "cannot be combined"),
    ],
)
def test_unsafe_gemini_settings_are_rejected(tmp_path, changes, message):
    values = {"data_dir": tmp_path, **changes}
    data_dir = values.pop("data_dir")
    with pytest.raises(ValidationError, match=message):
        gemini_settings(data_dir, **values)


def test_one_gemini_key_is_enough(tmp_path):
    settings = gemini_settings(tmp_path)
    assert settings.embedding_api_key.get_secret_value() == "fake"
    assert settings.mode == "ai"
    assert settings.uses_external_ai is True


def test_evaluation_stops_at_quota_and_can_continue(
    tmp_path,
    fake_api,  # noqa: F811
    monkeypatch,
):
    """The fake server stops after one case, then the second run completes the rest."""

    def create_llm(settings):
        llm = GeminiLLM(settings)
        use_fake_server(llm.requests, fake_api)
        return llm

    def create_embedder(settings):
        embedder = GeminiEmbedder(settings)
        use_fake_server(embedder.requests, fake_api)
        return embedder

    plan = {
        "kind": "conversation",
        "reply": "Hello!",
        "queries": [],
        "whole_document": False,
        "document_numbers": [],
    }
    overview = {"filename": "test.pdf", "error": "provider_response"}
    monkeypatch.setattr(run_comparison, "create_llm", create_llm)
    monkeypatch.setattr(run_comparison, "create_embedder", create_embedder)
    monkeypatch.setattr(run_comparison, "index_samples", lambda *args: [])
    monkeypatch.setattr(run_comparison, "evaluate_overview", lambda *args: overview)
    monkeypatch.setattr(run_comparison, "WORK_DIR", tmp_path / "work")

    items = [
        {"group": "chat", "kind": "conversation", "turns": [text], "expected": []}
        for text in ("Hello", "Thanks")
    ]
    settings = gemini_settings(tmp_path / "data")
    path = tmp_path / "results" / "gemini.json"
    limits = SimpleNamespace(max_llm_requests=1, max_embedding_requests=1)
    fake_api.reply = gemini_reply(json.dumps(plan))

    first = run_comparison.run(settings, items, path, resume=True, limits=limits)
    assert (first["complete"], first["stopped_by"]) == (False, "request_limit")
    assert len(json.loads(path.read_text(encoding="utf-8"))["questions"]) == 1

    # A quota error must keep the completed case and stop after one request.
    fake_api.status = 429
    second = run_comparison.run(settings, items, path, resume=True, limits=limits)
    assert second["stopped_by"] == "free_tier_minute"
    assert len(second["questions"]) == 1
    assert len(fake_api.requests) == 2

    fake_api.status = 200
    last = run_comparison.run(settings, items, path, resume=True, limits=limits)
    assert last["complete"] is True
    assert last["overall"]["conversation_handled"] == 1
    assert last["usage"]["llm_requests"] == len(fake_api.requests) == 3

    # Do not use more quota after the evaluation is complete.
    with pytest.raises(SystemExit, match="already complete"):
        run_comparison.run(settings, items, path, resume=True, limits=limits)
    assert len(fake_api.requests) == 3
