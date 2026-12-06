import asyncio
import io
import logging
import math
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

TOKEN = os.getenv("BOT_TOKEN", "").strip()
WEBHOOK_URL = (
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "").replace("\\n", "").replace("\n", "").replace("\r", "").strip().rstrip("/")    
    .replace("\\n", "")
    .replace("\n", "")
    .replace("\r", "")
    .strip()
    .rstrip("/")
) = os.getenv("WEBHOOK_URL", "").strip().rstrip("/")
PORT = int(os.getenv("PORT", "10000"))

K = 2  # Множник якості перед ресайзом у 800x800

BTN_IDEA = "💡 Ідея що намалювати"
BTN_LESSON = "📘 Міні-урок"
BTN_EXAMPLE = "🎲 Приклад (4 кроки)"
BTN_VIDEO = "🎬 Відеоуроки"

MENU = {}
_LAST_PICK_IDX = None


def main_keyboard() -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(BTN_IDEA), KeyboardButton(BTN_EXAMPLE)],
        [KeyboardButton(BTN_LESSON), KeyboardButton(BTN_VIDEO)],
    ]
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)


def yt(query: str) -> str:
    return f"https://www.youtube.com/results?search_query={quote_plus(query)}"


# ====== Ідеї що намалювати (рандом) ======
IDEAS = [
    ("Нічний маяк під грозовими хмарами", "Складний контраст темного неба, мокрого каменю та теплого променя світла."),
    ("Футуристичний аванпост на іншій планеті", "Поєднай геометрію споруд, нерівний рельєф і дальній горизонт."),
    ("Старовинна майстерня годинникаря", "Багато дрібних деталей, шестерні, інструменти та м'яке світло на столі."),
    ("Підводна станція або руїни серед коралів", "Цікава атмосфера глибини, промені світла зверху та плавні форми."),
    ("Динамічний кадр погоні в міському потоці", "Використай лінії руху, нахил камери та різкий акцент на головному об'єкті."),
    ("Портал або стародавній артефакт у печері", "Сильний центр композиції, підсвічування навколо об'єкта та темні краї кадру."),
]


async def send_idea(message):
    title, desc = random.choice(IDEAS)
    text = f"💡 <b>Ідея:</b> {title}\n\n{desc}\n\n<i>Тисни кнопку ще раз для нової випадкової ідеї.</i>"
    await message.reply_text(text, parse_mode="HTML", reply_markup=main_keyboard())


# ====== Міні-урок ======
MINI_LESSONS = [
    (
        "Композиція та правило третин",
        "1. Поділи лист/полотно лініями на 3 частини по горизонталі й вертикалі.\n"
        "2. Головний об'єкт став не в мертвий центр, а на перетин ліній.\n"
        "3. Залиш «повітря» в напрямку погляду або руху об'єкта.",
    ),
    (
        "Світлотінь без «брудних» тіней",
        "1. Визнач один чіткий напрямок джерела світла.\n"
        "2. Не роби тінь чисто чорною — змішуй її з холодним або комплементарним відтінком.\n"
        "3. Залишай найяскравіший блік тільки на найближчих до світла гранях.",
    ),
    (
        "Перспектива у двох точках сходу",
        "1. Проведи лінію горизонту на рівні очей.\n"
        "2. Постав дві точки сходу ліворуч і праворуч.\n"
        "3. Усі паралельні ребра об'єкта веди до відповідної точки сходу.",
    ),
]


async def send_lesson(message):
    title, body = random.choice(MINI_LESSONS)
    text = f"📘 <b>Міні-урок: {title}</b>\n\n{body}"
    await message.reply_text(text, parse_mode="HTML", reply_markup=main_keyboard())


# ====== Покращені 4-крокові малюнки + рандом ======
INK = "#1e293b"
GUIDE = "#cbd5e1"
SHADOW = "#cbd5e1"
HIGHLIGHT = "#ffffff"


def _pt(cx, cy, x, y):
    return (cx + x, cy + y)


