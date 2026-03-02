"""Поиск релевантных фрагментов по запросу (RAG)."""
from __future__ import annotations

from pathlib import Path
from typing import List

from src.core.config import get_config
from src.corpus.schema import DocumentChunk


class Retriever:
    """Векторный поиск по корпусу."""

    def __init__(
        self,
        vector_store_path: str | Path | None = None,
        top_k: int | None = None,
        embedding_model: str | None = None,
    ):
        cfg = get_config()
        self._path = Path(vector_store_path or cfg.paths.vector_store_path)
        self._top_k = top_k if top_k is not None else cfg.rag.top_k
        self._model_name = embedding_model or cfg.rag.embedding_model
        self._model = None
        self._collection = None

    def _ensure_loaded(self) -> None:
        if self._collection is not None and self._model is not None:
            return
        try:
            import chromadb
            from chromadb.config import Settings
            from sentence_transformers import SentenceTransformer
        except ImportError as e:
            raise RuntimeError(
                "Установите chromadb и sentence-transformers"
            ) from e
        self._model = SentenceTransformer(self._model_name)
        client = chromadb.PersistentClient(
            path=str(self._path),
            settings=Settings(anonymized_telemetry=False),
        )
        self._collection = client.get_or_create_collection("corpus")

    def retrieve(self, query: str) -> List[DocumentChunk]:
        """Возвращает топ-k релевантных чанков."""
        self._ensure_loaded()
        if self._collection.count() == 0:
            return []
        q_emb = self._model.encode([query]).tolist()
        result = self._collection.query(
            query_embeddings=q_emb,
            n_results=min(self._top_k, self._collection.count()),
            include=["documents", "metadatas", "distances"],
        )
        out: List[DocumentChunk] = []
        if result["documents"] and result["documents"][0]:
            for i, doc in enumerate(result["documents"][0]):
                meta = (result["metadatas"][0] or [{}])[i] if result["metadatas"] else {}
                dist = (result["distances"][0] or [0])[i] if result.get("distances") else 0
                out.append(
                    DocumentChunk(
                        text=doc,
                        source_id=meta.get("source_id", ""),
                        chunk_index=meta.get("chunk_index", 0),
                        metadata={"distance": dist, **meta},
                    )
                )
        return out
