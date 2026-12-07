import anthropic
import httpx2
import openai
from google.genai import errors as gemini_errors
from pydantic import ValidationError

from .gemini import GeminiQuotaError
from .usage import LLMError


def get_log_message(error: Exception) -> str:
    """Only include messages written by this app. Others may contain private text."""
    name = type(error).__name__
    return f"{name}: {error}" if isinstance(error, LLMError) else name


def get_error_code(error: Exception) -> str:
    """Return a safe error code. The frontend turns it into a helpful message."""
    if isinstance(error, GeminiQuotaError):
        return "free_tier_daily" if error.is_daily else "free_tier_minute"

    # Timeouts are also connection errors, so check for them first.
    if isinstance(
        error,
        (openai.APITimeoutError, anthropic.APITimeoutError, httpx2.TimeoutException),
    ):
        return "provider_timeout"
    if isinstance(
        error,
        (openai.APIConnectionError, anthropic.APIConnectionError, httpx2.TransportError),
    ):
        return "provider_unreachable"
    if isinstance(
        error,
        (
            LLMError,
            ValidationError,
            openai.LengthFinishReasonError,
            openai.ContentFilterFinishReasonError,
        ),
    ):
        return "provider_response"

    status = getattr(error, "status_code", None)
    if isinstance(error, gemini_errors.APIError):
        status = error.code
        if "API_KEY_INVALID" in str(error.details):
            return "provider_auth"
        # The project may need verification or billing, or may not have access.
        if status in (402, 403) or error.status == "FAILED_PRECONDITION":
            return "free_tier_unavailable"
    if status in (401, 403):
        return "provider_auth"
    if status == 404:
        return "provider_model"
    if status == 429:
        is_quota_error = getattr(error, "code", None) == "insufficient_quota"
        return "provider_quota" if is_quota_error else "provider_rate_limit"
    if status and status >= 500:
        return "provider_unavailable"
    if status:
        return "provider_request"
    return "processing_failed"