def _spline(d, st, m, cx, cy, pts, col=None, guide=False, w=5, closed=False):
    if st < m or (guide and st > 2):
        return
    if len(pts) < 2:
        return
    sampled = []
    n = len(pts)
    segments = n if closed else n - 1
    for i in range(segments):
        p0 = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
        p1 = pts[i % n]
        p2 = pts[(i + 1) % n] if closed else pts[min(n - 1, i + 1)]
        p3 = pts[(i + 2) % n] if closed else pts[min(n - 1, i + 2)]
        steps_n = 16
        for s in range(steps_n):
            t = s / steps_n
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * (
                (2 * p1[0])
                + (-p0[0] + p2[0]) * t
                + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3
            )
            y = 0.5 * (
                (2 * p1[1])
                + (-p0[1] + p2[1]) * t
                + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3
            )
            sampled.append(_pt(cx, cy, x, y))
    if not closed:
        sampled.append(_pt(cx, cy, pts[-1][0], pts[-1][1]))

    if guide:
        d.line(sampled, fill=GUIDE, width=3)
        return
    if col and st == 4 and len(sampled) >= 3:
        d.polygon(sampled, fill=col)
    d.line(sampled + ([sampled[0]] if closed else []), fill=INK, width=w)


def _e(d, st, m, cx, cy, b, col, guide=False, w=5):
    if st < m or (guide and st > 2):
        return
    box = (cx + b[0], cy + b[1], cx + b[2], cy + b[3])
    if guide:
        d.ellipse(box, outline=GUIDE, width=3)
    elif st == 4 and col:
        d.ellipse(box, fill=col, outline=INK, width=w)
    else:
        d.ellipse(box, outline=INK, width=w)


def _r(d, st, m, cx, cy, b, col, radius=10, w=5):
    if st < m:
        return
    box = (cx + b[0], cy + b[1], cx + b[2], cy + b[3])
    if st == 4 and col:
        d.rounded_rectangle(box, radius=radius, fill=col, outline=INK, width=w)
    else:
        d.rounded_rectangle(box, radius=radius, outline=INK, width=w)


def _l(d, st, m, cx, cy, pts, guide=False, w=5):
    if st < m or (guide and st > 2):
        return
    d.line([_pt(cx, cy, x, y) for x, y in pts], fill=GUIDE if guide else INK, width=3 if guide else w)


def _gear_pts(r_in, r_out, teeth=10):
    pts = []
    for i in range(teeth):
        a0 = 2 * math.pi * i / teeth
        a1 = a0 + math.pi / (teeth * 1.3)
        a2 = a0 + math.pi / teeth
        a3 = a0 + 1.6 * math.pi / teeth
        pts.append((r_in * math.cos(a0), r_in * math.sin(a0)))
        pts.append((r_out * math.cos(a1), r_out * math.sin(a1)))
        pts.append((r_out * math.cos(a2), r_out * math.sin(a2)))
        pts.append((r_in * math.cos(a3), r_in * math.sin(a3)))
    return pts


def s_gear(d, st, cx, cy):
    _l(d, st, 1, cx, cy, [(-125, 0), (125, 0)], True)
    _l(d, st, 1, cx, cy, [(0, -125), (0, 125)], True)
    if st == 4:
        _e(d, st, 4, cx, cy, (-96, -86, 108, 108), SHADOW, w=2)
    _spline(d, st, 1, cx, cy, _gear_pts(74, 96, teeth=10), "#94a3b8", w=5, closed=True)
    _e(d, st, 2, cx, cy, (-48, -48, 48, 48), "#e2e8f0", w=4)
    for k in range(4):
        ang = k * math.pi / 2 + math.pi / 4
        x2, y2 = 68 * math.cos(ang), 68 * math.sin(ang)
        _l(d, st, 3, cx, cy, [(0, 0), (x2, y2)], w=5)
    _e(d, st, 3, cx, cy, (-18, -18, 18, 18), "#475569", w=4)
    if st == 4:
        _e(d, st, 4, cx, cy, (-72, -72, -54, -54), HIGHLIGHT, w=2)


