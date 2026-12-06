
import os
import random
import logging

from telegram import (
    Update,
    ReplyKeyboardMarkup,
    KeyboardButton,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

# Назва бота
BOT_NAME = "🎨 Малюй щодня"

# Ідеї для малювання
DRAWINGS = {
    "🐾 Тварини": [
        "Котик", "Собака", "Лисиця", "Вовк", "Ведмідь",
        "Заєць", "Їжачок", "Панда", "Тигр", "Лев",
        "Жираф", "Слон", "Мавпа", "Коала", "Пінгвін",
        "Черепаха", "Дельфін", "Акула", "Метелик", "Папуга"
    ],
    "✨ Фантазія": [
        "Дракон", "Єдиноріг", "Русалка", "Робот", "Інопланетянин",
        "Чарівник", "Фея", "Супергерой", "Замок", "Чарівна паличка"
    ],
    "🌿 Природа": [
        "Квітка", "Троянда", "Сонце", "Місяць", "Веселка",
        "Дерево", "Гори", "Водоспад", "Хмари", "Пейзаж"
    ],
    "🚗 Транспорт": [
        "Автомобіль", "Літак", "Гелікоптер", "Корабель", "Поїзд",
        "Велосипед", "Ракета", "Мотоцикл", "Автобус", "Підводний човен"
    ],
    "🍓 Їжа": [
        "Полуниця", "Яблуко", "Банан", "Піца", "Морозиво",
        "Торт", "Пончик", "Кавун", "Морозиво на паличці", "Цукерка"
    ],
}

STYLES = [
    "Мультяшний стиль",
    "Милий стиль",
    "Реалістичний стиль",
    "Піксельний стиль",
    "Магічний стиль",
    "3D-стиль",
    "Мінімалістичний стиль",
    "Комікс-стиль",
    "Акварельний стиль",
    "Космічний стиль",
]

DIFFICULTIES = [
    "Легкий рівень",
    "Середній рівень",
    "Складний рівень",
    "Дуже складний рівень",
]

def get_keyboard():
    keyboard = [
        [KeyboardButton("🎲 Випадковий малюнок")],
        [KeyboardButton("🐾 Тварини"), KeyboardButton("✨ Фантазія")],
        [KeyboardButton("🌿 Природа"), KeyboardButton("🚗 Транспорт")],
        [KeyboardButton("🍓 Їжа")],
        [KeyboardButton("📚 Мініурок"), KeyboardButton("💡 Ідея дня")],
        [KeyboardButton("🎥 Відеоуроки"), KeyboardButton("ℹ️ Допомога")],
    ]
    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )

def get_all_drawings():
    result = []
    for category, names in DRAWINGS.items():
        for name in names:
            for style in STYLES:
                for difficulty in DIFFICULTIES:
                    result.append({
                        "name": name,
                        "category": category,
                        "style": style,
                        "difficulty": difficulty,
                    })
    return result

ALL_DRAWINGS = get_all_drawings()

def get_random_drawing(context):
    seen = context.user_data.setdefault("seen_drawings", [])

    available = [
        item for item in ALL_DRAWINGS
        if item["name"] + "|" + item["style"] + "|" + item["difficulty"]
        not in seen
    ]

    if not available:
        seen.clear()
        available = ALL_DRAWINGS.copy()

    drawing = random.choice(available)

    key = (
        drawing["name"] + "|" +
        drawing["style"] + "|" +
        drawing["difficulty"]
    )

    seen.append(key)
    return drawing

def drawing_text(drawing):
    return (
        "🎨 ТВОЄ ЗАВДАННЯ НА СЬОГОДНІ!\n\n"
        f"🖌 Намалюй: {drawing['name']}\n"
        f"📂 Категорія: {drawing['category']}\n"
        f"🎭 Стиль: {drawing['style']}\n"
        f"⭐ Рівень: {drawing['difficulty']}\n\n"
        "📖 Як почати:\n"
        "1️⃣ Намалюй прості основні форми.\n"
        "2️⃣ Додай деталі.\n"
        "3️⃣ Обведи контури.\n"
        "4️⃣ Розфарбуй малюнок.\n\n"
        "💪 У тебе все вийде!"
    )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Привіт! Це {BOT_NAME}!\n\n"
        "Тут ти знайдеш багато ідей для малювання.\n"
        "Натискай кнопку та отримуй нове завдання! 🎨",
        reply_markup=get_keyboard()
    )

