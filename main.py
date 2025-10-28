import requests
import telebot
import time
import threading
from telebot import types

# ─────────────────────────────
BOT_TOKEN = "8383281125:AAH7MIOZkJ9whQnC5DJXTbRz3StPN0I6hec"
ADMIN_USERNAME = "Cybersec_dxx"
# ─────────────────────────────

bot = telebot.TeleBot(BOT_TOKEN)
URL = "https://raqamtanlash.uz/api/ucell"

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "*/*",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "Origin": "https://raqamtanlash.uz",
    "Referer": "https://raqamtanlash.uz/ucell/pick-number",
    "X-Requested-With": "XMLHttpRequest",
}

SEARCH_CACHE = {}
LOADING_FLAGS = {}

# ─────────────────────────────
@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(
        message,
        "👋 <b>Ucell raqam topuvchi botga xush kelibsiz!</b>\n\n"
        "🔢 Menga 4 xonali raqam yuboring (masalan: <code>2222</code>) — "
        "men sizga mos bo‘lgan raqamlarni topib beraman 📱",
        parse_mode="HTML"
    )

# ─────────────────────────────
@bot.message_handler(func=lambda m: True)
def search_number(message):
    number_9 = message.text.strip()

    if not number_9.isdigit() or len(number_9) != 4:
        bot.reply_to(
            message,
            "❌ Iltimos, faqat 4 xonali raqam yuboring. Masalan: <code>3344</code>",
            parse_mode="HTML"
        )
        return

    msg = bot.send_message(message.chat.id, f"🔍 Qidirmoqda . . .", parse_mode="HTML")

    LOADING_FLAGS[message.chat.id] = True
    threading.Thread(target=loading_animation, args=(msg, message.chat.id)).start()

    try:
        resp = requests.post(URL, headers=HEADERS, data={"number_9": number_9}, timeout=15)
        data = resp.json() if resp.status_code == 200 else {}
        numbers = data.get("numbers", [])

        LOADING_FLAGS[message.chat.id] = False
        bot.delete_message(message.chat.id, msg.message_id)

        if not numbers:
            bot.send_message(message.chat.id, "⚠️ Mos raqam topilmadi.")
            return

        SEARCH_CACHE[message.chat.id] = numbers
        send_number_page(message.chat.id, numbers, 0, number_9)

    except Exception as e:
        LOADING_FLAGS[message.chat.id] = False
        bot.edit_message_text(
            f"⚠️ Xatolik yuz berdi:\n<code>{e}</code>",
            message.chat.id, msg.message_id, parse_mode="HTML"
        )

# ─────────────────────────────
def loading_animation(msg, chat_id):
    dots = [".", "..", "...", "....", "....."]
    i = 0
    while LOADING_FLAGS.get(chat_id, False):
        bot.edit_message_text(
            f"🔍 Qidirmoqda{dots[i % len(dots)]}",
            msg.chat.id, msg.message_id, parse_mode="HTML"
        )
        i += 1
        time.sleep(0.4)

# ─────────────────────────────
def send_number_page(chat_id, numbers, page=0, searched=None):
    per_page = 5
    start = page * per_page
    end = start + per_page
    items = numbers[start:end]

    markup = types.InlineKeyboardMarkup()

    for n in items:
        number = n.get("number")
        price = n.get("price")
        btn_view = types.InlineKeyboardButton(f"📞 {number}", callback_data=f"copy_{number}")
        btn_buy = types.InlineKeyboardButton(f"🛒 {price} so‘m", callback_data=f"buy_{number}_{price}")

        markup.row(btn_view, btn_buy)

    if end < len(numbers):
        markup.add(types.InlineKeyboardButton("▶️ Keyingi sahifa", callback_data=f"next_{page + 1}"))

    text = (
        f"✅ <b>{len(numbers)}</b> ta raqam topildi!\n"
        f"🔎 Qidirilgan: <b>{searched}</b>\n"
        f"📄 Sahifa: <b>{page + 1}</b>"
    )

    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)

# ─────────────────────────────
@bot.callback_query_handler(func=lambda call: call.data.startswith("next_"))
def next_page(call):
    try:
        page = int(call.data.split("_")[1])
        numbers = SEARCH_CACHE.get(call.message.chat.id, [])
        if not numbers:
            bot.answer_callback_query(call.id, "⏳ Avval qidiruv qiling.")
            return

        bot.delete_message(call.message.chat.id, call.message.message_id)
        send_number_page(call.message.chat.id, numbers, page)
    except Exception as e:
        bot.answer_callback_query(call.id, f"Xatolik: {e}")

# ─────────────────────────────
@bot.callback_query_handler(func=lambda call: call.data.startswith("copy_"))
def copy_number(call):
    number = call.data.split("_", 1)[1]
    bot.answer_callback_query(call.id, "📋 Raqam yuborildi, copy qiling!", show_alert=True)
    bot.send_message(call.message.chat.id, f"📞 Raqam: `{number}`", parse_mode="Markdown")

# ─────────────────────────────
@bot.callback_query_handler(func=lambda call: call.data.startswith("buy_"))
def buy_number(call):
    try:
        _, number, price = call.data.split("_")
        message_text = (
            f"🛒 Siz <b>{number}</b> raqamini tanladingiz.\n"
            f"💰 Narxi: <b>{price} so‘m</b>\n\n"
            f"👇 Sotib olish uchun admin bilan bog‘laning."
        )

        buy_message = f"Salom! Men raqam {number} (narxi: {price} so‘m) ni sotib olmoqchiman!"
        tg_url = f"https://t.me/{ADMIN_USERNAME}?text={requests.utils.quote(buy_message)}"

        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("💬 Admin bilan bog‘lanish", url=tg_url))

        bot.send_message(call.message.chat.id, message_text, parse_mode="HTML", reply_markup=markup)
    except Exception as e:
        bot.answer_callback_query(call.id, f"Xatolik: {e}")

# ─────────────────────────────
print("Bot ishga tushdi...")
bot.infinity_polling()