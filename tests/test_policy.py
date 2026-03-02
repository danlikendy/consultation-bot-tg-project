"""Тесты модуля policy (router, guardrails)."""
import pytest
from src.core.types import RiskLevel, ResponseStrategy
from src.policy.router import _classify_risk_simple, decide_strategy
from src.policy.guardrails import check_response


def test_classify_risk_high():
    assert _classify_risk_simple("Подать иск в суд") == RiskLevel.HIGH
    assert _classify_risk_simple("срок давности истёк") == RiskLevel.HIGH


def test_classify_risk_medium():
    assert _classify_risk_simple("расторжение договора") == RiskLevel.MEDIUM


def test_classify_risk_low():
    assert _classify_risk_simple("что такое претензия") == RiskLevel.LOW


def test_decide_strategy_escalation_on_high_risk():
    s = decide_strategy(
        risk=RiskLevel.HIGH,
        has_sources=True,
        require_sources=True,
        max_risk_for_direct="medium",
    )
    assert s == ResponseStrategy.ESCALATION


def test_decide_strategy_refusal_when_no_sources():
    s = decide_strategy(
        risk=RiskLevel.LOW,
        has_sources=False,
        require_sources=True,
        max_risk_for_direct="medium",
    )
    assert s == ResponseStrategy.REFUSAL


def test_guardrails_forbidden_phrase():
    r = check_response("Мы гарантируем 100% выигрыш в суде.", require_disclaimer=False)
    assert r.passed is False
    assert "юристу" in r.final_text or "консультац" in r.final_text.lower()


def test_guardrails_safe_with_disclaimer():
    r = check_response(
        "Срок исковой давности — 3 года. Обратитесь к юристу для уточнения.",
        require_disclaimer=True,
    )
    assert r.passed is True