def s_crystal(d, st, cx, cy):
    cy += 8
    _l(d, st, 1, cx, cy, [(0, -130), (0, 115)], True)
    if st == 4:
        _e(d, st, 4, cx, cy, (-95, 76, 102, 104), SHADOW, w=2)
    _spline(d, st, 1, cx, cy, [(-86, 86), (-64, 48), (64, 48), (86, 86)], "#64748b", w=5, closed=True)
    _spline(d, st, 1, cx, cy, [(0, -118), (38, -42), (28, 52), (-28, 52), (-38, -42)], "#38bdf8", w=5, closed=True)
    _spline(d, st, 2, cx, cy, [(-38, -16), (-74, 24), (-52, 56), (-24, 52)], "#0284c7", w=4, closed=True)
    _spline(d, st, 2, cx, cy, [(38, -16), (74, 24), (52, 56), (24, 52)], "#7dd3fc", w=4, closed=True)
    _l(d, st, 3, cx, cy, [(0, -118), (0, 52)], w=3)
    _l(d, st, 3, cx, cy, [(-38, -42), (38, -42)], w=3)
    if st == 4:
        _spline(d, st, 4, cx, cy, [(-4, -98), (-22, -40), (-12, -36)], "#e0f2fe", w=2, closed=True)


def s_helmet(d, st, cx, cy):
    cy += 6
    _l(d, st, 1, cx, cy, [(0, -125), (0, 120)], True)
    if st == 4:
        _e(d, st, 4, cx, cy, (-84, 82, 96, 108), SHADOW, w=2)
    _spline(
        d, st, 1, cx, cy,
        [(0, -112), (76, -96), (92, -16), (74, 78), (-74, 78), (-92, -16), (-76, -96)],
        "#f8fafc", w=5, closed=True,
    )
    _r(d, st, 2, cx, cy, (-66, 74, 66, 96), "#94a3b8", radius=10, w=4)
    _e(d, st, 2, cx, cy, (-104, -22, -78, 18), "#ef4444", w=4)
    _e(d, st, 2, cx, cy, (78, -22, 104, 18), "#ef4444", w=4)
    _spline(
        d, st, 3, cx, cy,
        [(-56, -66), (56, -66), (64, 18), (0, 44), (-64, 18)],
        "#0f172a", w=4, closed=True,
    )
    if st == 4:
        _l(d, st, 4, cx, cy, [(-38, -48), (-16, -18)], w=5)
        _l(d, st, 4, cx, cy, [(-24, -48), (-8, -26)], w=3)


def s_key(d, st, cx, cy):
    _l(d, st, 1, cx, cy, [(-115, 0), (115, 0)], True)
    if st == 4:
        _spline(d, st, 4, cx, cy, [(-96, 14), (108, 14), (108, 28), (-96, 28)], SHADOW, w=2, closed=True)
    _e(d, st, 1, cx, cy, (-108, -54, -12, 42), "#fbbf24", w=5)
    _e(d, st, 2, cx, cy, (-84, -30, -36, 18), "#ffffff", w=4)
    _r(d, st, 2, cx, cy, (-14, -11, 98, 11), "#f59e0b", radius=5, w=4)
    _spline(
        d, st, 3, cx, cy,
        [(48, 11), (96, 11), (96, 54), (76, 54), (76, 34), (62, 34), (62, 56), (48, 56)],
        "#d97706", w=4, closed=True,
    )
    if st == 4:
        _l(d, st, 4, cx, cy, [(-88, -38), (-56, -46)], w=4)


