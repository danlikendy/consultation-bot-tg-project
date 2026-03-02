"""Обработчики сообщений: запрос → RAG + policy → ответ."""
import uuid
from typing import Optional

from src.core.config import get_config
from src.core.types import ResponseStrategy
from src.rag.pipeline import RAGPipeline
from src.rag.retriever import Retriever
from src.policy.router import route_request
from src.policy.guardrails import check_response
from src.policy.logging import log_decision, log_refusal, log_escalation


REFUSAL_MESSAGE = (
    "По имеющимся данным и правилам безопасности я не могу дать однозначный ответ. "
    "Рекомендую уточнить вопрос или обратиться к юристу."
)
ESCALATION_MESSAGE = (
    "Ваш запрос относится к категории с повышенным риском. "
    "Рекомендуется обратиться к юристу. При необходимости вы можете запросить передачу вопроса специалисту."
)


def handle_user_message(
    text: str,
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
) -> str:
    """
    Полный цикл: нормализация → поиск → маршрутизация → генерация (при необходимости) → guardrails → ответ.
    """
    request_id = str(uuid.uuid4())[:8]
    text = (text or "").strip()
    if not text:
        return "Напишите, пожалуйста, ваш вопрос."

    cfg = get_config()
    retriever = Retriever()
    chunks = retriever.retrieve(text)
    has_sources = len(chunks) > 0

    ctx = route_request(
        raw_text=text,
        has_sources=has_sources,
        user_id=user_id,
        session_id=session_id,
    )

    log_decision(
        request_id,
        ctx,
        extra={"user_id": user_id, "session_id": session_id, "has_sources": has_sources},
    )

    if ctx.chosen_strategy == ResponseStrategy.ESCALATION:
        log_escalation(request_id, ctx.escalation_reason or "high_risk", user_id=user_id)
        return ESCALATION_MESSAGE

    if ctx.chosen_strategy == ResponseStrategy.REFUSAL:
        log_refusal(request_id, ctx.refusal_reason or "policy", user_id=user_id)
        return REFUSAL_MESSAGE

    pipeline = RAGPipeline()
    result = pipeline.run(text, require_sources=cfg.policy.require_sources_for_advice)
    draft = result.answer

    guard = check_response(draft, require_disclaimer=cfg.policy.disclaimer_required)
    return guard.final_text
