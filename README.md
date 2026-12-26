# Evidence-aware RAG · Retrieval and abstention

[Interactive study](https://danlikendy.github.io/consultation-bot-tg-project/) · [Experiment](experiments/run_experiments.py) · [Routing tests](tests/test_evidence_gate.py)

How often does an assistant proceed when a passage lacks attribution? The offline runner compares no retrieval, retrieval with nonempty context, and retrieval restricted to passages with a source ID. Each query uses at most one retrieval per mode. Production routing retains its configured policy.

Run `python -m unittest discover -s tests -p test_evidence_gate.py` without API credentials. The full experiment requires the configured corpus and dependencies. Use synthetic prompts only. Outputs may contain question text and answer excerpts. Source counts cannot establish factual support. Generated responses include possible fallback text. No measured advantage is claimed.

## Прототип Telegram-бота

RAG-чат-бот для справочной и консультационной юридической помощи в Telegram: опора на документы, evidence-first поведение и контур безопасности (guardrails).

## Ключевые принципы

- **RAG**: генерация с опорой на источники — поиск по базе документов перед ответом.
- **Evidence-first**: бот не даёт уверенных советов без подтверждающих фрагментов; при недостатке данных — уточнение или отказ.
- **Guardrails**: запрет категоричных гарантий, обязательные оговорки, отказ/эскалация при рисковых запросах.

## Структура репозитория

```
consultation-bot-tg-project/
├── docs/                    # Документация и артефакты
│   ├── architecture.md      # Референс-архитектура
│   ├── policy.md            # Policy безопасности
│   └── applicability-map.md # Карта применимости
├── src/
│   ├── bot/                 # Telegram-бот (интерфейс)
│   ├── core/                # Конфиг, типы, логирование
│   ├── rag/                 # Поиск и генерация (RAG)
│   ├── policy/              # Ограничители, эскалация, логирование
│   └── corpus/              # Корпус документов, индексация
├── data/                    # Данные (корпус, векторный индекс)
├── experiments/             # Конфигурации и скрипты экспериментов
├── tests/
├── config.yaml
├── requirements.txt
└── README.md
```

## Требования

- Python 3.10+
- Telegram Bot Token (получить у [@BotFather](https://t.me/BotFather))
- Опционально: OpenAI API key или локальная LLM для генерации

## Установка и запуск

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# Скопировать конфиг и заполнить: telegram.token (или export TELEGRAM_BOT_TOKEN), при необходимости openai.api_key
cp config.example.yaml config.yaml
# ... отредактировать config.yaml ...
python -m src.bot.main
```

Запуск из корня проекта (PYTHONPATH задаётся автоматически при `python -m`).

## Запуск и перезапуск бота

**Первый запуск или после изменений в коде/конфиге:**

```bash
cd /Users/luvgreyair/consultation-bot-tg-project
source .venv/bin/activate
PYTHONPATH=. python -m src.bot.main
```

Окно терминала не закрывать — бот работает пока процесс запущен. Остановка: `Ctrl+C`.

**Перезапуск (остановить старый процесс и запустить снова):**

1. В терминале, где запущен бот, нажать `Ctrl+C`.
2. Снова выполнить:
   ```bash
   cd /Users/luvgreyair/consultation-bot-tg-project
   PYTHONPATH=. .venv/bin/python -m src.bot.main
   ```

Либо в другом терминале завершить процесс и запустить заново:
```bash
pkill -f "python -m src.bot.main"
cd /Users/luvgreyair/consultation-bot-tg-project
PYTHONPATH=. .venv/bin/python -m src.bot.main
```

После смены `config.yaml` (токен, ключи, список админов) нужен перезапуск. Правила в `data/admin/policy_overrides.yaml` и новые документы в корпусе подхватываются без перезапуска (для корпуса после добавления файлов отправь боту `/reindex` от имени админа).

### Docker

```bash
docker build -t consultation-bot .
docker run -e TELEGRAM_BOT_TOKEN=your_token consultation-bot
```

## Индексация корпуса

Перед первым запуском бота (или после обновления документов):

```bash
python -m src.corpus.ingest
```

## Эксперименты (no-RAG / RAG / hybrid)

```bash
python -m experiments.run_experiments --config experiments/configs/default.yaml
```

## Документация

- [Референс-архитектура](docs/architecture.md)
- [Policy безопасности](docs/policy.md)
- [Карта применимости](docs/applicability-map.md)

## Лицензия

Проект выполнен в рамках ВТСК. Репозиторий: https://github.com/danlikendy/consultation-bot-tg-project
