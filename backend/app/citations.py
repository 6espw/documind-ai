"""Check the LLM's quotes before showing its statements."""

import re
from html import unescape

from .ai_schemas import Statement
from .injection_guard import REMOVED_TEXT, is_suspicious
from .text_utils import normalize
from .vector_store import SearchResult

CITATION = re.compile(r"\s*\[(\d+(?:\s*,\s*\d+)*)\]")
MIN_QUOTE_WORDS = 3


def words_only(text: str) -> str:
    return " ".join(re.findall(r"\w+", normalize(text)))


def is_valid_quote(quote: str, source_text: str) -> bool:
    """Accept only a continuous quote. Ignore case, accents and punctuation."""
    quote_words = words_only(quote)
    if len(quote_words.split()) < MIN_QUOTE_WORDS:
        return False
    if words_only(REMOVED_TEXT) in quote_words or is_suspicious(quote):
        return False
    # The extra spaces stop "20 days" from matching inside "120 days".
    return f" {quote_words} " in f" {words_only(source_text)} "


def add_source(sources: list[dict], result: SearchResult, quote: str) -> int:
    """Add a source once and return its citation number."""
    for source in sources:
        if (source["document_id"], source["page"], source["text"]) == (
            result.document_id,
            result.page,
            result.text,
        ):
            if quote not in source["quotes"]:
                source["quotes"].append(quote)
            return source["number"]

    number = len(sources) + 1
    sources.append(
        {
            "number": number,
            "document_id": result.document_id,
            "filename": result.filename,
            "page": result.page,
            "text": result.text,
            "quotes": [quote],
        }
    )
    return number


def verify_statements(
    statements: list[Statement], results: list[SearchResult], sources: list[dict]
) -> tuple[list[str], int]:
    """Return statements with a verified quote and the number removed.

    This proves that each quote is on the cited page. It cannot prove that the
    LLM understood the quote correctly.
    """
    verified = []
    removed_count = 0
    for statement in statements:
        # The backend adds citation numbers, so remove any written by the LLM.
        text = CITATION.sub("", statement.text).strip()
        numbers = []
        for citation in statement.citations:
            if not 1 <= citation.source <= len(results):
                continue
            result = results[citation.source - 1]
            # Source text is escaped in the prompt, so "&" may come back as "&amp;".
            quote = unescape(citation.quote).strip()
            if text and is_valid_quote(quote, result.text):
                number = add_source(sources, result, quote)
                if number not in numbers:
                    numbers.append(number)

        if numbers:
            verified.append(f"{text} " + "".join(f"[{number}]" for number in numbers))
        else:
            removed_count += 1
    return verified, removed_count
