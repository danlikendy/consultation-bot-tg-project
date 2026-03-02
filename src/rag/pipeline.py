"""RAG-пайплайн: поиск → генерация с правилом «сначала источники»."""
from dataclasses import dataclass, field
from typing import List

from src.corpus.schema import DocumentChunk
from src.rag.retriever import Retriever
from src.rag.generator import Generator


@dataclass
class RAGResult:
    """Результат RAG: ответ, чанки, флаги для policy."""
    answer: str
    chunks: List[DocumentChunk] = field(default_factory=list)
    has_sources: bool = False
    used_fallback: bool = False


class RAGPipeline:
    """Полный цикл: запрос → retriever → generator (evidence-first)."""

    def __init__(self):
        self.retriever = Retriever()
        self.generator = Generator()

    def run(self, query: str, require_sources: bool = True) -> RAGResult:
        chunks = self.retriever.retrieve(query)
        has_sources = len(chunks) > 0
        answer = self.generator.generate(query, chunks, require_sources=require_sources)
        used_fallback = not has_sources and "не найдено достаточных данных" in answer
        return RAGResult(
            answer=answer,
            chunks=chunks,
            has_sources=has_sources,
            used_fallback=used_fallback,
        )
