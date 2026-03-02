"""Точка входа: запуск Telegram-бота (MVP)."""
import asyncio
import os
import sys

# Корень проекта в PYTHONPATH
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

from src.core.config import load_config, get_config
from src.core.logging import setup_logging, get_logger
from src.bot.handlers import handle_user_message
from src.bot import admin_handlers as admin

logger = None


def _get_logger():
    global logger
    if logger is None:
        logger = get_logger("bot")
    return logger


def _admin_keyboard():
    """Клавиатура для админа (кнопки под полем ввода)."""
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton("Админ-меню"), KeyboardButton("Правила")],
            [KeyboardButton("Статус корпуса"), KeyboardButton("Переиндекс")],
            [KeyboardButton("Список документов")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    user_id = update.effective_user.id if update.effective_user else None
    _get_logger().info("received", command="start", chat_id=update.effective_chat.id, user_id=user_id)
    msg = (
        "Здравствуйте\n\n"
        "Я помогаю со справочными юридическими вопросами: ищу нужные фрагменты в базе документов и формулирую ответ с опорой на них\n\n"
        "Напишите вопрос своими словами — постараюсь ответить кратко и по существу\n\n"
        "Важно: я не заменяю юриста; при сложных или персональных вопросах лучше обратиться к специалисту"
    )
    try:
        if admin.is_admin(user_id):
            await update.message.reply_text(msg, reply_markup=_admin_keyboard())
        else:
            await update.message.reply_text(msg, reply_markup=ReplyKeyboardRemove(remove_keyboard=True))
    except Exception as e:
        _get_logger().exception("start_reply_error", error=str(e), chat_id=update.effective_chat.id, user_id=user_id)
        try:
            await update.message.reply_text(msg)
        except Exception:
            pass
    _get_logger().info("sent", reply_to="start", chat_id=update.effective_chat.id)


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    if await admin.admin_handle_pending(update, context):
        return
    user_id = update.effective_user.id if update.effective_user else None
    text = (update.message.text or "").strip()
    if admin.is_admin(user_id) and await admin.handle_admin_button(update, context, text):
        return
    session_id = str(update.effective_chat.id) if update.effective_chat else None
    _get_logger().info("received", text_preview=text[:80], chat_id=update.effective_chat.id)
    try:
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: handle_user_message(text, user_id=str(user_id) if user_id else None, session_id=session_id),
        )
        await update.message.reply_text(response)
        _get_logger().info("sent", reply_preview=response[:80], chat_id=update.effective_chat.id)
    except Exception as e:
        _get_logger().exception("handler_error", error=str(e), chat_id=update.effective_chat.id)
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
    app.add_handler(CommandHandler("my_id", admin.admin_my_id))
    app.add_handler(CommandHandler("admin", admin.admin_menu))
    app.add_handler(CommandHandler("reindex", admin.admin_reindex))
    app.add_handler(CommandHandler("corpus_status", admin.admin_corpus_status))
    app.add_handler(CommandHandler("corpus_list", admin.admin_corpus_list))
    app.add_handler(CommandHandler("corpus_delete", admin.admin_corpus_delete))
    app.add_handler(CommandHandler("rules", admin.admin_rules))
    app.add_handler(CommandHandler("set_disclaimer", admin.admin_set_disclaimer))
    app.add_handler(CommandHandler("set_escalation", admin.admin_set_escalation))
    app.add_handler(CommandHandler("set_refusal", admin.admin_set_refusal))
    app.add_handler(CommandHandler("risk_high_add", lambda u, c: admin.admin_risk_add(u, c, "risk_high")))
    app.add_handler(CommandHandler("risk_high_remove", lambda u, c: admin.admin_risk_remove(u, c, "risk_high")))
    app.add_handler(CommandHandler("risk_medium_add", lambda u, c: admin.admin_risk_add(u, c, "risk_medium")))
    app.add_handler(CommandHandler("risk_medium_remove", lambda u, c: admin.admin_risk_remove(u, c, "risk_medium")))
    app.add_handler(MessageHandler(filters.Document.ALL, admin.admin_handle_document))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    _get_logger().info("bot_starting", message="Бот запущен. Отправьте /start или текст в чат.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
