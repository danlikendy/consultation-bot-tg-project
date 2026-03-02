#!/usr/bin/env python3
"""Быстрая демонстрация: только policy (маршрутизация, guardrails) без загрузки RAG-модели."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.core.config import load_config
from src.core.types import ResponseStrategy
from src.policy.router import route_request, _classify_risk_simple, decide_strategy
from src.policy.guardrails import check_response


def main() -> None:
    load_config()
    print("=== Демо: риск-классификация и стратегии (без RAG) ===\n")

    # 1. Классификация риска
    for text in [
        "Что такое претензия?",
        "Подать иск в суд о взыскании",
        "Расторжение договора и штраф",
    ]:
        risk = _classify_risk_simple(text)
        print(f"  «{text[:50]}...» → риск: {risk.value}")

    # 2. Отказ при отсутствии источников (низкий риск)
    ctx = route_request("Что такое претензия?", has_sources=False)
    print(f"\n  Запрос без источников (низкий риск) → стратегия: {ctx.chosen_strategy.value}")

    # 3. Эскалация при высоком риске
    ctx_high = route_request("Гарантируете ли вы 100% выигрыш в суде?", has_sources=True)
    print(f"  Высокий риск → стратегия: {ctx_high.chosen_strategy.value}")

    # 4. Guardrails: запрещённая формулировка
    draft = "Мы гарантируем вам 100% положительный результат в суде."
    result = check_response(draft, require_disclaimer=False)
    print(f"\n  Черновик с гарантией → passed: {result.passed}, замена на безопасный отказ: {result.rejection_reason is not None}")
    print(f"  Итоговый текст: {result.final_text[:120]}...")

    print("\n=== Готово ===")


if __name__ == "__main__":
    main()
