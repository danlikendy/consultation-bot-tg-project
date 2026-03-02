"""Админ-команды: только для пользователей из config.admin.telegram_ids."""
from __future__ import annotations

import asyncio
from pathlib import Path

from telegram import Update
from telegram.ext import ContextTypes
from telegram import ReplyKeyboardMarkup, ReplyKeyboardRemove, KeyboardButton

from src.core.config import get_config
from src.policy.overrides import (
    load_rules,
    rule_add,
    rule_remove,
    rule_set_text,
    save_rules,
)
from src.corpus.ingest import ingest_corpus


# Тексты кнопок админ-клавиатуры (должны совпадать с main._admin_keyboard)
ADMIN_BUTTONS = ("Админ-меню", "Правила", "Статус корпуса", "Переиндекс", "Список документов")


def is_admin(user_id: int | str | None) -> bool:
    if user_id is None:
        return False
    uid = int(user_id) if isinstance(user_id, str) else user_id
    return uid in get_config().admin.telegram_ids


async def handle_admin_button(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str) -> bool:
    """Обработка нажатия кнопки админа. Возвращает True если текст — одна из кнопок."""
    if text not in ADMIN_BUTTONS:
        return False
    if text == "Админ-меню":
        await admin_menu(update, context)
    elif text == "Правила":
        await admin_rules(update, context)
    elif text == "Статус корпуса":
        await admin_corpus_status(update, context)
    elif text == "Переиндекс":
        await admin_reindex(update, context)
    elif text == "Список документов":
        await admin_corpus_list(update, context)
    return True