def s_safe(d, st, cx, cy):
    _l(d, st, 1, cx, cy, [(0, -115), (0, 115)], True)
    if st == 4:
        _r(d, st, 4, cx, cy, (-88, -76, 104, 96), SHADOW, radius=16, w=2)
    _r(d, st, 1, cx, cy, (-92, -84, 92, 84), "#64748b", radius=16, w=5)
    _r(d, st, 2, cx, cy, (-70, -64, 70, 64), "#94a3b8", radius=12, w=4)
    _e(d, st, 3, cx, cy, (-34, -34, 34, 34), "#e2e8f0", w=4)
    _e(d, st, 3, cx, cy, (-12, -12, 12, 12), "#ef4444", w=3)
    _r(d, st, 3, cx, cy, (44, -26, 58, 28), "#cbd5e1", radius=5, w=3)
    if st == 4:
        _l(d, st, 4, cx, cy, [(-72, -70), (-26, -70)], w=4)


def s_visor(d, st, cx, cy):
    _l(d, st, 1, cx, cy, [(-125, 0), (125, 0)], True)
    if st == 4:
        _spline(d, st, 4, cx, cy, [(-105, -24), (112, -24), (96, 38), (-96, 38)], SHADOW, w=2, closed=True)
    _spline(
        d, st, 1, cx, cy,
        [(-112, -38), (-24, -44), (0, -24), (24, -44), (112, -38), (94, 28), (16, 22), (0, 6), (-16, 22), (-94, 28)],
        "#334155", w=5, closed=True,
    )
    _spline(d, st, 2, cx, cy, [(-92, -24), (-28, -28), (-22, 12), (-80, 16)], "#22d3ee", w=4, closed=True)
    _spline(d, st, 2, cx, cy, [(28, -28), (92, -24), (80, 16), (22, 12)], "#22d3ee", w=4, closed=True)
    _e(d, st, 3, cx, cy, (-10, -16, 10, 4), "#f97316", w=3)
    if st == 4:
        _l(d, st, 4, cx, cy, [(-78, -16), (-48, -18)], w=4)
        _l(d, st, 4, cx, cy, [(42, -16), (72, -18)], w=4)


STEP_EXAMPLES = [
    (
        "Механічна шестерня",
        s_gear,
        [
            "Намалюй перехрестя осей і зубчастий контур шестерні.",
            "Додай внутрішнє кільце.",
            "Намалюй 4 спиці та центральну вісь.",
            "Розфарбуй, додай тінь і блік.",
        ],
    ),
    (
        "Енергетичний кристал",
        s_crystal,
        [
            "Намалюй вісь, основу-постамент і центральний кристал.",
            "Додай ліву та праву грані кристалів.",
            "Проведи внутрішні ребра для об'єму.",
            "Розфарбуй, додай тінь і світлий блік.",
        ],
    ),
    (
        "Космічний шолом",
        s_helmet,
        [
            "Намалюй вісь і плавний корпус шолома.",
            "Додай нижній комір та бічні кріплення.",
            "Намалюй темний візор по центру.",
            "Розфарбуй, додай тінь і відблиски на склі.",
        ],
    ),
    (
        "Старовинний ключ",
        s_key,
        [
            "Намалюй осьову лінію та зовнішнє кільце руків'я.",
            "Додай внутрішній отвір і прямий стрижень.",
            "Намалюй борідку ключа з зубцями.",
            "Розфарбуй, додай тінь під ключем і блік.",
        ],
    ),
    (
        "Захисний сейф",
        s_safe,
        [
            "Намалюй вісь і закруглений корпус сейфа.",
            "Додай внутрішню рамку дверцят.",
            "Намалюй кодовий диск, центр і ручку.",
            "Розфарбуй, додай падаючу тінь і відблиск.",
        ],
    ),
    (
        "Футуристичний візор",
        s_visor,
        [
            "Намалюй лінію горизонту та форму оправи.",
            "Додай ліву й праву лінзи.",
            "Намалюй центральний елемент на переніссі.",
            "Розфарбуй, додай тінь і бліки на лінзах.",
        ],
    ),
]


def pick_random_example_index() -> int:
    global _LAST_PICK_IDX
    total = len(STEP_EXAMPLES)
    if total <= 1:
        _LAST_PICK_IDX = 0
        return 0
    candidates = [idx for idx in range(total) if idx != _LAST_PICK_IDX]
    chosen = random.choice(candidates)
    _LAST_PICK_IDX = chosen
    return chosen


