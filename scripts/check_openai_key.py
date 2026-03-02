#!/usr/bin/env python3
"""Проверка API-ключа LLM (OpenAI или OpenRouter). Запуск: PYTHONPATH=. python scripts/check_openai_key.py"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.core.config import load_config, get_config
from src.rag.generator import _get_llm_api_key


def main() -> None:
    load_config()
    cfg = get_config().llm
    key = _get_llm_api_key()
    if not key:
        print("Ошибка: API ключ не найден. Укажите llm.api_key в config.yaml или OPENAI_API_KEY / OPENROUTER_API_KEY.")
        sys.exit(1)
    model = (cfg.model or "").strip()
    if not model and cfg.provider == "openrouter":
        model = "openai/gpt-4o-mini"
    if not model:
        model = "gpt-4o-mini"
    print("Провайдер:", cfg.provider)
    print("Модель:", model)
    print("Ключ (первые 12 символов):", key[:12] + "...")
    print("Отправка тестового запроса...")
    try:
        from openai import OpenAI
        if cfg.provider == "openrouter":
            base_url = (cfg.base_url or "https://openrouter.ai/api/v1").strip()
            client = OpenAI(base_url=base_url, api_key=key)
        else:
            client = OpenAI(api_key=key)
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Ответь одним словом: ок"}],
            max_tokens=10,
        )
        text = resp.choices[0].message.content
        print("Ответ API:", repr(text))
        print("Ключ работает, генерация доступна.")
    except Exception as e:
        err = str(e)
        print("Ошибка API:", err)
        if "429" in err or "quota" in err.lower() or "insufficient_quota" in err or "rate" in err.lower():
            print("\n→ Исчерпана квота или лимит. Проверьте баланс (OpenRouter: openrouter.ai, OpenAI: platform.openai.com/account/billing)")
        elif "401" in err or "invalid" in err.lower() or "incorrect" in err.lower():
            print("\n→ Неверный или отозванный ключ. Проверьте ключ в личном кабинете провайдера.")
        sys.exit(1)


if __name__ == "__main__":
    main()
