import hashlib
from dataclasses import dataclass
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from .pdf_processing import Chunk


@dataclass
class SearchResult:
    document_id: str
    filename: str
    page: int
    text: str
    similarity: float = 0.0


class VectorStore:
    def __init__(self, path: Path, embedder):
        self.embedder = embedder
        self.client = chromadb.PersistentClient(
            path=str(path), settings=ChromaSettings(anonymized_telemetry=False)
        )
        # Different embedding models cannot share the same vector collection.
        suffix = hashlib.sha256(embedder.identifier.encode()).hexdigest()[:16]
        self.collection = self.client.get_or_create_collection(
            name=f"chunks-{suffix}",
            metadata={"hnsw:space": "cosine"},
            embedding_function=None,
        )

    def add_document(self, document_id: str, filename: str, chunks: list[Chunk]):
        # Create the new vectors first. If that fails, the old ones are kept.
        vectors = self.embedder.embed([chunk.text for chunk in chunks])
        self.collection.delete(where={"document_id": document_id})
        for start in range(0, len(chunks), 500):
            batch = chunks[start : start + 500]
            self.collection.upsert(
                ids=[f"{document_id}:{start + i}" for i in range(len(batch))],
                embeddings=vectors[start : start + 500],
                documents=[chunk.text for chunk in batch],
                metadatas=[
                    {"document_id": document_id, "filename": filename, "page": chunk.page}
                    for chunk in batch
                ],
            )

    def search(self, query: str, document_ids: list[str], limit: int) -> list[SearchResult]:
        return self.search_many([query], document_ids, limit)[0]

    def search_many(
        self, queries: list[str], document_ids: list[str], limit: int
    ) -> list[list[SearchResult]]:
        """Return one list of results for each query."""
        if not document_ids:
            return [[] for _ in queries]
        result = self.collection.query(
            query_embeddings=self.embedder.embed(queries, is_query=True),
            n_results=limit,
            where={"document_id": {"$in": document_ids}},
            include=["documents", "metadatas", "distances"],
        )
        return [
            [
                self._create_result(text, metadata, similarity=1 - distance)
                for text, metadata, distance in zip(texts, metadatas, distances)
            ]
            for texts, metadatas, distances in zip(
                result["documents"], result["metadatas"], result["distances"]
            )
        ]

    def get_chunks(self, document_id: str) -> list[SearchResult]:
        """Return all chunks from a document in their original order."""
        result = self.collection.get(
            where={"document_id": document_id}, include=["documents", "metadatas"]
        )
        rows = zip(result["ids"], result["documents"], result["metadatas"])
        # Chunk IDs end with their position, for example "document-id:12".
        ordered = sorted(rows, key=lambda row: int(row[0].rsplit(":", 1)[1]))
        return [self._create_result(text, metadata) for _, text, metadata in ordered]

    @staticmethod
    def _create_result(text: str, metadata: dict, similarity: float = 0.0) -> SearchResult:
        return SearchResult(
            document_id=metadata["document_id"],
            filename=metadata["filename"],
            page=metadata["page"],
            text=text,
            similarity=similarity,
        )

    def delete_document(self, document_id: str):
        """Delete vectors from every collection, including older embedding models."""
        for collection in self.client.list_collections():
            collection.delete(where={"document_id": document_id})
