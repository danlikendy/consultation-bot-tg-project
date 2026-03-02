"""Точка входа: запуск Telegram-бота (MVP)."""
import asyncio
import os
import sys

# Корень проекта в PYTHONPATH
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

from src.core.config import load_config, get_config
from src.core.logging import setup_logging, get_logger
from src.bot.handlers import handle_user_message


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Здравствуйте. Я справочный юридический бот. Задайте вопрос — я постараюсь ответить на основе доступных документов. "
        "Помните: это не замена консультации юриста; при сложных вопросах рекомендую обратиться к специалисту."
    )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = str(update.effective_user.id) if update.effective_user else None
    session_id = str(update.effective_chat.id) if update.effective_chat else None
    text = update.message.text if update.message else ""
    try:
        response = handle_user_message(text, user_id=user_id, session_id=session_id)
        await update.message.reply_text(response)
    except Exception as e:
        get_logger("bot").exception("handler_error", error=str(e))
        await update.message.reply_text(
            "Произошла ошибка при обработке запроса. Попробуйте позже или обратитесь к администратору."
        )


def main() -> None:
    load_config()
    cfg = get_config()
    setup_logging(
        level=cfg.logging.level,
        log_format=cfg.logging.format,
        logs_dir=cfg.paths.logs_dir,
    )
    token = cfg.telegram.token or os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        print("Укажите telegram.token в config.yaml или переменную TELEGRAM_BOT_TOKEN")
        sys.exit(1)
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    get_logger("bot").info("bot_starting")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
