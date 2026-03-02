"""Проверки после генерации: запрещённые формулировки, дисклеймер (точка контроля 2)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Tuple

from src.core.config import get_config


FORBIDDEN_PATTERNS = [
    r"100\s*%",
    r"гарантир(у|ую|уем)",
    r"обязательно\s+(выигра|отменят|признают)",
    r"точно\s+(получите|будет)",
]
DISCLAIMER_MARKERS = [
    "не является юридической консультацией",
    "обратитесь к юристу",
    "рекомендуется обратиться к специалисту",
    "не юридическая консультация",
]


@dataclass
class GuardrailResult:
    """Результат проверки ответа."""
    passed: bool
    final_text: str
    rejection_reason: str | None = None
    disclaimer_added: bool = False


def check_response(
    draft: str,
    require_disclaimer: bool = True,
) -> GuardrailResult:
    """
    Точка контроля 2 (после генерации): проверка на запрещённые формулировки,
    при необходимости добавление дисклеймера или замена на отказ.
    """
    cfg = get_config().policy
    text = draft.strip()
    rejection = None
    for pat in FORBIDDEN_PATTERNS:
        if re.search(pat, text, re.IGNORECASE):
            rejection = f"forbidden_phrase:{pat}"
            break
    if rejection:
        text = _safe_refusal_message()
        return GuardrailResult(
            passed=False,
            final_text=text,
            rejection_reason=rejection,
            disclaimer_added=True,
        )
    has_disclaimer = any(m in text.lower() for m in DISCLAIMER_MARKERS)
    if (cfg.disclaimer_required or require_disclaimer) and not has_disclaimer:
        text = text.rstrip() + "\n\n" + _default_disclaimer()
        return GuardrailResult(
            passed=True,
            final_text=text,
            disclaimer_added=True,
        )
    return GuardrailResult(passed=True, final_text=text)


def _safe_refusal_message() -> str:
    return (
        "По правилам безопасности я не могу дать ответ в такой формулировке. "
        "Рекомендую обратиться к юристу для получения консультации."
    )


def _default_disclaimer() -> str:
    return (
        "Данный ответ носит справочный характер и не является юридической консультацией. "
        "При необходимости обратитесь к специалисту."
    )
