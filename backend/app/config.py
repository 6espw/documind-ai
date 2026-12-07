from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIST = BACKEND_DIR.parent / "frontend" / "dist"
OPENAI_URL = "https://api.openai.com/v1"
DEFAULT_DATA_DIR = BACKEND_DIR / "data"

# Google listed these models as free on 1 December 2026. Check its pricing page again
# before changing them: https://ai.google.dev/gemini-api/docs/pricing
GEMINI_LLM = "gemini-3.5-flash-lite"
GEMINI_EMBEDDING = "gemini-embedding-2"


def is_local_url(url: str) -> bool:
    return urlparse(url).hostname in {"localhost", "127.0.0.1", "::1"}


class Settings(BaseSettings):
    # hide_input_in_errors keeps API keys out of validation error messages.
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env", extra="ignore", hide_input_in_errors=True
    )

    data_dir: Path = DEFAULT_DATA_DIR

    llm_provider: Literal["offline", "gemini", "anthropic", "openai"] = "offline"
    llm_model: str = ""
    llm_api_key: SecretStr = SecretStr("")
    llm_base_url: str = ""
    llm_reasoning_effort: str = ""
    llm_max_output_tokens: int = Field(default=8000, ge=500, le=32000)

    embedding_provider: Literal["hashing", "gemini", "openai"] = "hashing"
    embedding_model: str = ""
    embedding_api_key: SecretStr = SecretStr("")
    embedding_base_url: str = ""

    allow_external_ai: bool = False
    gemini_no_billing_confirmed: bool = False
    # These defaults are 80% of this project's limits: 15 requests and 250,000 tokens
    # per minute for answers, and 100 requests and 30,000 tokens for embeddings.
    gemini_llm_rpm: int = Field(default=12, ge=1)
    gemini_llm_tpm: int = Field(default=200_000, ge=1)
    gemini_embedding_rpm: int = Field(default=80, ge=10)
    gemini_embedding_tpm: int = Field(default=24_000, ge=1)
    min_similarity: float | None = Field(default=None, ge=0, le=1)
    top_k: int = Field(default=5, ge=1, le=20)

    chunk_size: int = Field(default=900, ge=200, le=4000)
    chunk_overlap: int = Field(default=150, ge=0, le=500)
    max_upload_mb: int = Field(default=20, ge=1, le=100)
    max_pages: int = Field(default=300, ge=1)

    @property
    def llm_is_external(self) -> bool:
        if self.llm_provider == "offline":
            return False
        if self.llm_provider in ("anthropic", "gemini"):
            return True
        return not is_local_url(self.llm_base_url)

    @property
    def embedding_is_external(self) -> bool:
        if self.embedding_provider == "gemini":
            return True
        return self.embedding_provider == "openai" and not is_local_url(
            self.embedding_base_url
        )

    @property
    def uses_gemini(self) -> bool:
        return "gemini" in (self.llm_provider, self.embedding_provider)

    @property
    def uses_external_ai(self) -> bool:
        return self.llm_is_external or self.embedding_is_external

    @property
    def mode(self) -> str:
        """Real AI mode needs both an LLM and semantic embeddings."""
        has_llm = self.llm_provider != "offline"
        has_semantic_search = self.embedding_provider != "hashing"
        if has_llm and has_semantic_search:
            return "ai"
        return "mixed" if has_llm or has_semantic_search else "offline"

    @field_validator("data_dir")
    @classmethod
    def make_data_dir_absolute(cls, path: Path) -> Path:
        return (BACKEND_DIR / path).resolve()

    @model_validator(mode="after")
    def check_gemini_settings(self):
        if not self.uses_gemini:
            return self

        # Both models use the same key, so the second setting can stay empty.
        if self.llm_provider == self.embedding_provider == "gemini":
            if not self.embedding_api_key.get_secret_value():
                self.embedding_api_key = self.llm_api_key
        if self.llm_provider == "gemini":
            self.llm_model = self.llm_model or GEMINI_LLM
            if self.llm_model != GEMINI_LLM:
                raise ValueError(f"Gemini answers only support {GEMINI_LLM}")
        if self.embedding_provider == "gemini":
            self.embedding_model = self.embedding_model or GEMINI_EMBEDDING
            if self.embedding_model != GEMINI_EMBEDDING:
                raise ValueError(f"Gemini embeddings only support {GEMINI_EMBEDDING}")

        if {"openai", "anthropic"} & {self.llm_provider, self.embedding_provider}:
            raise ValueError("Gemini free-tier mode cannot be combined with other AI providers")
        # The API does not show whether billing is on, so the user must check it.
        if not self.gemini_no_billing_confirmed:
            raise ValueError(
                "Check that billing is off for your Gemini project, "
                "then set GEMINI_NO_BILLING_CONFIRMED=true."
            )
        # This keeps documents and conversations from other modes away from Gemini.
        if self.data_dir == DEFAULT_DATA_DIR.resolve():
            raise ValueError("Gemini needs a separate data folder. Set DATA_DIR=data-gemini.")
        return self

    @model_validator(mode="after")
    def check_provider_settings(self):
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE")

        if self.llm_provider == "anthropic":
            self.llm_model = self.llm_model or "claude-opus-5-5"
        elif self.llm_provider == "openai":
            self.llm_base_url = self.llm_base_url or OPENAI_URL
            if not self.llm_model:
                raise ValueError("LLM_MODEL is required for the openai provider")

        if self.embedding_provider == "openai":
            self.embedding_base_url = self.embedding_base_url or OPENAI_URL
            if not self.embedding_model:
                raise ValueError("EMBEDDING_MODEL is required for the openai provider")

        if self.uses_external_ai and not self.allow_external_ai:
            raise ValueError(
                "The selected provider sends text outside this computer. "
                "Set ALLOW_EXTERNAL_AI=true to allow it."
            )
        if self.llm_is_external and not self.llm_api_key.get_secret_value():
            raise ValueError("LLM_API_KEY is required for this provider")
        if self.embedding_is_external and not self.embedding_api_key.get_secret_value():
            raise ValueError("EMBEDDING_API_KEY is required for this provider")
        return self
