import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    sha256 TEXT NOT NULL UNIQUE,
    page_count INTEGER NOT NULL,
    chunk_count INTEGER NOT NULL,
    removed_count INTEGER NOT NULL,
    embedding_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    overview TEXT
);
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    sources TEXT NOT NULL DEFAULT '[]',
    insufficient INTEGER NOT NULL DEFAULT 0,
    provider TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'documents',
    notes TEXT NOT NULL DEFAULT '[]'
);
"""

# Add these columns to databases created by older versions without changing their data.
NEW_COLUMNS = [
    ("documents", "overview", "TEXT"),
    ("messages", "provider", "TEXT NOT NULL DEFAULT ''"),
    ("messages", "kind", "TEXT NOT NULL DEFAULT 'documents'"),
    ("messages", "notes", "TEXT NOT NULL DEFAULT '[]'"),
]


def current_time() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, path: Path):
        self.path = path
        with self.connect() as connection:
            connection.executescript(SCHEMA)
            for table, column, definition in NEW_COLUMNS:
                columns = connection.execute(f"PRAGMA table_info({table})")
                if column not in {row["name"] for row in columns}:
                    connection.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    # Documents

    @staticmethod
    def _read_document(row: sqlite3.Row) -> dict:
        document = dict(row)
        document["overview"] = json.loads(row["overview"]) if row["overview"] else None
        return document

    def list_documents(self) -> list[dict]:
        with self.connect() as connection:
            rows = connection.execute("SELECT * FROM documents ORDER BY created_at DESC")
            return [self._read_document(row) for row in rows]

    def get_document(self, document_id: str) -> dict | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT * FROM documents WHERE id = ?", (document_id,)
            ).fetchone()
            return self._read_document(row) if row else None

    def document_exists(self, sha256: str) -> bool:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT 1 FROM documents WHERE sha256 = ?", (sha256,)
            ).fetchone()
            return row is not None

    def add_document(self, document: dict):
        with self.connect() as connection:
            connection.execute(
                """INSERT INTO documents
                (id, filename, sha256, page_count, chunk_count, removed_count,
                 embedding_id, created_at)
                VALUES (:id, :filename, :sha256, :page_count, :chunk_count,
                        :removed_count, :embedding_id, :created_at)""",
                {**document, "created_at": current_time()},
            )

    def update_document_index(self, document_id: str, index_info: dict):
        with self.connect() as connection:
            connection.execute(
                """UPDATE documents SET page_count = :page_count,
                chunk_count = :chunk_count, removed_count = :removed_count,
                embedding_id = :embedding_id WHERE id = :id""",
                {**index_info, "id": document_id},
            )

    def save_overview(self, document_id: str, overview: dict):
        with self.connect() as connection:
            connection.execute(
                "UPDATE documents SET overview = ? WHERE id = ?",
                (json.dumps(overview, ensure_ascii=False), document_id),
            )

    def delete_document(self, document_id: str):
        with self.connect() as connection:
            connection.execute("DELETE FROM documents WHERE id = ?", (document_id,))

    # Conversations

    def list_conversations(self) -> list[dict]:
        with self.connect() as connection:
            rows = connection.execute("SELECT * FROM conversations ORDER BY created_at DESC")
            return [dict(row) for row in rows]

    def create_conversation(self, title: str) -> dict:
        conversation = {"id": uuid4().hex, "title": title, "created_at": current_time()}
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO conversations VALUES (:id, :title, :created_at)", conversation
            )
        return conversation

    def conversation_exists(self, conversation_id: str) -> bool:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT 1 FROM conversations WHERE id = ?", (conversation_id,)
            ).fetchone()
            return row is not None

    def delete_conversation(self, conversation_id: str):
        with self.connect() as connection:
            connection.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))

    def list_messages(self, conversation_id: str) -> list[dict]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY id",
                (conversation_id,),
            )
            return [
                {
                    **dict(row),
                    "sources": json.loads(row["sources"]),
                    "insufficient": bool(row["insufficient"]),
                    "notes": json.loads(row["notes"]),
                }
                for row in rows
            ]

    def save_exchange(self, conversation_id: str, question: str, answer: dict):
        """Save the question and answer together, so a failed request saves neither."""
        sources = json.dumps(answer["sources"], ensure_ascii=False)
        notes = json.dumps(answer["notes"])
        with self.connect() as connection:
            connection.execute(
                """INSERT INTO messages (conversation_id, role, content, created_at)
                VALUES (?, 'user', ?, ?)""",
                (conversation_id, question, current_time()),
            )
            connection.execute(
                """INSERT INTO messages
                (conversation_id, role, content, sources, insufficient, provider,
                 kind, notes, created_at)
                VALUES (?, 'assistant', ?, ?, ?, ?, ?, ?, ?)""",
                (
                    conversation_id,
                    answer["content"],
                    sources,
                    answer["insufficient"],
                    answer["provider"],
                    answer["kind"],
                    notes,
                    current_time(),
                ),
            )
