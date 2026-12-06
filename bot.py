import io
import logging
import os
import random
from urllib.parse import quote_plus

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    Update,
)
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

try:
    from PIL import Image, ImageDraw
    PIL_OK = True
except Exception:
    PIL_OK = False

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def _clean_env(name: str, strip_slash: bool = False) -> str:
    val = os.getenv(name, "")
    val = (
        val.replace("\\n", "")
        .replace("\\r", "")
        .replace("\n", "")
        .replace("\r", "")
        .strip()
    )
    if strip_slash:
        val = val.rstrip("/")
    return val


BOT_TOKEN = _clean_env("BOT_TOKEN")
WEBHOOK_URL = _clean_env("WEBHOOK_URL", strip_slash=True)
PORT = int(_clean_env("PORT") or "10000")

BTN_IDEA = "💡 Идея что намалювати"
BTN_LESSON = "📘 Міні-урок"
BTN_STEPS = "🎲 Приклад (4 кроки)"
BTN_VIDEO = "🎬 Відеоуроки"


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton(BTN_IDEA), KeyboardButton(BTN_LESSON)],
            [KeyboardButton(BTN_STEPS), KeyboardButton(BTN_VIDEO)],
        ],
        resize_keyboard=True,
    )


def render_four_steps_image(topic: str = "Кіт") -> io.BytesIO:
    img = Image.new("RGB", (800, 800), (255, 250, 240))
    draw = ImageDraw.Draw(img)

    # 4 квадранта для 4 кроків малювання
    cells = [
        (20, 20, 390, 390),
        (410, 20, 780, 390),
        (20, 410, 390, 780),
        (410, 410, 780, 780),
    ]
    for idx, (x1, y1, x2, y2) in enumerate(cells, start=1):
        draw.rectangle([x1, y1, x2, y2], outline=(60, 60, 60), width=3)
        draw.text((x1 + 15, y1 + 12), f"Крок {idx}: {topic}", fill=(30, 30, 30))

    # Крок 1: базове коло
    draw.ellipse([90, 110, 320, 340], outline=(30, 30, 30), width=4)
    # Крок 2: вуха
    draw.polygon([(115, 130), (140, 65), (175, 115)], outline=(30, 30, 30), width=4)
    draw.polygon([(235, 115), (270, 65), (295, 130)], outline=(30, 30, 30), width=4)
    # Крок 3: очі і ніс
    draw.ellipse([500, 520, 535, 555], fill=(30, 30, 30))
    draw.ellipse([615, 520, 650, 555], fill=(30, 30, 30))
    draw.polygon([(565, 565), (585, 565), (575, 580)], fill=(220, 90, 90))
    # Крок 4: фінальний контур і вуса
    draw.ellipse([460, 470, 690, 700], outline=(30, 30, 30), width=4)
    draw.line([430, 575, 515, 565], fill=(30, 30, 30), width=3)
    draw.line([635, 565, 720, 575], fill=(30, 30, 30), width=3)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Привіт! Я допоможу з малюванням. Обери дію в меню нижче:",
        reply_markup=main_menu_keyboard(),
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (update.message.text or "").strip()

    if text == BTN_IDEA:
        ideas = [
            "Космічний кіт у скафандрі серед зірок",
            "Затишний будиночок на дереві в осінньому лісі",
            "Летючий автомобіль над вечірнім містом",
        ]
        await update.message.reply_text(f"Ідея для малювання: {random.choice(ideas)}")

    elif text == BTN_LESSON:
        await update.message.reply_text(
            "Міні-урок: починай малюнок зі світлих базових форм (кола, овали, лінії осей), "
            "не тисни сильно на олівець, і лише потім додавай деталі та тіні."
        )

    elif text == BTN_STEPS:
        if not PIL_OK:
            await update.message.reply_text("Бібліотека Pillow недоступна на сервері.")
            return
        img_buf = render_four_steps_image("Кіт")
        await update.message.reply_photo(
            photo=img_buf,
            caption="Приклад розбивки на 4 кроки.",
        )

    elif text == BTN_VIDEO:
        query = quote_plus("як намалювати кота поетапно для початківців")
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton("Шукати відеоуроки на YouTube", url=f"https://www.youtube.com/results?search_query={query}")]]
        )
        await update.message.reply_text("Ось пошук відеоуроків:", reply_markup=kb)

    else:
        await update.message.reply_text(
            "Скористайся кнопками меню нижче або надішли /start.",
            reply_markup=main_menu_keyboard(),
        )


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN не задан или пуст после очистки.")

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    if WEBHOOK_URL:
        url_path = BOT_TOKEN.replace(":", "")
        app.run_webhook(
            listen="0.0.0.0",
            port=PORT,
            url_path=url_path,
            webhook_url=f"{WEBHOOK_URL}/{url_path}",
        )
    else:
        app.run_polling()


if __name__ == "__main__":
    main()
