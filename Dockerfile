# Минимальный образ для запуска бота (и при необходимости индексации корпуса)
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
ENV PYTHONPATH=/app
ENV TELEGRAM_BOT_TOKEN=""

# По умолчанию — запуск бота; для индексации: docker run ... python -m src.corpus.ingest
CMD ["python", "-m", "src.bot.main"]
