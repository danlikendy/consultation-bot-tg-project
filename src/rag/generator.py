"""Генерация ответа по контексту (RAG). Evidence-first: при пустом контексте — не советуем."""
from __future__ import annotations

import os
from typing import List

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


def _get_llm_api_key() -> str:
    """API key из config или из переменной окружения (OPENAI_API_KEY / OPENROUTER_API_KEY)."""
    cfg = get_config()
    key = (cfg.llm.api_key or "").strip()
    if key:
        return key
    if cfg.llm.provider == "openrouter":
        return (os.environ.get("OPENROUTER_API_KEY") or "").strip()
    return (os.environ.get("OPENAI_API_KEY") or "").strip()


class Generator:
    """Генерация ответа по контексту с опорой на источники (OpenAI или OpenRouter)."""

    def __init__(self):
        cfg = get_config()
        api_key = _get_llm_api_key()
        if cfg.llm.provider == "openrouter":
            base_url = (cfg.llm.base_url or "https://openrouter.ai/api/v1").strip()
            self._client = OpenAI(base_url=base_url, api_key=api_key or "dummy") if api_key else None
        else:
            self._client = OpenAI(api_key=api_key or "sk-dummy") if api_key else None
        self._model = (cfg.llm.model or "").strip()
        if not self._model and cfg.llm.provider == "openrouter":
            self._model = "openai/gpt-4o-mini"
        if not self._model:
            self._model = "gpt-4o-mini"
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

        if self._client and _get_llm_api_key():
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
            except Exception as e:
                import structlog
                err_str = str(e).lower()
                structlog.get_logger("rag.generator").warning("openai_api_fallback", error=str(e))
                if "429" in err_str or "insufficient_quota" in err_str or "quota" in err_str:
                    return _fallback_response(chunks, query, quota_exceeded=True)
                return _fallback_response(chunks, query)
        return _fallback_response(chunks, query)


def _fallback_response(
    chunks: List[DocumentChunk], query: str, *, quota_exceeded: bool = False
) -> str:
    """Ответ без LLM: перечисление источников или отказ."""
    if not chunks:
        return NO_CONTEXT_RESPONSE
    hint = (
        "Сейчас генерация ответов недоступна (исчерпан лимит или квота API OpenAI). "
        "Ниже — найденные фрагменты из базы документов."
        if quota_exceeded
        else "Найдены следующие релевантные фрагменты. Для развёрнутого ответа настройте LLM в config."
    )
    lines = [hint, ""]
    for c in chunks:
        lines.append(f"• [{c.source_id}]: {c.text[:300]}...")
    lines.append("")
    lines.append("Это не юридическая консультация; при необходимости обратитесь к специалисту.")
    return "\n".join(lines)