async def random_drawing(update: Update, context: ContextTypes.DEFAULT_TYPE):
    drawing = get_random_drawing(context)
    await update.message.reply_text(drawing_text(drawing))

async def category_drawing(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    category: str
):
    names = DRAWINGS[category]
    name = random.choice(names)
    style = random.choice(STYLES)
    difficulty = random.choice(DIFFICULTIES)

    drawing = {
        "name": name,
        "category": category,
        "style": style,
        "difficulty": difficulty,
    }

    await update.message.reply_text(drawing_text(drawing))

async def mini_lesson(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lessons = [
        "🐱 Мініурок: Котик\n\n"
        "1. Намалюй велике коло для голови.\n"
        "2. Додай два трикутники-вушка.\n"
        "3. Намалюй очі, носик і вуса.\n"
        "4. Розфарбуй котика.",

        "🌸 Мініурок: Квітка\n\n"
        "1. Намалюй маленьке коло.\n"
        "2. Навколо додай пелюстки.\n"
        "3. Намалюй стебло та листочки.\n"
        "4. Розфарбуй квітку.",

        "🏠 Мініурок: Будинок\n\n"
        "1. Намалюй квадрат.\n"
        "2. Зверху додай дах.\n"
        "3. Намалюй двері та вікна.\n"
        "4. Додай кольори й деталі.",
        
        "🐟 Мініурок: Рибка\n\n"
        "1. Намалюй овал.\n"
        "2. Додай трикутний хвостик.\n"
        "3. Намалюй око та плавці.\n"
        "4. Розфарбуй рибку."
    ]

    await update.message.reply_text(random.choice(lessons))

async def idea_of_day(update: Update, context: ContextTypes.DEFAULT_TYPE):
    drawing = random.choice(ALL_DRAWINGS)
    await update.message.reply_text(
        "💡 ІДЕЯ ДНЯ!\n\n" + drawing_text(drawing)
    )

async def video_lessons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎥 Відеоуроки з малювання:\n\n"
        "🐱 Котик:\n"
        "https://www.youtube.com/results?search_query=як+намалювати+котика\n\n"
        "🌸 Квітка:\n"
        "https://www.youtube.com/results?search_query=як+намалювати+квітку\n\n"
        "🐉 Дракон:\n"
        "https://www.youtube.com/results?search_query=як+намалювати+дракона\n\n"
        "🏠 Будинок:\n"
        "https://www.youtube.com/results?search_query=як+намалювати+будинок"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ℹ️ ДОПОМОГА\n\n"
        "🎲 Випадковий малюнок — нове завдання.\n"
        "🐾 Категорії — вибір теми.\n"
        "📚 Мініурок — прості інструкції.\n"
        "💡 Ідея дня — нове натхнення.\n"
        "🎥 Відеоуроки — пошук уроків на YouTube."
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "🎲 Випадковий малюнок":
        await random_drawing(update, context)

    elif text in DRAWINGS:
        await category_drawing(update, context, text)

    elif text == "📚 Мініурок":
        await mini_lesson(update, context)

    elif text == "💡 Ідея дня":
        await idea_of_day(update, context)

    elif text == "🎥 Відеоуроки":
        await video_lessons(update, context)

    elif text == "ℹ️ Допомога":
        await help_command(update, context)

    else:
        await update.message.reply_text(
            "Обери одну з кнопок меню 👇",
            reply_markup=get_keyboard()
        )

def main():
    token = os.getenv("BOT_TOKEN")

    if not token:
        raise RuntimeError(
            "Не знайдено BOT_TOKEN. Додай його в Environment Variables на Render."
        )

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        handle_message
    ))

    print("Бот запускається...")
    app.run_polling()

if __name__ == "__main__":
    main()
