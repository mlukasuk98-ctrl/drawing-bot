
import os, re, json, hashlib, asyncio, logging
from datetime import datetime
from zoneinfo import ZoneInfo
import httpx
from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

TOKEN = "".join(os.environ.get("BOT_TOKEN", "ВСТАВТЕ_ТОКЕН_СЮДИ").split())
print("Довжина токена:", len(TOKEN))
CHECK_EVERY = 600          # перевірка графіків кожні 10 хвилин (секунди)
STORE_FILE = "users.json"  # тут зберігаються адреси користувачів
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("dtek")

# Регіони, де працює ДТЕК: бот сам читає графік і сповіщає про зміни
DTEK = {
    "Київ": ("https://www.dtek-kem.com.ua", ["Київ"]),
    "Київська область": ("https://www.dtek-krem.com.ua",
        ["Бровари", "Бориспіль", "Ірпінь", "Буча", "Вишневе", "Фастів", "Обухів", "Інше"]),
    "Дніпропетровська область": ("https://www.dtek-dnem.com.ua",
        ["Дніпро", "Кам'янське", "Кривий Ріг", "Нікополь", "Інше"]),
    "Одеська область": ("https://www.dtek-oem.com.ua", ["Одеса", "Чорноморськ", "Южне", "Інше"]),
    "Донецька область": ("https://www.dtek-dem.com.ua", ["Краматорськ", "Слов'янськ", "Покровськ", "Інше"]),
}
# Інші області: у кожної свій оператор (обленерго), бот дає офіційне посилання
OTHER = {
    "Вінницька область": ("https://voe.com.ua/disconnection/detailed", ""),
    "Волинська область": ("https://energy.volyn.ua/spozhyvacham/perervy-u-elektropostachanni/hrafik-vidkliuchen/", ""),
    "Житомирська область": ("https://www.ztoe.com.ua/unhooking-search.php", ""),
    "Закарпатська область": ("https://zakarpat.energy/customers/break-in-electricity-supply/schedule/", ""),
    "Запорізька область": ("https://www.zoe.com.ua/", ""),
    "Івано-Франківська область": ("https://www.oe.if.ua/uk/shutdowns_table", ""),
    "Кіровоградська область": ("https://kiroe.com.ua/electricity-blackout", ""),
    "Львівська область": ("https://info.loe.lviv.ua/", "Графік доступний лише в особистому кабінеті."),
    "Миколаївська область": ("https://www.energy.mk.ua/grafik-obmezhennya-spozhyvachiv", ""),
    "Полтавська область": ("https://www.poe.pl.ua/disconnection/power-outages/", ""),
    "Рівненська область": ("https://www.roe.vsei.ua/disconnections", "Там потрібно завантажити файли з графіками."),
    "Сумська область": ("https://www.soe.com.ua/spozhivacham/vidklyuchennya", "Пошук там за номером рахунку абонента."),
    "Тернопільська область": ("https://www.toe.com.ua/news/71", ""),
    "Харківська область": ("https://oblenergo.kharkov.ua/uk/gaoinfo", ""),
    "Херсонська область": ("https://ksoe.com.ua/cabinet/login/", "Графік доступний лише в особистому кабінеті."),
    "Хмельницька область": ("https://hoe.com.ua/shutdown/new", ""),
    "Черкаська область": ("https://cherkasyoblenergo.com/off", ""),
    "Чернівецька область": ("https://oblenergo.cv.ua/shutdowns/", ""),
    "Чернігівська область": ("https://chernihivoblenergo.com.ua/blackouts", ""),
}
REGIONS = list(DTEK) + sorted(OTHER)

B_CHECK, B_ADDR = "📍 Перевірити графік", "🏠 Моя адреса"
B_CHARGE, B_AFTER, B_HELP = "🔋 Що зарядити", "⚠️ Після ввімкнення", "ℹ️ Допомога"
B_NOTIFY, B_BACK = "🔔 Сповіщення", "⬅️ Назад"

def kb(rows): return ReplyKeyboardMarkup(rows, resize_keyboard=True)
MAIN = kb([[B_CHECK, B_ADDR], [B_CHARGE, B_AFTER], [B_NOTIFY, B_HELP]])
def pairs(items):
    return kb([items[i:i + 2] for i in range(0, len(items), 2)] + [[B_BACK]])

CHARGE = ("🔋 Зарядіть перед відключенням:\n\n📱 Телефони\n🔋 Повербанки\n💻 Ноутбуки і планшети\n"
          "🔦 Ліхтарики та лампи на акумуляторах\n🎧 Навушники та смарт-годинники\n"
          "📻 Радіо (щоб чути оповіщення)\n📶 Wi-Fi роутер / міні-ДБЖ\n🔌 Електростанція (якщо є)\n"
          "🪫 Запасні батарейки\n🚗 Автомобільний зарядний пристрій")