def make_steps_picture(i: int) -> bytes:
    _, fn, _ = STEP_EXAMPLES[i % len(STEP_EXAMPLES)]
    S = 800 * K
    img = Image.new("RGB", (S, S), "#e2e8f0")
    d = ImageDraw.Draw(img)
    origins = [(10, 10), (410, 10), (10, 410), (410, 410)]
    for n, (ox, oy) in enumerate(origins, start=1):
        d.rounded_rectangle(
            (ox, oy, ox + 380, oy + 380),
            radius=26,
            fill="#ffffff",
            outline="#f59e0b" if n == 4 else "#94a3b8",
            width=5,
        )
        for k in range(n):
            d.ellipse((ox + 22 + k * 22, oy + 22, ox + 36 + k * 22, oy + 36), fill="#0f172a")
        fn(d, n, ox + 190, oy + 205)
    img = img.resize((800, 800), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()


async def send_example(message, idx=None):
    i = pick_random_example_index() if idx is None else (idx % len(STEP_EXAMPLES))
    title, _, steps = STEP_EXAMPLES[i]
    nums = ["1️⃣", "2️⃣", "3️⃣", "4️⃣"]
    caption = (
        f"🎲 Випадковий варіант: {title}\n\n"
        + "\n".join(f"{nums[k]} {t}" for k, t in enumerate(steps))
        + "\n\nТисни ще раз, щоб випав інший варіант!"
    )
    if PIL_OK:
        try:
            data = await asyncio.to_thread(make_steps_picture, i)
            await message.reply_photo(photo=data, caption=caption, reply_markup=main_keyboard())
            return
        except Exception:
            logger.exception("Не вдалося створити приклад")
    await message.reply_text(caption, reply_markup=main_keyboard())


# ====== Відеоуроки (рівень вище базового) ======
def video_keyboard() -> InlineKeyboardMarkup:
    topics = [
        ("📐 Перспектива і ракурси", "перспектива малювання урок ракурс"),
        ("🌗 Світлотінь і об'єм", "світлотінь і об'єм малювання урок"),
        ("🖼️ Композиція кадру", "композиція в малюванні урок"),
        ("⚡ Динаміка руху", "динаміка руху в малюванні урок"),
        ("🎨 Концепт-арт і стилізація", "концепт арт стилізація урок малювання"),
        ("🏙️ Сцени та оточення", "малювання оточення сцени урок"),
        ("✒️ Урбан-скетчинг", "урбан скетчинг архітектура урок"),
        ("✨ Цифровий рендер", "цифрове малювання шейдинг рендер урок"),
    ]
    btns = [InlineKeyboardButton(t, url=yt(q)) for t, q in topics]
    return InlineKeyboardMarkup([btns[i : i + 2] for i in range(0, len(btns), 2)])


async def send_videos(message):
    await message.reply_text(
        "🎬 Обери тему відеоуроку:",
        reply_markup=video_keyboard(),
    )


MENU[BTN_IDEA] = send_idea
MENU[BTN_LESSON] = send_lesson
MENU[BTN_EXAMPLE] = lambda msg: send_example(msg)
MENU[BTN_VIDEO] = send_videos


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привіт! Обирай дію в меню нижче:",
        reply_markup=main_keyboard(),
    )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = (update.message.text or "").strip()
    handler = MENU.get(txt)
    if handler:
        await handler(update.message)
        return
    await update.message.reply_text(
        "Скористайся кнопками меню нижче 👇",
        reply_markup=main_keyboard(),
    )


def main():
    if not TOKEN:
        raise RuntimeError("Не задано змінну середовища BOT_TOKEN")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    if WEBHOOK_URL:
        app.run_webhook(
            listen="0.0.0.0",
            port=PORT,
            url_path=TOKEN,
            webhook_url=f"{WEBHOOK_URL}/{TOKEN}",
        )
    else:
        app.run_polling()


if __name__ == "__main__":
    main()