async def admin_my_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Показать свой Telegram user ID (чтобы добавить в admin.telegram_ids в config)."""
    if not update.message or not update.effective_user:
        return
    uid = update.effective_user.id
    admin_list = get_config().admin.telegram_ids
    if uid in admin_list:
        await update.message.reply_text(f"Ваш ID: {uid}. Вы в списке админов.")
    else:
        await update.message.reply_text(
            f"Ваш Telegram ID: {uid}\n\n"
            f"Вы не в списке админов. Добавьте в config.yaml в admin.telegram_ids:\n"
            f"  telegram_ids: [1210635204, {uid}]"
        )


async def admin_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_admin(update.effective_user.id):
        if update.message:
            await update.message.reply_text(
                "Нет доступа. Отправьте /my_id чтобы узнать свой ID и добавить его в config.yaml (admin.telegram_ids)."
            )
        return
    text = (
        "Админ-панель\n\n"
        "Корпус (RAG):\n"
        "/reindex — переиндексировать документы\n"
        "/corpus_status — кол-во документов и чанков\n"
        "/corpus_list — список документов\n"
        "/corpus_delete <путь> — удалить документ и переиндексировать\n"
        "Отправка .txt файла — добавить документ в корпус\n\n"
        "Правила (policy):\n"
        "/rules — показать текущие правила\n"
        "/set_disclaimer — задать текст дисклеймера (след. сообщение)\n"
        "/set_escalation — задать сообщение эскалации\n"
        "/set_refusal — задать сообщение отказа\n"
        "/risk_high_add <слово> — добавить триггер высокого риска\n"
        "/risk_high_remove <слово> — убрать\n"
        "/risk_medium_add <слово> — добавить триггер среднего риска\n"
        "/risk_medium_remove <слово> — убрать"
    )
    await update.message.reply_text(text)


async def admin_reindex(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_admin(update.effective_user.id):
        if update.message:
            await update.message.reply_text("Нет доступа.")
        return
    await update.message.reply_text("Переиндексация запущена...")
    loop = asyncio.get_event_loop()
    try:
        n = await loop.run_in_executor(None, lambda: ingest_corpus(force_rebuild=True))
        await update.message.reply_text(f"Готово. Проиндексировано чанков: {n}")
    except Exception as e:
        await update.message.reply_text(f"Ошибка: {e}")


async def admin_corpus_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_admin(update.effective_user.id):
        if update.message:
            await update.message.reply_text("Нет доступа.")
        return
    cfg = get_config()
    corpus_dir = Path(cfg.paths.corpus_dir)
    files = list(corpus_dir.rglob("*.txt")) if corpus_dir.exists() else []
    try:
        import chromadb
        from chromadb.config import Settings
        client = chromadb.PersistentClient(
            path=cfg.paths.vector_store_path,
            settings=Settings(anonymized_telemetry=False),
        )
        coll = client.get_or_create_collection("corpus")
        count = coll.count()
    except Exception:
        count = 0
    await update.message.reply_text(
        f"Документов ( .txt ): {len(files)}\nЧанков в индексе: {count}"
    )


async def admin_corpus_list(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_admin(update.effective_user.id):
        if update.message:
            await update.message.reply_text("Нет доступа.")
        return
    cfg = get_config()
    corpus_dir = Path(cfg.paths.corpus_dir)
    if not corpus_dir.exists():
        await update.message.reply_text("Папка корпуса пуста или не создана.")
        return
    files = sorted(corpus_dir.rglob("*.txt"))
    paths = [str(f.relative_to(corpus_dir)).replace("\\", "/") for f in files]
    if not paths:
        await update.message.reply_text("Нет документов.")
        return
    text = "Документы:\n" + "\n".join(paths[:50])
    if len(paths) > 50:
        text += f"\n... и ещё {len(paths) - 50}"
    await update.message.reply_text(text)


async def admin_corpus_delete(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_admin(update.effective_user.id):
        if update.message:
            await update.message.reply_text("Нет доступа.")
        return
    args = (update.message.text or "").strip().split(maxsplit=1)
    if len(args) < 2:
        await update.message.reply_text("Использование: /corpus_delete <путь>, например demo/faq.txt")
        return
    rel = args[1].strip().replace("\\", "/").lstrip("/")
    if ".." in rel:
        await update.message.reply_text("Путь не должен содержать ..")
        return
    cfg = get_config()
    corpus_dir = Path(cfg.paths.corpus_dir).resolve()
    target = (corpus_dir / rel).resolve()
    if not target.exists() or not target.is_file():
        await update.message.reply_text("Файл не найден.")
        return
    try:
        target.relative_to(corpus_dir)
    except ValueError:
        await update.message.reply_text("Путь вне папки корпуса.")
        return
    if target.suffix != ".txt":
        await update.message.reply_text("Можно удалять только .txt файлы.")
        return
    try:
        target.unlink()
        await update.message.reply_text("Файл удалён. Запустите /reindex для обновления индекса.")
    except Exception as e:
        await update.message.reply_text(f"Ошибка: {e}")


def _admin_corpus_delete_sync(rel_path: str) -> str:
    """Синхронная удаление файла из корпуса (для вызова из executor при необходимости)."""
    cfg = get_config()
    corpus_dir = Path(cfg.paths.corpus_dir).resolve()
    rel = rel_path.strip().replace("\\", "/").lstrip("/")
    if ".." in rel:
        return "Путь недопустим."
    target = (corpus_dir / rel).resolve()
    if not target.exists() or not target.is_file():
        return "Файл не найден."
    try:
        target.relative_to(corpus_dir)
    except ValueError:
        return "Путь вне корпуса."
    if target.suffix != ".txt":
        return "Только .txt"
    try:
        target.unlink()
        return "Удалён. Выполните /reindex."
    except Exception as e:
        return str(e)


async def admin_rules(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_admin(update.effective_user.id):
        if update.message:
            await update.message.reply_text("Нет доступа.")
        return
    rules = load_rules()
    lines = ["Текущие правила (файл data/admin/policy_overrides.yaml):", ""]
    for k, v in rules.items():
        if isinstance(v, list):
            lines.append(f"{k}: {v}")
        else:
            lines.append(f"{k}: {str(v)[:200]}{'...' if len(str(v)) > 200 else ''}")
    text = "\n".join(lines)
    if len(text) > 4000:
        text = text[:4000] + "\n..."
    await update.message.reply_text(text)


async def admin_set_disclaimer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_admin(update.effective_user.id):
        if update.message:
            await update.message.reply_text("Нет доступа.")
        return
    context.user_data["admin_waiting"] = "disclaimer"
    await update.message.reply_text("Отправьте следующим сообщением новый текст дисклеймера.")


async def admin_set_escalation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_admin(update.effective_user.id):
        if update.message:
            await update.message.reply_text("Нет доступа.")
        return
    context.user_data["admin_waiting"] = "escalation_message"
    await update.message.reply_text("Отправьте следующим сообщением текст сообщения об эскалации.")


async def admin_set_refusal(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_admin(update.effective_user.id):
        if update.message:
            await update.message.reply_text("Нет доступа.")
        return
    context.user_data["admin_waiting"] = "refusal_message"
    await update.message.reply_text("Отправьте следующим сообщением текст сообщения об отказе.")


async def admin_risk_add(update: Update, context: ContextTypes.DEFAULT_TYPE, list_key: str) -> None:
    if not update.message or not is_admin(update.effective_user.id):
        if update.message:
            await update.message.reply_text("Нет доступа.")
        return
    args = (update.message.text or "").strip().split(maxsplit=2)
    if len(args) < 3:
        await update.message.reply_text(f"Использование: /risk_high_add <слово> или /risk_medium_add <слово>")
        return
    word = args[2].strip()
    if rule_add(list_key, word):
        await update.message.reply_text(f"Добавлено: {word}")
    else:
        await update.message.reply_text(f"Уже есть: {word}")


async def admin_risk_remove(update: Update, context: ContextTypes.DEFAULT_TYPE, list_key: str) -> None:
    if not update.message or not is_admin(update.effective_user.id):
        if update.message:
            await update.message.reply_text("Нет доступа.")
        return
    args = (update.message.text or "").strip().split(maxsplit=2)
    if len(args) < 3:
        await update.message.reply_text(f"Использование: /risk_high_remove <слово> или /risk_medium_remove <слово>")
        return
    word = args[2].strip()
    if rule_remove(list_key, word):
        await update.message.reply_text(f"Удалено: {word}")
    else:
        await update.message.reply_text(f"Не найдено: {word}")


async def admin_handle_pending(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Обработать ожидаемое сообщение от админа (текст для disclaimer и т.д.). Возвращает True если обработано."""
    if not update.message or not update.message.text:
        return False
    user_id = update.effective_user.id if update.effective_user else None
    if not is_admin(user_id):
        return False
    key = context.user_data.pop("admin_waiting", None)
    if not key:
        return False
    text = (update.message.text or "").strip()
    if key == "disclaimer":
        rule_set_text("disclaimer_text", text)
        await update.message.reply_text("Дисклеймер обновлён.")
    elif key == "escalation_message":
        rule_set_text("escalation_message", text)
        await update.message.reply_text("Сообщение эскалации обновлено.")
    elif key == "refusal_message":
        rule_set_text("refusal_message", text)
        await update.message.reply_text("Сообщение отказа обновлено.")
    else:
        await update.message.reply_text("Неизвестный тип.")
    return True


async def admin_handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Принять загруженный файл от админа и добавить в корпус."""
    if not update.message or not update.message.document:
        return
    if not is_admin(update.effective_user.id if update.effective_user else None):
        await update.message.reply_text("Загрузка документов доступна только администратору. Задайте вопрос текстом.")
        return
    doc = update.message.document
    if not doc.file_name or not doc.file_name.lower().endswith(".txt"):
        await update.message.reply_text("Принимаются только .txt файлы.")
        return
    cfg = get_config()
    uploads_dir = Path(cfg.paths.corpus_dir) / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    file = await context.bot.get_file(doc.file_id)
    dest = uploads_dir / doc.file_name
    await file.download_to_drive(dest)
    await update.message.reply_text(f"Документ сохранён: {dest.name}. Запустите /reindex для индексации.")
