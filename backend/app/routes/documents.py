import hashlib
import logging
import sqlite3
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from ..pdf_processing import PdfError
from ..provider_errors import get_error_code, get_log_message
from ..rag import create_overview, index_pdf

router = APIRouter(prefix="/api/documents")
logger = logging.getLogger(__name__)


class OverviewRequest(BaseModel):
    language: Literal["en", "el"]


def get_document_or_404(request: Request, document_id: str) -> dict:
    document = request.app.state.db.get_document(document_id)
    if not document:
        raise HTTPException(404, "Document not found.")
    return document


def get_pdf_path(request: Request, document_id: str) -> Path:
    # IDs are created by the server, so user file names never become paths.
    return request.app.state.upload_dir / f"{document_id}.pdf"


def public_document(document: dict, embedding_id: str) -> dict:
    return {
        "id": document["id"],
        "filename": document["filename"],
        "page_count": document["page_count"],
        "chunk_count": document["chunk_count"],
        "removed_count": document["removed_count"],
        "created_at": document["created_at"],
        "overview": document["overview"],
        "needs_reindex": document["embedding_id"] != embedding_id,
    }


def run_indexing(request: Request, pdf_bytes: bytes, document_id: str, filename: str) -> dict:
    state = request.app.state
    try:
        return index_pdf(pdf_bytes, document_id, filename, state.store, state.settings)
    except PdfError as error:
        raise HTTPException(422, str(error)) from error
    except Exception as error:
        # Provider errors can contain document text, so only log the error type.
        logger.error("Indexing failed: %s", get_log_message(error))
        raise HTTPException(502, get_error_code(error)) from error


@router.get("")
def list_documents(request: Request):
    embedding_id = request.app.state.embedder.identifier
    return [
        public_document(document, embedding_id)
        for document in request.app.state.db.list_documents()
    ]


@router.post("", status_code=201)
def upload_document(request: Request, file: UploadFile):
    state = request.app.state
    max_bytes = state.settings.max_upload_mb * 1024 * 1024
    pdf_bytes = file.file.read(max_bytes + 1)
    if len(pdf_bytes) > max_bytes:
        raise HTTPException(413, f"Files can be up to {state.settings.max_upload_mb} MB.")

    filename = (file.filename or "document.pdf").replace("\\", "/").split("/")[-1]
    filename = "".join(c for c in filename if c.isprintable())[:200] or "document.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(415, "Only PDF files are supported.")

    sha256 = hashlib.sha256(pdf_bytes).hexdigest()
    if state.db.document_exists(sha256):
        raise HTTPException(409, "This document has already been uploaded.")

    document_id = uuid4().hex
    path = get_pdf_path(request, document_id)
    try:
        index_info = run_indexing(request, pdf_bytes, document_id, filename)
        path.write_bytes(pdf_bytes)
        state.db.add_document(
            {"id": document_id, "filename": filename, "sha256": sha256, **index_info}
        )
    except sqlite3.IntegrityError as error:
        # The same PDF was uploaded at the same time. Remove this copy.
        path.unlink(missing_ok=True)
        state.store.delete_document(document_id)
        raise HTTPException(409, "This document has already been uploaded.") from error
    except Exception:
        # Do not leave a partly uploaded document behind.
        path.unlink(missing_ok=True)
        state.store.delete_document(document_id)
        raise

    return public_document(state.db.get_document(document_id), state.embedder.identifier)


@router.post("/{document_id}/reindex")
def reindex_document(request: Request, document_id: str):
    state = request.app.state
    document = get_document_or_404(request, document_id)
    path = get_pdf_path(request, document_id)
    if not path.exists():
        raise HTTPException(404, "The stored PDF is missing.")
    index_info = run_indexing(request, path.read_bytes(), document_id, document["filename"])
    state.db.update_document_index(document_id, index_info)
    return public_document(state.db.get_document(document_id), state.embedder.identifier)


@router.post("/{document_id}/overview")
def generate_overview(request: Request, document_id: str, body: OverviewRequest):
    state = request.app.state
    document = get_document_or_404(request, document_id)
    if state.settings.llm_provider == "offline":
        raise HTTPException(409, "Document overviews need an AI provider.")
    if document["embedding_id"] != state.embedder.identifier:
        raise HTTPException(409, "Reindex this document first.")

    try:
        overview = create_overview(document_id, body.language, state.store, state.llm)
    except Exception as error:
        logger.error("Overview failed: %s", get_log_message(error))
        raise HTTPException(502, get_error_code(error)) from error

    state.db.save_overview(document_id, overview)
    # The document may have been deleted while the overview was being created.
    document = get_document_or_404(request, document_id)
    return public_document(document, state.embedder.identifier)


@router.get("/{document_id}/file")
def view_document(request: Request, document_id: str):
    document = get_document_or_404(request, document_id)
    path = get_pdf_path(request, document_id)
    if not path.exists():
        raise HTTPException(404, "The stored PDF is missing.")
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=document["filename"],
        content_disposition_type="inline",
    )


@router.delete("/{document_id}", status_code=204)
def delete_document(request: Request, document_id: str):
    get_document_or_404(request, document_id)
    request.app.state.store.delete_document(document_id)
    get_pdf_path(request, document_id).unlink(missing_ok=True)
    request.app.state.db.delete_document(document_id)