AFTER = ("⚠️ Після ввімкнення світла:\n\n• Зачекайте 20–30 хвилин, перш ніж вмикати потужні прилади.\n"
         "• Вмикайте їх по черзі, а не всі разом.\n"
         "• Якщо світла нема, а за вашою адресою відключення немає, повідомте оператора через форму на сайті ДТЕК.")
HELP = ("Є всі області. Київ, Київщина, Дніпропетровщина, Одещина та Донеччина — це ДТЕК: там бот сам "
        "перевіряє графік кожні 10 хвилин і надсилає повідомлення, коли він змінюється (кожного разу, "
        "навіть 3 рази поспіль).\n"
        "В інших областях світло розподіляє своє обленерго зі своїм сайтом, тому бот дає офіційне "
        "посилання, а автоматичних сповіщень там нема.\n"
        "Вулицю пишіть так, як на сайті ДТЕК, наприклад: вул. Шевченка.")

# ---------- збереження користувачів ----------
def load():
    try:
        with open(STORE_FILE, encoding="utf-8") as f: return json.load(f)
    except Exception: return {}
STORE = load()
def save():
    with open(STORE_FILE, "w", encoding="utf-8") as f: json.dump(STORE, f, ensure_ascii=False)
def complete(u): return all(k in u for k in ("region", "city", "street", "house"))

# ---------- запит до сайту ДТЕК ----------
def fetch(u):
    base = DTEK[u["region"]][0]
    city = u["city"] if u["city"].startswith(("м.", "с.", "смт")) else "м. " + u["city"]
    h = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)", "Accept-Language": "uk"}
    with httpx.Client(headers=h, timeout=25, follow_redirects=True) as c:
        page = c.get(base + "/ua/shutdowns")
        m = re.search(r'name="csrf-token"\s+content="([^"]+)"', page.text)
        r = c.post(base + "/ua/ajax",
            headers={"x-requested-with": "XMLHttpRequest", "x-csrf-token": m.group(1) if m else "",
                     "Referer": base + "/ua/shutdowns"},
            data={"method": "getHomeNum", "data[0][name]": "city", "data[0][value]": city,
                  "data[1][name]": "street", "data[1][value]": u["street"],
                  "data[2][name]": "updateFact", "data[2][value]": datetime.now().strftime("%d.%m.%Y %H:%M")})
        return r.json()

def fingerprint(resp, house):
    fact = resp.get("fact")
    if isinstance(fact, dict): fact = {k: v for k, v in fact.items() if k != "update"}
    raw = json.dumps({"fact": fact, "house": (resp.get("data") or {}).get(house)}, sort_keys=True, ensure_ascii=False)
    return hashlib.md5(raw.encode()).hexdigest()

def summarize(resp, house):
    """Спроба показати години без світла. Якщо формат інший — повертає None."""
    try:
        group = resp["data"][house]["sub_type_reason"][0]
        out = []
        for ts in sorted(resp["fact"]["data"], key=int):
            slots = resp["fact"]["data"][ts][group]
            off = [n for n in range(1, 25) if slots.get(str(n)) not in (None, "yes", "maybe")]
            ranges, start = [], None
            for n in off:
                if start is None: start = prev = n
                elif n == prev + 1: prev = n
                else: ranges.append((start, prev)); start = prev = n
            if start is not None: ranges.append((start, prev))
            day = datetime.fromtimestamp(int(ts), ZoneInfo("Europe/Kyiv")).strftime("%d.%m")
            txt = ", ".join(f"{a-1:02d}:00–{b:02d}:00" for a, b in ranges) or "відключень немає"
            out.append(f"📅 {day}: {txt}")
        return "\n".join(out) or None
    except Exception:
        return None

def addr_text(u): return f"{u['region']}\n{u['city']}, {u['street']}, {u['house']}"
def site_url(region): return DTEK[region][0] + "/ua/shutdowns" if region in DTEK else OTHER[region][0]
def link_markup(u): return InlineKeyboardMarkup([[InlineKeyboardButton("🌐 Відкрити офіційний сайт", url=site_url(u["region"]))]])

async def check_user(bot, uid, u, title, force=False):
    """Перевіряє графік і надсилає повідомлення, якщо він змінився (або force)."""
    resp = await asyncio.to_thread(fetch, u)
    if not isinstance(resp, dict) or not resp.get("result", True) and not resp.get("data"):
        raise RuntimeError("ДТЕК не повернув дані")
    fp = fingerprint(resp, u["house"])
    if force or fp != u.get("fp"):
        first = "fp" not in u
        u["fp"] = fp; save()
        body = summarize(resp, u["house"]) or "Відкрийте сайт ДТЕК, щоб побачити новий графік."
        head = title if (force or first) else "🔔 Графік відключень змінився!"
        await bot.send_message(uid, f"{head}\n📍 {addr_text(u)}\n\n{body}", reply_markup=link_markup(u))
        return True
    return False

