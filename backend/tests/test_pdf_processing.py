from io import BytesIO

import pytest
from pypdf import PdfReader, PdfWriter

from app.pdf_processing import Page, PdfError, create_chunks, extract_pages, split_text

from .conftest import SAMPLES


def make_blank_pdf(page_count=1, password=None) -> bytes:
    writer = PdfWriter()
    for _ in range(page_count):
        writer.add_blank_page(200, 200)
    if password:
        writer.encrypt(password, algorithm="RC4-128")
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


@pytest.mark.parametrize(
    ("filename", "page_number", "expected_text"),
    [
        ("northwind-handbook.pdf", 3, "daily meal limit is 45 euros"),
        ("kanonismos-vivliothikis.pdf", 2, "έως έξι βιβλία ταυτόχρονα"),
    ],
)
def test_extracts_english_and_greek_text_with_pages(filename, page_number, expected_text):
    pages, page_count, _ = extract_pages((SAMPLES / filename).read_bytes(), 300)

    assert page_count == 4
    assert [page.number for page in pages] == [1, 2, 3, 4]
    assert expected_text in pages[page_number - 1].text


def test_blank_pages_do_not_change_page_numbers():
    writer = PdfWriter()
    writer.add_blank_page(200, 200)
    writer.add_page(PdfReader(SAMPLES / "northwind-handbook.pdf").pages[0])
    output = BytesIO()
    writer.write(output)

    pages, page_count, _ = extract_pages(output.getvalue(), 300)

    assert page_count == 2
    assert [page.number for page in pages] == [2]


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (b"not a pdf", "not a valid PDF"),
        (b"%PDF-1.7 damaged", "damaged"),
        (make_blank_pdf(), "No text"),
        (make_blank_pdf(page_count=4), "more than 3 pages"),
        (make_blank_pdf(password="secret"), "Password-protected"),
    ],
    ids=["not-pdf", "damaged", "blank", "too-long", "encrypted"],
)
def test_rejects_unusable_pdfs(content, message):
    with pytest.raises(PdfError, match=message):
        extract_pages(content, max_pages=3)


def test_chunks_have_one_page_and_stay_within_the_size_limit():
    pages = [Page(2, "First page sentence. " * 40), Page(5, "x" * 700)]

    chunks = create_chunks(pages, size=300, overlap=60)

    assert {chunk.page for chunk in chunks} == {2, 5}
    assert all(0 < len(chunk.text) <= 300 for chunk in chunks)
    assert all("x" not in chunk.text for chunk in chunks if chunk.page == 2)


def test_chunks_overlap_without_losing_text():
    sentences = [f"Sentence number {number} has some text." for number in range(12)]

    chunks = split_text(" ".join(sentences), size=160, overlap=40)

    assert all(any(sentence in chunk for chunk in chunks) for sentence in sentences)
    assert chunks[0].split()[-1] in chunks[1].split()[:8]
