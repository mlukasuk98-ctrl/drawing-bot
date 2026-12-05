"""
Telegram-бот «Рисуй каждый день»
Готовый пример на Python. Токен и ID НЕ вписывайте в этот файл:
добавьте их как переменные окружения BOT_TOKEN и ADMIN_ID.
"""

import os
import random
import logging
import hashlib
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Очищаем токен от лишних пробелов, переносов строк и слов
import re as _re
_raw = "".join(os.getenv("BOT_TOKEN", "").split())
_m = _re.search(r"\d+:[A-Za-z0-9_-]+", _raw)
BOT_TOKEN = _m.group(0) if _m else _raw
ADMIN_ID = os.getenv("ADMIN_ID", "").strip()  # необязательно; числовой Telegram user ID

IDEAS = [
    "Нарисуй милого котёнка, который выглядывает из коробки.",
    "Нарисуй чашку с горячим какао и маршмеллоу.",
    "Нарисуй маленький домик в горах на закате.",
    "Нарисуй фантастическую рыбку с узорами на плавниках.",
    "Нарисуй кроссовок с необычным дизайном.",
    "Нарисуй своего персонажа-супергероя.",
    "Нарисуй букет цветов в стеклянной банке.",
    "Нарисуй планету, на которой живут коты.",
    "Нарисуй смешного монстрика из простых фигур.",
    "Нарисуй любимую еду как персонажа мультфильма."
]

LESSONS = [
    ("Карандашный набросок", "Начни с простых форм: кругов, овалов и линий. Сначала намечай легко, затем уточняй контур."),
    ("Как рисовать глаза", "Наметь форму глаза, радужку и зрачок. Добавь блик и мягкую тень. Не дави сильно на карандаш."),
    ("Как передавать объём", "Определи, откуда падает свет. Светлую сторону оставь почти белой, тень сделай мягкими слоями штриховки."),
    ("Рисуем перспективу", "Проведи линию горизонта и выбери точку схода. Параллельные в глубину линии направляй к ней."),
    ("Смешивание цветов", "Начни с двух близких цветов, смешивай постепенно и пробуй сочетания сначала на черновике.")
]

EXAMPLES = [
    ("Котёнок из простых фигур", "Нарисуй большой круг для головы, два треугольника для ушей, маленький овал для носа и добавь глаза, усы и шерсть."),
    ("Цветок", "Нарисуй маленький круг в центре, вокруг него 6–8 овальных лепестков, затем стебель и два листика."),
    ("Пейзаж", "Раздели лист линией горизонта. Добавь горы треугольными силуэтами, солнце-круг и несколько слоёв цвета.")
]

def main_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎨 Идея, что нарисовать", callback_data="idea")],
        [InlineKeyboardButton("📚 Мини-урок", callback_data="lesson")],
        [InlineKeyboardButton("🖼️ Пример для перерисовки", callback_data="example")],
        [InlineKeyboardButton("🔎 Найти видеоурок", callback_data="video")],
        [InlineKeyboardButton("ℹ️ Помощь", callback_data="help")]
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "Привет! 🎨 Я бот «Рисуй каждый день».\n\n"
        "Здесь можно получить идею для рисунка, короткий урок, "
        "пример для перерисовки и подсказку, как найти видеоурок.\n"
        "Выбери действие в меню ниже!"
    )
    await update.message.reply_text(text, reply_markup=main_keyboard())

async def idea(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🎨 Идея дня:\n" + random.choice(IDEAS), reply_markup=main_keyboard())

async def lesson(update: Update, context: ContextTypes.DEFAULT_TYPE):
    title, body = random.choice(LESSONS)
    await update.message.reply_text(f"📚 {title}\n\n{body}", reply_markup=main_keyboard())

async def example(update: Update, context: ContextTypes.DEFAULT_TYPE):
    title, body = random.choice(EXAMPLES)
    await update.message.reply_text(f"🖼️ Пример для перерисовки: {title}\n\n{body}\n\n"
                                    "Совет: сначала повтори крупные формы, а потом добавь детали.",
                                    reply_markup=main_keyboard())

async def video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✏️ Уроки для начинающих", url="https://www.youtube.com/results?search_query=уроки+рисования+для+начинающих")],
        [InlineKeyboardButton("👁️ Рисуем глаза", url="https://www.youtube.com/results?search_query=как+рисовать+глаза+урок")],
        [InlineKeyboardButton("🐱 Рисуем животных", url="https://www.youtube.com/results?search_query=как+рисовать+животных+урок")],
        [InlineKeyboardButton("🏞️ Рисуем пейзаж", url="https://www.youtube.com/results?search_query=урок+рисования+пейзажа")]
    ])
    await update.message.reply_text("🎬 Выбери тему — откроется поиск видеоуроков на YouTube:", reply_markup=keyboard)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Команды бота:\n/start — главное меню\n/idea — идея для рисунка\n"
        "/lesson — короткий урок\n/example — пример для перерисовки\n"
        "/video — поиск видеоуроков\n\n"
        "Можно также нажимать кнопки в главном меню.",
        reply_markup=main_keyboard()
    )

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    action = query.data
    if action == "idea":
        title, text = "🎨 Идея дня", random.choice(IDEAS)
    elif action == "lesson":
        title, text = random.choice(LESSONS)
    elif action == "example":
        title, text = random.choice(EXAMPLES)
        text = text + "\n\nСовет: сначала повтори крупные формы, а потом добавь детали."
    elif action == "video":
        await query.message.reply_text(
            "🎬 Выбери тему видеоурока:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("✏️ Для начинающих", url="https://www.youtube.com/results?search_query=уроки+рисования+для+начинающих")],
                [InlineKeyboardButton("👁️ Глаза", url="https://www.youtube.com/results?search_query=как+рисовать+глаза+урок")],
                [InlineKeyboardButton("🐱 Животные", url="https://www.youtube.com/results?search_query=как+рисовать+животных+урок")]
            ])
        )
        return
    else:
        await query.message.reply_text(
            "Нажимай кнопки: идея, мини-урок, пример или видеоурок.",
            reply_markup=main_keyboard()
        )
        return
    await query.message.reply_text(f"{title}\n\n{text}", reply_markup=main_keyboard())

async def unknown_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Я пока отвечаю с помощью кнопок и команд. Выбери нужный раздел ниже 😊",
        reply_markup=main_keyboard()
    )

def main():
    if not BOT_TOKEN:
        raise RuntimeError(
            "Не найден BOT_TOKEN. Добавьте токен в переменные окружения "
            "на платформе запуска. Не отправляйте токен в чат."
        )
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("idea", idea))
    app.add_handler(CommandHandler("lesson", lesson))
    app.add_handler(CommandHandler("example", example))
    app.add_handler(CommandHandler("video", video))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, unknown_text))
    # Адрес сайта на Render подставляется автоматически (RENDER_EXTERNAL_URL).
    # Если его нет, бот работает по-старому (polling), как раньше.
    base_url = (os.getenv("WEBHOOK_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
    if base_url:
        port = int(os.getenv("PORT", "10000"))
        secret = hashlib.sha256(BOT_TOKEN.encode()).hexdigest()[:48]
        logger.info("Бот запущен (webhook), порт %s", port)
        app.run_webhook(
            listen="0.0.0.0",
            port=port,
            url_path="telegram",
            webhook_url=f"{base_url}/telegram",
            secret_token=secret,
            drop_pending_updates=True,
        )
    else:
        logger.info("Бот запущен (polling)")
        app.run_polling()

if __name__ == "__main__":
    main()