async def poll(ctx: ContextTypes.DEFAULT_TYPE):
    for uid, u in list(STORE.items()):
        if complete(u) and u.get("notify", True):
            try: await check_user(ctx.bot, int(uid), u, "📍 Поточний графік")
            except Exception as e: log.warning("Не вдалося перевірити %s: %s", uid, e)
            await asyncio.sleep(2)

# ---------- діалог ----------
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data.pop("step", None)
    await update.message.reply_text("💡 Відключення світла (ДТЕК). Оберіть дію 👇", reply_markup=MAIN)

async def ask_region(update, ctx):
    ctx.user_data["step"] = "region"; ctx.user_data["tmp"] = {}
    await update.message.reply_text("Оберіть регіон 👇", reply_markup=pairs(REGIONS))

async def finish(update, ctx, u):
    STORE[str(update.effective_chat.id)] = u; save()
    await update.message.reply_text("✅ Адресу збережено. Перевіряю графік…", reply_markup=MAIN)
    await show_now(update, u)

async def show_now(update, u):
    try:
        await check_user(update.get_bot(), update.effective_chat.id, u, "📍 Поточний графік", force=True)
    except Exception as e:
        log.warning("manual check failed: %s", e)
        await update.message.reply_text("Не вдалося отримати графік автоматично. Подивіться на сайті ДТЕК 👇",
                                        reply_markup=link_markup(u))

async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    t = update.message.text.strip(); ud = ctx.user_data; step = ud.get("step")
    uid = str(update.effective_chat.id); me = STORE.get(uid, {})
    reply = update.message.reply_text

    if t == B_BACK:
        ud.pop("step", None); return await reply("Головне меню 👇", reply_markup=MAIN)
    if t == B_CHARGE: return await reply(CHARGE, reply_markup=MAIN)
    if t == B_AFTER: return await reply(AFTER, reply_markup=MAIN)
    if t == B_HELP: return await reply(HELP, reply_markup=MAIN)
    if t == B_ADDR: return await ask_region(update, ctx)
    if t == B_NOTIFY:
        if not complete(me): return await reply("Спочатку вкажіть адресу: 🏠 Моя адреса", reply_markup=MAIN)
        me["notify"] = not me.get("notify", True); save()
        return await reply("🔔 Сповіщення УВІМКНЕНО" if me["notify"] else "🔕 Сповіщення ВИМКНЕНО", reply_markup=MAIN)
    if t == B_CHECK:
        return await show_now(update, me) if complete(me) else await ask_region(update, ctx)

    tmp = ud.setdefault("tmp", {})
    if step == "region":
        if t not in REGIONS: return await reply("Оберіть регіон кнопкою 👇")
        if t in OTHER:
            ud.pop("step", None)
            note = OTHER[t][1]
            return await reply(f"📍 {t}\nГрафік дивіться на сайті місцевого обленерго 👇" + (f"\n{note}" if note else "")
                               + "\n\nАвтоматичні сповіщення працюють лише в регіонах ДТЕК.",
                               reply_markup=link_markup({"region": t}))
        tmp["region"] = t; ud["step"] = "city"
        return await reply("Оберіть населений пункт 👇", reply_markup=pairs(DTEK[t][1]))
    if step == "city":
        if t == "Інше":
            ud["step"] = "city_text"
            return await reply("Напишіть населений пункт як на сайті ДТЕК (наприклад: смт Гостомель):", reply_markup=kb([[B_BACK]]))
        if t not in DTEK[tmp["region"]][1]: return await reply("Оберіть населений пункт кнопкою 👇")
        tmp["city"] = t; ud["step"] = "street"
        return await reply("Напишіть вулицю як на сайті ДТЕК (наприклад: вул. Шевченка):", reply_markup=kb([[B_BACK]]))
    if step == "city_text":
        tmp["city"] = t; ud["step"] = "street"
        return await reply("Напишіть вулицю як на сайті ДТЕК (наприклад: вул. Шевченка):", reply_markup=kb([[B_BACK]]))
    if step == "street":
        tmp["street"] = t if "." in t.split()[0] else "вул. " + t
        ud["step"] = "house"
        return await reply("Напишіть номер будинку:", reply_markup=kb([[B_BACK]]))
    if step == "house":
        tmp["house"] = t; tmp["notify"] = True
        ud.pop("step"); return await finish(update, ctx, dict(tmp))
    await reply("Оберіть дію кнопкою 👇", reply_markup=MAIN)

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.job_queue.run_repeating(poll, interval=CHECK_EVERY, first=30)
    app.run_polling()

if __name__ == "__main__":
    main()
