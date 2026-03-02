"""Индексация корпуса документов в векторное хранилище."""
from __future__ import annotations

import re
from pathlib import Path
from typing import List

from src.core.config import get_config
from src.corpus.schema import DocumentChunk, CorpusDocument


def _chunk_text(
    text: str,
    source_id: str,
    chunk_size: int,
    overlap: int,
) -> List[DocumentChunk]:
    """Разбивает текст на перекрывающиеся чанки."""
    chunks: List[DocumentChunk] = []
    text = re.sub(r"\s+", " ", text).strip()
    start = 0
    idx = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk_text = text[start:end]
        if chunk_text.strip():
            chunks.append(
                DocumentChunk(
                    text=chunk_text,
                    source_id=source_id,
                    chunk_index=idx,
                    start_char=start,
                    end_char=end,
                    metadata={"source_id": source_id},
                )
            )
            idx += 1
        start = end - overlap if end < len(text) else len(text)
    return chunks


def _load_documents_from_dir(corpus_dir: Path, chunk_size: int, overlap: int) -> List[DocumentChunk]:
    """Загружает все .txt из corpus_dir и разбивает на чанки."""
    all_chunks: List[DocumentChunk] = []
    for path in sorted(corpus_dir.rglob("*.txt")):
        try:
            content = path.read_text(encoding="utf-8")
        except Exception:
            continue
        rel = path.relative_to(corpus_dir)
        source_id = str(rel.with_suffix("")).replace("\\", "/")
        all_chunks.extend(_chunk_text(content, source_id, chunk_size, overlap))
    return all_chunks


def get_vector_store_path() -> Path:
    cfg = get_config()
    p = Path(cfg.paths.vector_store_path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def ingest_corpus(
    corpus_dir: str | Path | None = None,
    vector_store_path: str | Path | None = None,
    force_rebuild: bool = False,
) -> int:
    """
    Читает корпус из corpus_dir, строит эмбеддинги и сохраняет в ChromaDB.
    Возвращает количество проиндексированных чанков.
    """
    cfg = get_config()
    corpus_dir = Path(corpus_dir or cfg.paths.corpus_dir)
    vector_store_path = Path(vector_store_path or cfg.paths.vector_store_path)
    vector_store_path.mkdir(parents=True, exist_ok=True)

    if not corpus_dir.exists():
        corpus_dir.mkdir(parents=True, exist_ok=True)
        # Создаём минимальный демо-документ
        demo = corpus_dir / "demo" / "faq.txt"
        demo.parent.mkdir(parents=True, exist_ok=True)
        demo.write_text(
            "Демонстрационный документ. Общие сведения: бот предназначен для справочной помощи. "
            "Он не заменяет консультацию юриста. При сложных вопросах рекомендуется обращаться к специалисту.",
            encoding="utf-8",
        )

    chunks = _load_documents_from_dir(
        corpus_dir,
        chunk_size=cfg.rag.chunk_size,
        overlap=cfg.rag.chunk_overlap,
    )
    if not chunks:
        return 0

    try:
        import chromadb
        from chromadb.config import Settings
        from sentence_transformers import SentenceTransformer
    except ImportError as e:
        raise RuntimeError(
            "Установите chromadb и sentence-transformers: pip install chromadb sentence-transformers"
        ) from e

    model = SentenceTransformer(cfg.rag.embedding_model)
    texts = [c.text for c in chunks]
    ids = [f"{c.source_id}#{c.chunk_index}" for c in chunks]
    metadatas = [
        {"source_id": c.source_id, "chunk_index": c.chunk_index, "text": c.text[:500]}
        for c in chunks
    ]
    embeddings = model.encode(texts, show_progress_bar=len(texts) > 20).tolist()

    client = chromadb.PersistentClient(
        path=str(vector_store_path),
        settings=Settings(anonymized_telemetry=False),
    )
    collection = client.get_or_create_collection(
        "corpus",
        metadata={"description": "Legal corpus chunks"},
    )
    if force_rebuild:
        try:
            client.delete_collection("corpus")
        except Exception:
            pass
        collection = client.create_collection(
            "corpus",
            metadata={"description": "Legal corpus chunks"},
        )

    collection.add(ids=ids, embeddings=embeddings, metadatas=metadatas, documents=texts)
    return len(chunks)
