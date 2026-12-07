import sqlite3

import pytest

from app.ai_schemas import Citation, Overview, Statement
from app.database import Database

from .conftest import ask, make_client, make_settings, upload


def test_upload_ask_and_restart(client, conversation_id, tmp_path):
    handbook = upload(client, "northwind-handbook.pdf").json()
    library = upload(client, "kanonismos-vivliothikis.pdf").json()
    document_ids = [handbook["id"], library["id"]]

    english = ask(client, conversation_id, "What is the daily meal limit?", document_ids).json()
    greek = ask(
        client, conversation_id, "Πόσα βιβλία μπορεί να δανειστεί ένα μέλος;", document_ids
    ).json()

    assert "45 euros" in english["content"]
    assert english["provider"] == "offline"
    assert (english["sources"][0]["filename"], english["sources"][0]["page"]) == (
        "northwind-handbook.pdf",
        3,
    )
    assert "έξι βιβλία" in greek["content"]
    assert greek["sources"][0]["page"] == 2

    restarted = make_client(make_settings(tmp_path))
    assert len(restarted.get("/api/documents").json()) == 2
    messages = restarted.get(f"/api/conversations/{conversation_id}/messages").json()
    assert [message["role"] for message in messages] == ["user", "assistant"] * 2
    assert messages[1]["sources"] == english["sources"]
    again = ask(restarted, conversation_id, "What is the daily meal limit?", document_ids)
    assert again.json()["sources"][0]["page"] == 3


def test_document_filter(client, conversation_id):
    upload(client, "northwind-handbook.pdf")
    sensor = upload(client, "helios-sensor-manual.pdf").json()

    answer = ask(client, conversation_id, "What is the daily meal limit?", [sensor["id"]])

    assert answer.json()["insufficient"] is True
    assert ask(client, conversation_id, "Any question", []).status_code == 422
    assert ask(client, conversation_id, "Any question", ["unknown"]).status_code == 422


def test_duplicate_and_deleted_documents(client, conversation_id, tmp_path):
    document = upload(client, "northwind-handbook.pdf").json()
    url = f"/api/documents/{document['id']}"

    assert upload(client, "northwind-handbook.pdf").status_code == 409
    pdf = client.get(f"{url}/file")
    assert pdf.content.startswith(b"%PDF-")
    assert pdf.headers["content-disposition"].startswith("inline")

    assert client.delete(url).status_code == 204
    assert client.get(f"{url}/file").status_code == 404
    assert list((tmp_path / "uploads").iterdir()) == []
    assert client.app.state.store.collection.count() == 0
    assert ask(client, conversation_id, "Leave?", [document["id"]]).status_code == 422
    assert upload(client, "northwind-handbook.pdf").status_code == 201


def test_failed_indexing_leaves_nothing_behind(client, tmp_path, monkeypatch):
    def fail(texts, is_query=False):
        raise RuntimeError("secret provider response")

    monkeypatch.setattr(client.app.state.embedder, "embed", fail)
    response = upload(client, "northwind-handbook.pdf")

    assert response.status_code == 502
    assert "secret" not in response.text
    assert client.get("/api/documents").json() == []
    assert list((tmp_path / "uploads").iterdir()) == []


def test_changed_embedding_model_requires_reindexing(client, conversation_id, monkeypatch):
    document = upload(client, "northwind-handbook.pdf").json()
    monkeypatch.setattr(client.app.state.embedder, "identifier", "new-model")

    assert client.get("/api/documents").json()[0]["needs_reindex"] is True
    question = "What is the daily meal limit?"
    assert ask(client, conversation_id, question, [document["id"]]).status_code == 422

    response = client.post(f"/api/documents/{document['id']}/reindex")
    assert response.json()["needs_reindex"] is False
    answer = ask(client, conversation_id, question, [document["id"]]).json()
    assert answer["sources"][0]["page"] == 3


def test_old_database_is_upgraded_without_losing_data(tmp_path):
    path = tmp_path / "old.db"
    connection = sqlite3.connect(path)
    connection.executescript(
        """
        CREATE TABLE documents (
            id TEXT PRIMARY KEY, filename TEXT NOT NULL, sha256 TEXT NOT NULL UNIQUE,
            page_count INTEGER NOT NULL, chunk_count INTEGER NOT NULL,
            removed_count INTEGER NOT NULL, embedding_id TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE conversations (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL,
            role TEXT NOT NULL, content TEXT NOT NULL,
            sources TEXT NOT NULL DEFAULT '[]', insufficient INTEGER NOT NULL DEFAULT 0,
            provider TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
        );
        INSERT INTO documents VALUES ('doc', 'old.pdf', 'hash', 2, 3, 0, 'hashing-v1', 'now');
        INSERT INTO conversations VALUES ('chat', 'Old chat', 'now');
        INSERT INTO messages (conversation_id, role, content, provider, created_at)
        VALUES ('chat', 'assistant', 'Old answer', 'offline', 'now');
        """
    )
    connection.close()

    Database(path)
    database = Database(path)  # Starting the app again must also work.

    assert database.get_document("doc")["filename"] == "old.pdf"
    assert database.get_document("doc")["overview"] is None
    message = database.list_messages("chat")[0]
    assert (message["content"], message["provider"]) == ("Old answer", "offline")
    assert (message["kind"], message["notes"]) == ("documents", [])


def test_overview_needs_an_ai_provider(client):
    document = upload(client, "northwind-handbook.pdf").json()
    url = f"/api/documents/{document['id']}/overview"
    assert client.post(url, json={"language": "en"}).status_code == 409


@pytest.mark.mocked
def test_overview_is_saved(tmp_path):
    settings = make_settings(
        tmp_path,
        llm_provider="openai",
        llm_model="mock-llm",
        llm_base_url="http://localhost:9/v1",
    )
    client = make_client(settings)
    document = upload(client, "northwind-handbook.pdf").json()
    quote = Citation(source=1, quote="24 days of annual leave")
    overview = Overview(
        summary=[Statement(text="Staff receive 24 days of leave.", citations=[quote])],
        key_points=[],
        suggested_questions=[],
    )
    client.app.state.llm.generate = lambda *args: overview

    url = f"/api/documents/{document['id']}/overview"
    assert client.post(url, json={"language": "en"}).status_code == 200

    saved = make_client(settings).get("/api/documents").json()[0]["overview"]
    assert saved["summary"] == "Staff receive 24 days of leave. [1]"
    assert saved["sources"][0]["page"] == 1


def test_delete_conversation(client, conversation_id):
    url = f"/api/conversations/{conversation_id}"
    assert client.delete(url).status_code == 204
    assert client.get(f"{url}/messages").status_code == 404


@pytest.mark.mocked
def test_failed_answer_is_not_saved_and_error_is_private(
    client, conversation_id, monkeypatch, caplog
):
    document = upload(client, "northwind-handbook.pdf").json()

    def fail(*args):
        raise RuntimeError("secret-key and document text")

    monkeypatch.setattr(client.app.state.llm, "answer", fail)
    response = ask(client, conversation_id, "What is the daily meal limit?", [document["id"]])

    assert response.status_code == 502
    assert "secret-key" not in response.text + caplog.text
    assert client.get(f"/api/conversations/{conversation_id}/messages").json() == []
