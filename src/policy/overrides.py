"""Правила (policy), редактируемые админом: загрузка/сохранение в YAML."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from src.core.config import get_config

DEFAULT_RULES = {
    "risk_high": ["суд", "иск", "срок давности", "гарантия", "100%", "обязательно выигра"],
    "risk_medium": ["ответственность", "штраф", "договор", "расторжение", "жалоба"],
    "disclaimer_text": "Данный ответ носит справочный характер и не является юридической консультацией. При необходимости обратитесь к специалисту.",
    "escalation_message": "Ваш запрос относится к категории с повышенным риском. Рекомендуется обратиться к юристу. При необходимости вы можете запросить передачу вопроса специалисту.",
    "refusal_message": "По имеющимся данным и правилам безопасности я не могу дать однозначный ответ. Рекомендую уточнить вопрос или обратиться к юристу.",
    "safe_refusal_message": "По правилам безопасности я не могу дать ответ в такой формулировке. Рекомендую обратиться к юристу для получения консультации.",
}


def _rules_path() -> Path:
    p = Path(get_config().paths.admin_rules_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def load_rules() -> dict[str, Any]:
    path = _rules_path()
    if not path.exists():
        return dict(DEFAULT_RULES)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        out = dict(DEFAULT_RULES)
        for k, v in data.items():
            if k in out:
                out[k] = v
        return out
    except Exception:
        return dict(DEFAULT_RULES)


def save_rules(rules: dict[str, Any]) -> None:
    path = _rules_path()
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(rules, f, allow_unicode=True, default_flow_style=False)


def get_risk_high() -> list[str]:
    return list(load_rules().get("risk_high", DEFAULT_RULES["risk_high"]))


def get_risk_medium() -> list[str]:
    return list(load_rules().get("risk_medium", DEFAULT_RULES["risk_medium"]))


def get_disclaimer_text() -> str:
    return str(load_rules().get("disclaimer_text", DEFAULT_RULES["disclaimer_text"]))


def get_escalation_message() -> str:
    return str(load_rules().get("escalation_message", DEFAULT_RULES["escalation_message"]))


def get_refusal_message() -> str:
    return str(load_rules().get("refusal_message", DEFAULT_RULES["refusal_message"]))


def get_safe_refusal_message() -> str:
    return str(load_rules().get("safe_refusal_message", DEFAULT_RULES["safe_refusal_message"]))


def rule_add(list_key: str, value: str) -> bool:
    """Добавить элемент в список (risk_high / risk_medium). Возвращает True если добавлено."""
    rules = load_rules()
    lst = list(rules.get(list_key, DEFAULT_RULES.get(list_key, [])))
    value = value.strip().lower()
    if value in lst:
        return False
    lst.append(value)
    rules[list_key] = lst
    save_rules(rules)
    return True


def rule_remove(list_key: str, value: str) -> bool:
    """Удалить элемент из списка. Возвращает True если удалено."""
    rules = load_rules()
    lst = list(rules.get(list_key, DEFAULT_RULES.get(list_key, [])))
    value = value.strip().lower()
    if value not in lst:
        return False
    lst.remove(value)
    rules[list_key] = lst
    save_rules(rules)
    return True


def rule_set_text(key: str, text: str) -> None:
    """Установить текстовое правило (disclaimer_text, escalation_message и т.д.)."""
    rules = load_rules()
    rules[key] = text.strip()
    save_rules(rules)
