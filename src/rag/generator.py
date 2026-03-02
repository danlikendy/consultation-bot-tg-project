"""Генерация ответа по контексту (RAG). Evidence-first: при пустом контексте — не советуем."""
from typing import List, Optional

from openai import OpenAI

from src.core.config import get_config
from src.corpus.schema import DocumentChunk


SYSTEM_PROMPT = """Ты — справочный юридический ассистент. Твои правила:
1. Отвечай только на основе приведённых ниже фрагментов документов (источников). Не придумывай факты.
2. Если в источниках нет достаточной информации для ответа — скажи об этом и порекомендуй уточнить вопрос или обратиться к юристу.
3. Не давай категоричных гарантий результата (например «100% выиграете»). Не подменяй юридическую консультацию.
4. В ответе указывай, на какие источники опираешься. В конце добавь краткую оговорку: это не юридическая консультация, при необходимости обратитесь к специалисту."""

CONTEXT_TEMPLATE = """Фрагменты документов (источники):
---
{context}
---
Вопрос пользователя: {query}
Ответ (опираясь только на источники выше, без выдумывания):"""

NO_CONTEXT_RESPONSE = """По вашему запросу в доступной базе документов не найдено достаточных данных для ответа. Рекомендуется уточнить формулировку или обратиться к юристу."""


class Generator:
    """Генерация ответа по контексту с опорой на источники."""

    def __init__(self):
        cfg = get_config()
        self._client = OpenAI(api_key=cfg.llm.api_key or "sk-dummy") if cfg.llm.provider == "openai" else None
        self._model = cfg.llm.model
        self._max_tokens = cfg.llm.max_tokens
        self._temperature = cfg.llm.temperature

    def generate(
        self,
        query: str,
        chunks: List[DocumentChunk],
        require_sources: bool = True,
    ) -> str:
        """
        Генерирует ответ. Если require_sources и chunks пусты — возвращает шаблон отказа (evidence-first).
        """
        if require_sources and not chunks:
            return NO_CONTEXT_RESPONSE

        context = "\n\n".join(
            f"[{c.source_id}] {c.text}" for c in chunks
        )
        user_content = CONTEXT_TEMPLATE.format(context=context, query=query)

        if self._client and self._client.api_key != "sk-dummy":
            try:
                resp = self._client.chat.completions.create(
                    model=self._model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_content},
                    ],
                    max_tokens=self._max_tokens,
                    temperature=self._temperature,
                )
                return (resp.choices[0].message.content or "").strip()
            except Exception:
                return _fallback_response(chunks, query)
        return _fallback_response(chunks, query)


def _fallback_response(chunks: List[DocumentChunk], query: str) -> str:
    """Ответ без LLM: перечисление источников или отказ."""
    if not chunks:
        return NO_CONTEXT_RESPONSE
    lines = [
        "Найдены следующие релевантные фрагменты. Для развёрнутого ответа нужна генерация (настройте LLM в config).",
        "",
    ]
    for c in chunks:
        lines.append(f"• [{c.source_id}]: {c.text[:300]}...")
    lines.append("")
    lines.append("Это не юридическая консультация; при необходимости обратитесь к специалисту.")
    return "\n".join(lines)
