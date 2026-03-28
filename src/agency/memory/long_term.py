"""Long-term vector memory backed by ChromaDB.

Stores text chunks with embeddings so the agent can retrieve relevant
information semantically (RAG — Retrieval-Augmented Generation).

ChromaDB runs fully in-process (no server required).
Data is persisted to disk at settings.chroma_path.

Usage:
    from agency.memory.long_term import VectorMemory

    mem = VectorMemory(collection="my_agent")
    mem.add("The capital of France is Paris.", metadata={"source": "geography"})
    results = mem.search("What is France's capital?", k=3)
    for r in results:
        print(r["document"], r["distance"])
"""

import uuid
from pathlib import Path
from typing import Any

import chromadb

from agency.config import settings


class VectorMemory:
    """Semantic memory store backed by a ChromaDB collection."""

    def __init__(self, collection: str = "default") -> None:
        path = Path(settings.chroma_path)
        path.mkdir(parents=True, exist_ok=True)

        self._client = chromadb.PersistentClient(path=str(path))
        self._collection = self._client.get_or_create_collection(name=collection)

    def add(
        self,
        text: str,
        doc_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        """Store a text chunk.

        Args:
            text: The text to embed and store.
            doc_id: Optional stable ID. Auto-generated (UUID) if not provided.
            metadata: Optional key-value metadata attached to this document.

        Returns:
            The document ID.
        """
        doc_id = doc_id or str(uuid.uuid4())
        self._collection.add(
            documents=[text],
            ids=[doc_id],
            metadatas=[metadata or {}],
        )
        return doc_id

    def search(self, query: str, k: int = 5) -> list[dict[str, Any]]:
        """Retrieve the k most semantically similar documents.

        Args:
            query: The search query text.
            k: Number of results to return.

        Returns:
            List of dicts with keys: "document", "id", "metadata", "distance".
        """
        results = self._collection.query(query_texts=[query], n_results=k)

        output: list[dict[str, Any]] = []
        if not results["documents"]:
            return output

        for doc, doc_id, meta, dist in zip(
            results["documents"][0],
            results["ids"][0],
            results["metadatas"][0],  # type: ignore[index]
            results["distances"][0],  # type: ignore[index]
        ):
            output.append(
                {
                    "document": doc,
                    "id": doc_id,
                    "metadata": meta,
                    "distance": dist,
                }
            )
        return output

    def delete(self, doc_id: str) -> None:
        """Remove a document by ID."""
        self._collection.delete(ids=[doc_id])

    def count(self) -> int:
        """Return total number of stored documents."""
        return self._collection.count()

    def clear(self) -> None:
        """Delete all documents in this collection."""
        self._client.delete_collection(self._collection.name)
        self._collection = self._client.get_or_create_collection(name=self._collection.name)
