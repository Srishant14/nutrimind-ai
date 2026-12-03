"""
RAG Pipeline — Retrieval-Augmented Generation for Nutrition Knowledge.

Embedding: IBM Granite (falls back to sentence-transformers)
Vector Store: ChromaDB (local persistent)
Sources: ICMR-NIN guidelines, WHO guidance, USDA data, curated nutrition docs
"""
from __future__ import annotations

import os
from typing import Optional
import structlog

from app.core.config import settings
from app.core.granite_client import get_embedding

log = structlog.get_logger()

_collection = None
COLLECTION_NAME = "nutrimind_nutrition"


def _get_collection():
    """Lazily initialize ChromaDB collection."""
    global _collection
    if _collection is not None:
        return _collection

    try:
        import chromadb
        from chromadb.config import Settings as ChromaSettings

        os.makedirs(settings.chroma_db_path, exist_ok=True)
        client = chromadb.PersistentClient(
            path=settings.chroma_db_path,
        )

        # Use a custom embedding function that calls our granite_client
        from chromadb import EmbeddingFunction

        class GraniteEmbeddingFn(EmbeddingFunction):
            def __call__(self, input: list[str]) -> list[list[float]]:
                return [get_embedding(text) for text in input]

            def name(self) -> str:
                return "granite_embedding"

        _collection = client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=GraniteEmbeddingFn(),
            metadata={"hnsw:space": "cosine"},
        )
        log.info("ChromaDB collection ready", name=COLLECTION_NAME, count=_collection.count())
        return _collection
    except Exception as exc:
        log.error("ChromaDB initialization failed", error=str(exc))
        return None


def retrieve_nutrition_context(query: str, n_results: int = 5) -> list[dict]:
    """
    Retrieve relevant nutrition documents for a query.
    Returns list of {text, source, distance} dicts.
    """
    collection = _get_collection()
    if collection is None or collection.count() == 0:
        log.warning("RAG collection empty or unavailable — returning empty context")
        return []

    try:
        results = collection.query(
            query_texts=[query],
            n_results=min(n_results, collection.count()),
        )

        docs = []
        for i, text in enumerate(results["documents"][0]):
            meta = results["metadatas"][0][i] if results["metadatas"] else {}
            dist = results["distances"][0][i] if results["distances"] else 1.0
            docs.append({
                "text": text,
                "source": meta.get("source", "nutrition knowledge base"),
                "distance": dist,
            })
        return docs
    except Exception as exc:
        log.error("RAG retrieval failed", error=str(exc))
        return []


def add_documents(texts: list[str], metadatas: list[dict], ids: list[str]) -> int:
    """Add documents to the vector store."""
    collection = _get_collection()
    if collection is None:
        return 0

    try:
        collection.add(documents=texts, metadatas=metadatas, ids=ids)
        log.info("Added documents to RAG store", count=len(texts))
        return len(texts)
    except Exception as exc:
        log.error("Failed to add documents", error=str(exc))
        return 0


def get_collection_count() -> int:
    collection = _get_collection()
    return collection.count() if collection else 0
