"""Gemini answers and embeddings, with safe handling of free-tier limits."""

import json
import time
from datetime import datetime, timedelta
from threading import Lock
from zoneinfo import ZoneInfo

from google import genai
from google.genai import errors, types
from pydantic import BaseModel

from .config import Settings
from .usage import LLMError, Usage

GEMINI_URL = "https://generativelanguage.googleapis.com/"
EMBEDDING_DIMENSIONS = 768
EMBEDDING_BATCH_SIZE = 10
SHORT_PAUSE_SECONDS = 60
# One extra second allows for small timing differences with Google.
RATE_WINDOW_SECONDS = 61


class GeminiQuotaError(RuntimeError):
    def __init__(self, is_daily: bool):
        super().__init__("Gemini quota reached")
        self.is_daily = is_daily


class GeminiRequestLimit(RuntimeError):
    """The evaluation has used its own request limit."""


def estimate_tokens(text: str) -> int:
    """Use a high estimate, because Greek text needs more tokens than English."""
    return len(text) // 2 + 1


def seconds_until_daily_reset() -> float:
    """Google resets daily limits at midnight Pacific time."""
    now = datetime.now(ZoneInfo("America/Los_Angeles"))
    midnight = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return midnight.timestamp() - now.timestamp()


class GeminiRequests:
    """Sends one request at a time, within the limits for one model.

    The limits are kept in memory, so only run one copy of the app at a time.
    """

    def __init__(self, api_key: str, requests_per_minute: int, tokens_per_minute: int):
        self.requests_per_minute = requests_per_minute
        self.tokens_per_minute = tokens_per_minute
        self.recent = []  # Time, requests and estimated tokens
        # Set these here so environment variables cannot select Vertex AI or another
        # server. One attempt means the SDK never repeats a failed request.
        self.client = genai.Client(
            api_key=api_key,
            vertexai=False,
            http_options=types.HttpOptions(
                base_url=GEMINI_URL,
                timeout=120_000,  # milliseconds
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )
        self.lock = Lock()
        self.paused_until = 0.0
        self.pause_is_daily = False
        self.count = 0
        self.max_count = None  # Used by the evaluation and demo

    def _wait_for_capacity(self, requests: int, tokens: int):
        if requests > self.requests_per_minute or tokens > self.tokens_per_minute:
            raise LLMError("The request is larger than the limit for one minute")
        while True:
            now = time.monotonic()
            self.recent = [row for row in self.recent if now - row[0] < RATE_WINDOW_SECONDS]
            used_requests = sum(row[1] for row in self.recent)
            used_tokens = sum(row[2] for row in self.recent)
            if (
                used_requests + requests <= self.requests_per_minute
                and used_tokens + tokens <= self.tokens_per_minute
            ):
                self.recent.append((now, requests, tokens))
                return
            time.sleep(max(0.1, self.recent[0][0] + RATE_WINDOW_SECONDS - now))

    def send(self, method, *, tokens: int, quota_requests: int = 1, **arguments):
        with self.lock:
            if time.time() < self.paused_until:
                raise GeminiQuotaError(self.pause_is_daily)
            if self.max_count is not None and self.count >= self.max_count:
                raise GeminiRequestLimit

            self._wait_for_capacity(quota_requests, tokens)
            self.count += 1
            try:
                return method(**arguments)
            except errors.APIError as error:
                if error.code != 429:
                    raise
                self._pause(error)
                raise GeminiQuotaError(self.pause_is_daily) from error

    def _pause(self, error: errors.APIError):
        # Google does not document a field for the limit type, but the name of a
        # daily limit can contain "PerDay". Use a short pause if it does not.
        self.pause_is_daily = "perday" in str(error.details).lower()
        seconds = seconds_until_daily_reset() if self.pause_is_daily else SHORT_PAUSE_SECONDS
        self.paused_until = time.time() + seconds


class GeminiLLM:
    name = "gemini"

    def __init__(self, settings: Settings):
        self.model = settings.llm_model
        self.max_tokens = settings.llm_max_output_tokens
        self.thinking_level = settings.llm_reasoning_effort
        self.usage = Usage()
        self.requests = GeminiRequests(
            settings.llm_api_key.get_secret_value(),
            settings.gemini_llm_rpm,
            settings.gemini_llm_tpm,
        )

    def generate(
        self, system: str, prompt: str, response_model: type[BaseModel]
    ) -> BaseModel:
        schema = response_model.model_json_schema()
        config = types.GenerateContentConfig(
            system_instruction=system,
            max_output_tokens=self.max_tokens,
            response_mime_type="application/json",
            response_json_schema=schema,
        )
        if self.thinking_level:
            config.thinking_config = types.ThinkingConfig(
                thinking_level=self.thinking_level.upper()
            )

        response = self.requests.send(
            self.requests.client.models.generate_content,
            tokens=estimate_tokens(system + prompt + json.dumps(schema)),
            model=self.model,
            contents=prompt,
            config=config,
        )
        if usage := response.usage_metadata:
            output_tokens = (usage.candidates_token_count or 0) + (
                usage.thoughts_token_count or 0
            )
            self.usage.add(usage.prompt_token_count or 0, output_tokens)
        else:
            self.usage.add(0, 0)

        # There are no candidates when Google blocks the prompt.
        if not response.candidates:
            raise LLMError("Gemini returned no answer")
        finish_reason = response.candidates[0].finish_reason
        if finish_reason != types.FinishReason.STOP or not response.text:
            raise LLMError(f"Unexpected finish reason: {finish_reason}")
        return response_model.model_validate_json(response.text)


class GeminiEmbedder:
    # Useful matches between languages can have low scores, so do not add a limit.
    default_min_similarity = 0.0

    def __init__(self, settings: Settings):
        self.model = settings.embedding_model
        self.identifier = f"gemini:{self.model}:{EMBEDDING_DIMENSIONS}"
        self.requests = GeminiRequests(
            settings.embedding_api_key.get_secret_value(),
            settings.gemini_embedding_rpm,
            settings.gemini_embedding_tpm,
        )

    def embed(self, texts: list[str], is_query: bool = False) -> list[list[float]]:
        # gemini-embedding-2 uses these prefixes for search.
        prefix = "task: search result | query: " if is_query else "title: none | text: "
        vectors = []
        for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
            batch = [prefix + text for text in texts[start : start + EMBEDDING_BATCH_SIZE]]
            # Without a separate Content for each text, Gemini combines the whole
            # list into one vector.
            contents = [types.Content(parts=[types.Part(text=text)]) for text in batch]
            response = self.requests.send(
                self.requests.client.models.embed_content,
                tokens=sum(estimate_tokens(text) for text in batch),
                # Google may count each text as a request.
                quota_requests=len(batch),
                model=self.model,
                contents=contents,
                config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIMENSIONS),
            )
            embeddings = response.embeddings or []
            if len(embeddings) != len(batch):
                raise LLMError("Gemini returned the wrong number of embeddings")
            vectors.extend(embedding.values for embedding in embeddings)
        return vectors
