import pytest
from fastapi.testclient import TestClient

from app.config import BACKEND_DIR, Settings
from app.embeddings import HashingEmbedder
from app.main import create_app
from app.pdf_processing import Chunk
from app.vector_store import VectorStore

SAMPLES = BACKEND_DIR.parent / "samples" / "pdfs"


def make_settings(data_dir, **changes) -> Settings:
    # Set the providers here so a developer's .env cannot trigger paid API calls.
    values = {
        "data_dir": data_dir,
        "llm_provider": "offline",
        "llm_model": "",
        "llm_api_key": "",
        "llm_base_url": "",
        "llm_reasoning_effort": "",
        "llm_max_output_tokens": 8000,
        "embedding_provider": "hashing",
        "embedding_model": "",
        "embedding_api_key": "",
        "embedding_base_url": "",
        "allow_external_ai": False,
        "gemini_no_billing_confirmed": False,
        "min_similarity": None,
        "top_k": 5,
        **changes,
    }
    return Settings(_env_file=None, **values)


def make_client(settings: Settings) -> TestClient:
    return TestClient(create_app(settings), base_url="http://127.0.0.1")


def upload(client: TestClient, filename: str):
    content = (SAMPLES / filename).read_bytes()
    return client.post("/api/documents", files={"file": (filename, content)})


def ask(client: TestClient, conversation_id: str, question: str, document_ids: list[str]):
    return client.post(
        f"/api/conversations/{conversation_id}/messages",
        json={"question": question, "document_ids": document_ids},
    )


@pytest.fixture
def store(tmp_path):
    store = VectorStore(tmp_path / "chroma", HashingEmbedder())
    store.add_document(
        "en", "rules.pdf", [Chunk(1, "Parking is free."), Chunk(4, "Leave is 24 days.")]
    )
    store.add_document("el", "kanones.pdf", [Chunk(3, "Η άδεια διαρκεί 20 ημέρες.")])
    return store


@pytest.fixture
def client(tmp_path):
    return make_client(make_settings(tmp_path))


@pytest.fixture
def conversation_id(client):
    return client.post("/api/conversations", json={"title": "Test"}).json()["id"]
