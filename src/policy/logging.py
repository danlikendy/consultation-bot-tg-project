"""Логирование решений и причин отказа/эскалации для анализа и экспериментов."""
from typing import Any, Optional

from src.core.logging import get_logger
from src.core.types import RequestContext, ResponseStrategy


def log_decision(
    request_id: str,
    ctx: RequestContext,
    response_preview: Optional[str] = None,
    extra: Optional[dict[str, Any]] = None,
) -> None:
    """Пишет в лог решение по запросу: стратегия, риск, превью ответа."""
    log = get_logger("policy")
    payload = {
        "request_id": request_id,
        "strategy": ctx.chosen_strategy.value,
        "risk_level": ctx.risk_level.value,
        "request_type": ctx.request_type.value,
        "refusal_reason": ctx.refusal_reason,
        "escalation_reason": ctx.escalation_reason,
    }
    if response_preview:
        payload["response_preview"] = response_preview[:500]
    if extra:
        payload.update(extra)
    log.info("decision", **payload)


def log_refusal(
    request_id: str,
    reason: str,
    user_id: Optional[str] = None,
    detail: Optional[str] = None,
) -> None:
    """Логирование отказа (для анализа причин)."""
    get_logger("policy").info(
        "refusal",
        request_id=request_id,
        reason=reason,
        user_id=user_id,
        detail=detail,
    )


def log_escalation(
    request_id: str,
    reason: str,
    user_id: Optional[str] = None,
    detail: Optional[str] = None,
) -> None:
    """Логирование эскалации к юристу."""
    get_logger("policy").info(
        "escalation",
        request_id=request_id,
        reason=reason,
        user_id=user_id,
        detail=detail,
    )
