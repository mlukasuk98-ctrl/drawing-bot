

import os
import logging

from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(level=logging.INFO)

ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

def menu():
    buttons = [
        [KeyboardButton("🥤 Безалкогольні напої")],
        [KeyboardButton("📸 Порівняти напої")],
        [KeyboardButton("🥂 Дитяче шампанське")],
        [KeyboardButton("🔍 Що означає 0,0%?")],
        [KeyboardButton("💬 Зв'язатися з адміністратором")],
    ]
    return ReplyKeyboardMarkup(buttons, resize_keyboard=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["contact_admin"] = False
    await update.message.reply_text(
        "Вітаю! 🥤\n\n"
        "Тут можна дізнатися про безалкогольні напої, "
        "порівняти їхні етикетки та поставити запитання адміністратору.",
        reply_markup=menu()
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    message = update.message
    text = message.text or ""

    if context.user_data.get("contact_admin"):
        if not ADMIN_ID:
            await message.reply_text("Адміністратор ще не налаштував зв'язок.")
            return

        sent = await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                "📩 Повідомлення адміністратору\n"
                f"Від: {user.first_name}\n"
                f"ID: {user.id}\n\n"
                f"{text}"
            )
        )

        context.bot_data.setdefault("admin_messages", {})[
            sent.message_id
        ] = user.id

        await message.reply_text(
            "✅ Повідомлення надіслано адміністратору. "
            "Коли він відповість, ти отримаєш повідомлення."
        )
        context.user_data["contact_admin"] = False
        return

    if text == "🥤 Безалкогольні напої":
        await message.reply_text(
            "🥤 Ідеї безалкогольних напоїв:\n\n"
            "🍋 Лимонад\n"
            "🍓 Полуничний напій\n"
            "🍊 Апельсиновий сік\n"
            "🍏 Яблучний сік\n"
            "🫐 Ягідний морс\n"
            "💧 Вода з фруктами"
        )

    elif text == "📸 Порівняти напої":
        context.user_data["compare_mode"] = True
        await message.reply_text(
            "📸 Надішли фото етикеток двох безалкогольних напоїв.\n\n"
            "Я допоможу перевірити склад, цукор, алергени "
            "та позначки на упаковці."
        )

    elif text == "🥂 Дитяче шампанське":
        await message.reply_text(
            "🥂 Для дитячого свята обирайте безалкогольний "
            "газований напій.\n\n"
            "Перевіряйте етикетку:\n"
            "✅ Позначка 0,0% алкоголю\n"
            "✅ Зрозумілий склад\n"
            "✅ Інформація про цукор\n"
            "✅ Попередження про алергени"
        )

    elif text == "🔍 Що означає 0,0%?":
        await message.reply_text(
            "🔍 Позначка 0,0% означає, що виробник заявляє "
            "про відсутність алкоголю на рівні, зазначеному на етикетці.\n\n"
            "Завжди перевіряй повний склад і маркування продукту."
        )

    elif text == "💬 Зв'язатися з адміністратором":
        context.user_data["contact_admin"] = True
        await message.reply_text(
            "💬 Напиши своє повідомлення адміністратору.\n"
            "Наприклад: «Привіт! Як справи?»"
        )

    else:
        await message.reply_text(
            "Обери потрібну кнопку в меню 👇",
            reply_markup=menu()
        )

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    user = update.effective_user

    if not context.user_data.get("compare_mode"):
        await message.reply_text(
            "Щоб надіслати фото для порівняння, спочатку натисни "
            "«📸 Порівняти напої»."
        )
        return

    if not ADMIN_ID:
        await message.reply_text(
            "Порівняння фото поки не налаштоване адміністратором."
        )
        return

    await context.bot.send_photo(
        chat_id=ADMIN_ID,
        photo=message.photo[-1].file_id,
        caption=f"📸 Фото для порівняння від {user.first_name} (ID: {user.id})"
    )

    await message.reply_text(
        "✅ Фото надіслано адміністратору. "
        "Можеш надіслати друге фото."
    )

async def admin_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message

    if update.effective_user.id != ADMIN_ID:
        return

    if not message.reply_to_message:
        return

    admin_messages = context.bot_data.get("admin_messages", {})
    user_id = admin_messages.get(message.reply_to_message.message_id)

    if user_id:
        await context.bot.send_message(
            chat_id=user_id,
            text="💬 Відповідь адміністратора:\n\n" + (message.text or "")
        )
        await message.reply_text("✅ Відповідь надіслана користувачу.")

async def main_start():
    token = os.getenv("BOT_TOKEN")

    if not token:
        raise RuntimeError("Додай BOT_TOKEN у Render Environment.")

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.User(ADMIN_ID) & filters.TEXT, admin_reply)
    )
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("Бот запускається!")
    app.run_polling()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main_start())
