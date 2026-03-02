"""Схема документа корпуса и чанков."""
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


class CorpusDocument(BaseModel):
    """Метаданные документа в корпусе."""
    source_id: str = ""       # идентификатор (путь или id)
    title: Optional[str] = None
    category: Optional[str] = None  # тема/категория
    doc_type: Optional[str] = None  # law | regulation | faq
    updated_at: Optional[str] = None


class DocumentChunk(BaseModel):
    """Фрагмент документа для индексации и поиска."""
    text: str
    source_id: str = ""
    chunk_index: int = 0
    start_char: int = 0
    end_char: int = 0
    metadata: dict = Field(default_factory=dict)
