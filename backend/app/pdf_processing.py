import logging
import re
import unicodedata
from dataclasses import dataclass
from io import BytesIO

from pypdf import PdfReader

from .injection_guard import remove_suspicious_text
from .text_utils import split_sentences

logger = logging.getLogger(__name__)
MAX_TEXT_LENGTH = 2_000_000


class PdfError(ValueError):
    """The PDF cannot be used. The message is safe to show to the user."""


@dataclass
class Page:
    number: int
    text: str


@dataclass
class Chunk:
    page: int
    text: str


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    # Invisible formatting characters can hide instructions from the filter.
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    return " ".join(text.split())


def extract_pages(pdf_bytes: bytes, max_pages: int) -> tuple[list[Page], int, int]:
    """Return pages that contain text, total pages and removed passages."""
    if not pdf_bytes.startswith(b"%PDF-"):
        raise PdfError("The file is not a valid PDF.")

    pages = []
    removed_count = 0
    text_length = 0
    try:
        reader = PdfReader(BytesIO(pdf_bytes))
        if reader.is_encrypted:
            raise PdfError("Password-protected PDFs are not supported.")
        total_pages = len(reader.pages)
        if total_pages > max_pages:
            raise PdfError(f"The PDF has more than {max_pages} pages.")

        for number, pdf_page in enumerate(reader.pages, start=1):
            text = clean_text(pdf_page.extract_text() or "")
            text_length += len(text)
            if text_length > MAX_TEXT_LENGTH:
                raise PdfError("The PDF contains too much text.")
            text, page_removed = remove_suspicious_text(text)
            removed_count += page_removed
            if text:
                pages.append(Page(number, text))
    except PdfError:
        raise
    except Exception as error:
        # pypdf can raise many different errors for damaged files.
        logger.warning("Could not read PDF: %s", type(error).__name__)
        raise PdfError("The PDF is damaged or cannot be read.") from error

    if not pages:
        raise PdfError("No text was found. Scanned PDFs need OCR before uploading.")
    return pages, total_pages, removed_count


def split_long_sentence(sentence: str, size: int) -> list[str]:
    parts = []
    while len(sentence) > size:
        cut = sentence.rfind(" ", 1, size + 1)
        if cut == -1:
            cut = size
        parts.append(sentence[:cut].strip())
        sentence = sentence[cut:].strip()
    if sentence:
        parts.append(sentence)
    return parts


def split_text(text: str, size: int, overlap: int) -> list[str]:
    sentences = []
    for sentence in split_sentences(text):
        sentences.extend(split_long_sentence(sentence, size))

    chunks = []
    current = ""
    for sentence in sentences:
        if current and len(current) + len(sentence) + 1 > size:
            chunks.append(current)
            # Start the overlap at a word and make sure the new chunk still fits.
            available = min(overlap, size - len(sentence) - 1)
            tail = current[-available:] if available > 0 else ""
            current = tail.partition(" ")[2]
        current = f"{current} {sentence}".strip()
    if current:
        chunks.append(current)
    return chunks


def create_chunks(pages: list[Page], size: int, overlap: int) -> list[Chunk]:
    """Split each page separately, so every chunk has exactly one page number."""
    return [
        Chunk(page.number, text)
        for page in pages
        for text in split_text(page.text, size, overlap)
    ]
