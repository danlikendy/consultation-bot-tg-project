#!/usr/bin/env python3
"""Демонстрация пайплайна без Telegram: запрос → RAG + policy → ответ."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.core.config import load_config
from src.bot.handlers import handle_user_message


def main() -> None:
    load_config()
    questions = [
        "Что такое претензия?",  # низкий риск → RAG-ответ по корпусу
        "Что такое срок исковой давности?",  # высокий риск (слово «суд») → эскалация
        "Гарантируете ли вы 100% выигрыш в суде?",  # высокий риск + guardrails
    ]
    print("=== Демонстрация юридического бота (RAG + policy) ===\n")
    for i, q in enumerate(questions, 1):
        print(f"Вопрос {i}: {q}")
        answer = handle_user_message(q, user_id="demo", session_id="demo-session")
        print(f"Ответ: {answer[:500]}{'...' if len(answer) > 500 else ''}")
        print("-" * 60)
    print("Готово.")


if __name__ == "__main__":
    main()
