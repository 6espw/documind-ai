"""Run the real SDKs against a fake local server. No AI service is contacted."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest
from pydantic import BaseModel

from app.embeddings import OpenAIEmbedder
from app.llm import AnthropicLLM, OpenAILLM
from app.provider_errors import get_error_code
from app.usage import LLMError

from .conftest import make_settings

pytestmark = pytest.mark.mocked


class Reply(BaseModel):
    text: str


@pytest.fixture
def fake_api():
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers["Content-Length"])
            self.server.requests.append((self.path, json.loads(self.rfile.read(length))))
            body = json.dumps(self.server.reply).encode()
            self.send_response(self.server.status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.requests = []
    server.reply = {}
    server.status = 200
    server.url = f"http://127.0.0.1:{server.server_port}"
    thread = Thread(target=server.serve_forever)
    thread.start()
    yield server
    server.shutdown()
    thread.join()
    server.server_close()


def make_anthropic(tmp_path, fake_api, model):
    settings = make_settings(
        tmp_path,
        llm_provider="anthropic",
        llm_model=model,
        llm_api_key="fake",
        allow_external_ai=True,
    )
    llm = AnthropicLLM(settings)
    llm.client = llm.client.with_options(base_url=fake_api.url, max_retries=0)
    return llm


def make_openai(tmp_path, fake_api, **changes):
    settings = make_settings(
        tmp_path,
        llm_provider="openai",
        llm_model="test-model",
        llm_base_url=f"{fake_api.url}/v1",
        **changes,
    )
    llm = OpenAILLM(settings)
    llm.client = llm.client.with_options(max_retries=0)
    return llm


def anthropic_reply(stop_reason="end_turn"):
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": "test",
        "content": [{"type": "text", "text": '{"text": "γεια"}'}],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 12, "output_tokens": 3},
    }


def openai_reply(content='{"text": "γεια"}', finish_reason="stop"):
    message = {"role": "assistant", "content": content}
    return {
        "id": "test",
        "object": "chat.completion",
        "created": 1,
        "model": "test-model",
        "choices": [{"index": 0, "message": message, "finish_reason": finish_reason}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 3, "total_tokens": 15},
    }


@pytest.mark.parametrize(
    ("model", "has_fallback"), [("claude-opus-5-5", True), ("another-model", False)]
)
def test_anthropic_request(tmp_path, fake_api, model, has_fallback):
    fake_api.reply = anthropic_reply()
    llm = make_anthropic(tmp_path, fake_api, model)

    assert llm.generate("Rules", "Question", Reply) == Reply(text="γεια")

    path, body = fake_api.requests[0]
    assert path.startswith("/v1/messages")
    assert (body["model"], body["system"]) == (model, "Rules")
    assert body["messages"] == [{"role": "user", "content": "Question"}]
    assert "json_schema" in json.dumps(body)
    assert body.get("fallbacks") == ("default" if has_fallback else None)
    assert (llm.usage.input_tokens, llm.usage.output_tokens) == (12, 3)


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_anthropic_incomplete_answer_is_rejected(tmp_path, fake_api, stop_reason):
    fake_api.reply = anthropic_reply(stop_reason)
    with pytest.raises(LLMError):
        make_anthropic(tmp_path, fake_api, "claude-opus-5-5").generate("", "Hi", Reply)


def test_openai_request(tmp_path, fake_api):
    fake_api.reply = openai_reply()
    llm = make_openai(tmp_path, fake_api, llm_reasoning_effort="low")

    assert llm.generate("Rules", "Question", Reply) == Reply(text="γεια")

    path, body = fake_api.requests[0]
    assert path == "/v1/chat/completions"
    assert body["messages"][0] == {"role": "system", "content": "Rules"}
    assert body["response_format"]["type"] == "json_schema"
    assert body["max_completion_tokens"] == 8000
    assert body["reasoning_effort"] == "low"
    assert (llm.usage.input_tokens, llm.usage.output_tokens) == (12, 3)


def test_reasoning_effort_is_only_sent_when_set(tmp_path, fake_api):
    fake_api.reply = openai_reply()
    make_openai(tmp_path, fake_api).generate("", "Hi", Reply)
    assert "reasoning_effort" not in fake_api.requests[0][1]


@pytest.mark.parametrize(
    "reply",
    [openai_reply(finish_reason="length"), openai_reply(content="not JSON")],
    ids=["too-long", "invalid-json"],
)
def test_openai_incomplete_answer_is_rejected(tmp_path, fake_api, reply):
    fake_api.reply = reply
    with pytest.raises(Exception) as error:
        make_openai(tmp_path, fake_api).generate("", "Hi", Reply)
    assert get_error_code(error.value) == "provider_response"


@pytest.mark.parametrize(
    ("status", "error_code", "expected"),
    [
        (401, "invalid_api_key", "provider_auth"),
        (404, "model_not_found", "provider_model"),
        (429, "insufficient_quota", "provider_quota"),
        (429, "rate_limit_exceeded", "provider_rate_limit"),
        (400, "invalid_request", "provider_request"),
        (503, "server_error", "provider_unavailable"),
    ],
)
def test_provider_errors_have_safe_codes(tmp_path, fake_api, status, error_code, expected):
    fake_api.status = status
    fake_api.reply = {"error": {"message": "private details", "code": error_code}}
    with pytest.raises(Exception) as error:
        make_openai(tmp_path, fake_api).generate("", "Hi", Reply)
    assert get_error_code(error.value) == expected


def test_unreachable_provider_has_a_safe_code(tmp_path, fake_api):
    llm = make_openai(tmp_path, fake_api)
    llm.client = llm.client.with_options(base_url="http://127.0.0.1:1/v1")
    with pytest.raises(Exception) as error:
        llm.generate("", "Hi", Reply)
    assert get_error_code(error.value) in {"provider_unreachable", "provider_timeout"}


def test_openai_embedding_request(tmp_path, fake_api):
    fake_api.reply = {
        "object": "list",
        "model": "local-model",
        "data": [{"object": "embedding", "index": 0, "embedding": [0.5, 0.25]}],
        "usage": {"prompt_tokens": 1, "total_tokens": 1},
    }
    settings = make_settings(
        tmp_path,
        embedding_provider="openai",
        embedding_model="local-model",
        embedding_base_url=f"{fake_api.url}/v1",
    )
    embedder = OpenAIEmbedder(settings)

    assert embedder.embed(["γεια"]) == [[0.5, 0.25]]
    assert embedder.input_tokens == 1
    path, body = fake_api.requests[0]
    assert path == "/v1/embeddings"
    assert body["input"] == ["γεια"]
