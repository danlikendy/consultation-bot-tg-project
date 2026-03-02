"""Тесты RAG (retriever, generator, pipeline) — требуют индекса корпуса или моков."""
import pytest
from src.rag.generator import Generator, NO_CONTEXT_RESPONSE


def test_generator_no_context_returns_refusal():
    gen = Generator()
    out = gen.generate("любой вопрос", [], require_sources=True)
    assert "не найдено" in out or "недостаточ" in out.lower() or "обратиться" in out.lower()


def test_generator_with_chunks_returns_fallback_without_llm():
    from src.corpus.schema import DocumentChunk
    gen = Generator()
    chunks = [DocumentChunk(text="Срок исковой давности — 3 года.", source_id="gkrf")]
    out = gen.generate("какой срок давности?", chunks, require_sources=False)
    assert "исковой" in out or "3" in out or "источник" in out.lower()
