from anthropic import Anthropic
from openai import OpenAI
from pydantic import BaseModel

from .config import Settings
from .gemini import GeminiLLM
from .offline import OfflineAnswerer
from .usage import LLMError, Usage

MODELS_WITH_FALLBACK = {"claude-opus-5-5", "claude-sonnet-5-5", "claude-fable-5-2"}


class AnthropicLLM:
    name = "anthropic"

    def __init__(self, settings: Settings):
        self.model = settings.llm_model
        self.max_tokens = settings.llm_max_output_tokens
        self.usage = Usage()
        self.client = Anthropic(
            api_key=settings.llm_api_key.get_secret_value(), timeout=120, max_retries=1
        )

    def generate(
        self, system: str, prompt: str, response_model: type[BaseModel]
    ) -> BaseModel:
        request = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
            "output_format": response_model,
        }
        if self.model in MODELS_WITH_FALLBACK:
            # If the model declines, Anthropic can retry with another Claude model.
            response = self.client.beta.messages.parse(
                **request,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        else:
            response = self.client.messages.parse(**request)

        self.usage.add(response.usage.input_tokens, response.usage.output_tokens)
        if response.stop_reason != "end_turn" or response.parsed_output is None:
            raise LLMError(f"Unexpected stop reason: {response.stop_reason}")
        return response.parsed_output


class OpenAILLM:
    """Uses OpenAI or another compatible API that supports JSON schemas."""

    name = "openai"

    def __init__(self, settings: Settings):
        self.model = settings.llm_model
        self.max_tokens = settings.llm_max_output_tokens
        self.usage = Usage()
        # Some compatible APIs reject this option, so only send it when it is set.
        effort = settings.llm_reasoning_effort
        self.extra_options = {"reasoning_effort": effort} if effort else {}
        self.client = OpenAI(
            api_key=settings.llm_api_key.get_secret_value() or "not-needed",
            base_url=settings.llm_base_url,
            timeout=120,
            max_retries=1,
        )

    def generate(
        self, system: str, prompt: str, response_model: type[BaseModel]
    ) -> BaseModel:
        response = self.client.chat.completions.parse(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            response_format=response_model,
            max_completion_tokens=self.max_tokens,
            **self.extra_options,
        )
        if response.usage:
            self.usage.add(response.usage.prompt_tokens, response.usage.completion_tokens)
        else:
            self.usage.add(0, 0)

        choice = response.choices[0]
        if choice.finish_reason != "stop" or choice.message.parsed is None:
            raise LLMError(f"Unexpected finish reason: {choice.finish_reason}")
        return choice.message.parsed


def create_llm(settings: Settings):
    if settings.llm_provider == "gemini":
        return GeminiLLM(settings)
    if settings.llm_provider == "anthropic":
        return AnthropicLLM(settings)
    if settings.llm_provider == "openai":
        return OpenAILLM(settings)
    return OfflineAnswerer()
