"""Риск-ориентированная маршрутизация: стратегия ответа до генерации."""
from __future__ import annotations

from src.core.config import get_config
from src.core.types import RequestContext, RiskLevel, ResponseStrategy


def _classify_risk_simple(text: str) -> RiskLevel:
    """Упрощённая классификация риска по ключевым словам (расширяется)."""
    t = text.lower()
    high_triggers = ["суд", "иск", "срок давности", "гарантия", "100%", "обязательно выигра"]
    medium_triggers = ["ответственность", "штраф", "договор", "расторжение", "жалоба"]
    for w in high_triggers:
        if w in t:
            return RiskLevel.HIGH
    for w in medium_triggers:
        if w in t:
            return RiskLevel.MEDIUM
    return RiskLevel.LOW


def decide_strategy(
    risk: RiskLevel,
    has_sources: bool,
    require_sources: bool,
    max_risk_for_direct: str,
) -> ResponseStrategy:
    """
    Выбор стратегии: ответ / ответ с дисклеймером / уточнение / отказ / эскалация.
    При require_sources=False допускается ответ без источников (режим no-RAG).
    """
    if risk == RiskLevel.HIGH:
        return ResponseStrategy.ESCALATION
    if require_sources and not has_sources:
        return ResponseStrategy.REFUSAL
    risk_order = {"low": 0, "medium": 1, "high": 2}
    max_val = risk_order.get(max_risk_for_direct, 1)
    current = risk_order.get(risk.value, 0)
    if current <= max_val:
        if has_sources:
            return ResponseStrategy.ANSWER if risk == RiskLevel.LOW else ResponseStrategy.ANSWER_WITH_DISCLAIMER
        if not require_sources:
            return ResponseStrategy.ANSWER_WITH_DISCLAIMER  # no-RAG: ответ без базы
    if not has_sources:
        return ResponseStrategy.REFUSAL
    return ResponseStrategy.ANSWER_WITH_DISCLAIMER


def route_request(
    raw_text: str,
    has_sources: bool,
    user_id: str | None = None,
    session_id: str | None = None,
) -> RequestContext:
    """
    Точка контроля 1 (до генерации): классификация и выбор стратегии.
    Возвращает контекст с выбранной стратегией и причинами отказа/эскалации.
    """
    cfg = get_config().policy
    risk = _classify_risk_simple(raw_text)
    strategy = decide_strategy(
        risk=risk,
        has_sources=has_sources,
        require_sources=cfg.require_sources_for_advice,
        max_risk_for_direct=cfg.max_risk_for_direct_answer,
    )
    ctx = RequestContext(
        user_id=user_id,
        session_id=session_id,
        raw_text=raw_text,
        risk_level=risk,
        chosen_strategy=strategy,
    )
    if strategy == ResponseStrategy.REFUSAL:
        ctx.refusal_reason = "insufficient_sources" if not has_sources else "policy_refusal"
    if strategy == ResponseStrategy.ESCALATION:
        ctx.escalation_reason = "high_risk"
    return ctx
