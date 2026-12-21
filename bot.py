import telebot
from telebot import types
import json
import os
import re
import time
import random
from datetime import datetime

# আপনার API টোকেন ও যোগাযোগের তথ্য
API_TOKEN = '9211222187:AAF-Uj2Gkf3hE8lzmw9mpOmO_MopZuQv9tE'
ADMIN_IDS = [9225920125, 8441979538]  # ২ জন অ্যাডমিনের আইডি
BKASH_NAGAD_NUMBER = "01754690808"
ROCKET_NUMBER = "01754690808"
ADMIN_TELEGRAM = "https://t.me/Riyad34ff"
DOWNLOAD_LINK = "https://t.me/+rFtxvlBwrsE3ODU1"
BDT_RATE = 120.0  # ১ ডলার = ১২০ টাকা

bot = telebot.TeleBot(API_TOKEN)

def is_admin(user_id):
    return user_id in ADMIN_IDS

def safe_md(text):
    """ইউজারনেমে স্পেশাল ক্যারেক্টার থাকলে যেন মেসেজ ব্লক না হয়"""
    return str(text).replace("_", "\\_").replace("*", "\\*").replace("`", "\\`").replace("[", "\\[")

def notify_all_admins(text, reply_markup=None):
    for aid in ADMIN_IDS:
        try:
            bot.send_message(aid, text, parse_mode="Markdown", reply_markup=reply_markup)
        except Exception as e:
            # যদি কোনো কারণে Markdown ফেল করে, তবে প্লেইন টেক্সট হিসেবে অবশ্যই পাঠাবে
            try:
                clean_text = text.replace("*", "").replace("`", "")
                bot.send_message(aid, clean_text, reply_markup=reply_markup)
            except Exception as err:
                print(f"Admin ({aid}) কে মেসেজ পাঠানো যায়নি: {err}")

# মেসেজ বক্সের পাশে Menu বাটনে /start এবং /help সেট করা
try:
    bot.set_my_commands([
        types.BotCommand("start", "🏠 Start Bot & Open Main Menu"),
        types.BotCommand("help", "📖 Help & Purchase Guide")
    ])
    for aid in ADMIN_IDS:
        bot.set_my_commands([
            types.BotCommand("start", "🏠 Start Bot & Open Main Menu"),
            types.BotCommand("help", "📖 Help & Purchase Guide"),
            types.BotCommand("admin", "⚙️ Admin Control Panel")
        ], scope=types.BotCommandScopeChat(aid))
except Exception:
    pass

# ডাটা সেভ রাখার ফাইলসমূহ
BALANCE_FILE = "balances.json"
KEYS_FILE = "keys_stock.json"
ORDERS_FILE = "orders.json"
TRX_FILE = "transactions.json"
USERS_FILE = "users.json"
SPINS_FILE = "spins.json"

user_states = {}

def load_json(filename):
    if os.path.exists(filename):
        try:
            with open(filename, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_json(filename, data):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# ইউজার সেভ রাখা
def register_user(user):
    users = load_json(USERS_FILE)
    uid = str(user.id)
    if uid not in users:
        users[uid] = {
            "name": user.first_name or "User",
            "username": user.username or "",
            "joined": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        save_json(USERS_FILE, users)

# ট্রানজেকশন ডাটাবেস
def get_trx_db():
    db = load_json(TRX_FILE)
    if "verified_sms" not in db:
        db["verified_sms"] = {}
    if "used_trx" not in db:
        db["used_trx"] = []
    if "pending" not in db:
        db["pending"] = {}
    return db

# ব্যালেন্স ফাংশন
def get_user_balance(user_id):
    balances = load_json(BALANCE_FILE)
    return float(balances.get(str(user_id), 0.0))

def update_user_balance(user_id, amount):
    balances = load_json(BALANCE_FILE)
    uid = str(user_id)
    new_val = round(float(balances.get(uid, 0.0)) + float(amount), 2)
    if new_val < 0:
        new_val = 0.0
    balances[uid] = new_val
    save_json(BALANCE_FILE, balances)
    return balances[uid]

# স্টক (Key/Password) ফাংশন
def get_stock_count(prod_key, plan_name):
    keys_data = load_json(KEYS_FILE)
    item_id = f"{prod_key}|{plan_name}"
    return len(keys_data.get(item_id, []))

def add_key_to_stock(prod_key, plan_name, key_text):
    keys_data = load_json(KEYS_FILE)
    item_id = f"{prod_key}|{plan_name}"
    if item_id not in keys_data:
        keys_data[item_id] = []
    keys_data[item_id].append(key_text)
    save_json(KEYS_FILE, keys_data)
    return len(keys_data[item_id])

def pop_key_from_stock(prod_key, plan_name):
    keys_data = load_json(KEYS_FILE)
    item_id = f"{prod_key}|{plan_name}"
    if item_id in keys_data and len(keys_data[item_id]) > 0:
        delivered_key = keys_data[item_id].pop(0)
        save_json(KEYS_FILE, keys_data)
        return delivered_key
    return None

# অর্ডার হিস্ট্রি ফাংশন
def save_user_order(user_id, prod_name, plan_name, price, key_code):
    orders = load_json(ORDERS_FILE)
    uid = str(user_id)
    if uid not in orders:
        orders[uid] = []
    orders[uid].append({
        "product": prod_name,
        "plan": plan_name,
        "price": price,
        "key": key_code,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M")
    })
    save_json(ORDERS_FILE, orders)

def get_user_orders(user_id):
    orders = load_json(ORDERS_FILE)
    return orders.get(str(user_id), [])

# ১. ক্যাটাগরি ও প্রোডাক্টের সম্পূর্ণ ডাটা
CATALOG = {
    "cat_android_nonroot": {
        "title": "🤖 ANDROID NON-ROOT",
        "products": {
            "br_android": {"name": "Br Android ApkMod", "plans": [("1 Day", "$0.40"), ("10 Days", "$2.00"), ("30 Days", "$4.00")]},
            "drip_apk": {"name": "DRIP APKMOD", "plans": [("1 Day", "$0.40"), ("10 Days", "$2.00"), ("30 Days", "$4.00")]},
            "drip_root_nr": {"name": "DRIP ROOT APK", "plans": [("1 Day", "$0.30"), ("7 Days", "$2.80"), ("30 Days", "$4.50")]},
            "jaat_mods": {"name": "JAAT MODS Non Root", "plans": [("3 Days", "$1.00"), ("7 Days", "$2.10")]},
            "pato_blue": {"name": "PATO BLUE APKMOD", "plans": [("3 Hours", "$0.30"), ("6 Hours", "$0.44"), ("1 Day", "$0.30"), ("3 Days", "$1.30"), ("7 Days", "$2.50"), ("15 Days", "$4.00"), ("30 Days", "$5.00")]},
            "pato_orange": {"name": "PATO ORANGE APKMOD", "plans": [("3 Days", "$3.00"), ("7 Days", "$4.00"), ("15 Days", "$5.00"), ("30 Days", "$7.00")]},
            "prime_apk": {"name": "PRIME APKMOD", "plans": [("1 Day", "$0.50"), ("3 Days", "$1.60"), ("7 Days", "$3.40")]},
            "silent_mod": {"name": "Silent Cheats ModApk", "plans": [("1 Day", "$0.50"), ("7 Days", "$3.00"), ("30 Days", "$6.00")]},
            "xone_mods": {"name": "X ONE MODS NON ROOT", "plans": [("1 Day", "$0.67"), ("3 Days", "$0.87"), ("7 Days", "$1.63"), ("30 Days", "$3.33")]},
            "zrax_nr": {"name": "ZRAX PANEL NONROOT", "plans": [("1 Day", "$0.20"), ("3 Days", "$0.70"), ("7 Days", "$1.40")]}
        }
    },
    "cat_android_root": {
        "title": "🤖 ANDROID ROOT",
        "products": {
            "r_br": {"name": "Br Android ApkMod", "plans": [("1 Day", "$0.40"), ("10 Days", "$2.00"), ("30 Days", "$4.00")]},
            "r_delta": {"name": "DELTA MOD ROOT", "plans": [("1 Day", "$0.50"), ("7 Days", "$3.00"), ("30 Days", "$6.00")]},
            "r_dolphin": {"name": "DOLPHIN ROOT", "plans": [("1 Day", "$0.50"), ("7 Days", "$3.00"), ("30 Days", "$6.00")]},
            "r_drip": {"name": "DRIP ROOT APK", "plans": [("1 Day", "$0.30"), ("7 Days", "$2.80"), ("30 Days", "$4.50")]},
            "r_elite": {"name": "Elite HaxX Root", "plans": [("1 Day", "$0.60"), ("7 Days", "$3.50"), ("30 Days", "$7.00")]},
            "r_gpt": {"name": "GPT STREAMING PANEL", "plans": [("1 Day", "$0.80"), ("7 Days", "$4.00"), ("30 Days", "$8.00")]},
            "r_haxxcker": {"name": "Haxxcker Pro Root", "plans": [("1 Day", "$0.50"), ("7 Days", "$3.00"), ("30 Days", "$6.00")]},
            "r_hex": {"name": "HEX BLADES ROOT", "plans": [("1 Day", "$0.50"), ("7 Days", "$3.00"), ("30 Days", "$6.00")]},
            "r_rox": {"name": "ROX MODS all ROOT", "plans": [("1 Day", "$0.60"), ("7 Days", "$3.20"), ("30 Days", "$6.50")]},
            "r_scorpion": {"name": "Scorpion Mods Lite Root", "plans": [("1 Day", "$0.40"), ("7 Days", "$2.50"), ("30 Days", "$5.00")]},
            "r_titan": {"name": "TITAN MOD ROOT", "plans": [("1 Day", "$0.50"), ("7 Days", "$3.00"), ("30 Days", "$6.00")]},
            "r_volume": {"name": "VOLUME STEAMER PRO", "plans": [("1 Day", "$0.70"), ("7 Days", "$3.50"), ("30 Days", "$7.00")]},
            "r_zytron": {"name": "ZYTRON PRO", "plans": [("1 Day", "$0.60"), ("7 Days", "$3.20"), ("30 Days", "$6.50")]}
        }
    },
    "cat_pc": {
        "title": "🖥️ PC DESKTOP",
        "products": {
            "pc_br": {"name": "Brmod SilentAim PC", "plans": [("1 Day", "$1.00"), ("7 Days", "$5.00"), ("30 Days", "$10.00")]},
            "pc_falcon": {"name": "Falcon Extreme PC", "plans": [("1 Day", "$1.20"), ("7 Days", "$6.00"), ("30 Days", "$12.00")]},
            "pc_lunox": {"name": "LUNOX AIMKILL PC", "plans": [("1 Day", "$1.00"), ("7 Days", "$5.00"), ("30 Days", "$10.00")]}
        }
    },
    "cat_other": {
        "title": "👾 OTHER PRODUCTS",
        "products": {
            "o_aimhack": {"name": "AIMHACK ANDROID+IOS", "plans": [("1 Day", "$0.80"), ("7 Days", "$4.00"), ("30 Days", "$8.00")]},
            "o_cloud": {"name": "Cloud CODM IOS", "plans": [("1 Day", "$1.00"), ("7 Days", "$5.00"), ("30 Days", "$10.00")]},
            "o_delta": {"name": "DELTA PROXY IOS", "plans": [("1 Day", "$1.00"), ("7 Days", "$5.00"), ("30 Days", "$10.00")]},
            "o_drip8bp": {"name": "DRIP 8BP EZTEAM", "plans": [("1 Day", "$0.70"), ("7 Days", "$3.50"), ("30 Days", "$7.00")]},
            "o_easy8bp": {"name": "Easy Victory 8BP", "plans": [("1 Day", "$0.80"), ("7 Days", "$4.00"), ("30 Days", "$8.00")]},
            "o_fluorite8bp": {"name": "Fluorite 8BP IOS", "plans": [("1 Day", "$1.00"), ("7 Days", "$5.00"), ("30 Days", "$10.00")]},
            "o_hg": {"name": "HG CHEATS Apk Mod", "plans": [("1 Day", "$0.50"), ("7 Days", "$3.00"), ("30 Days", "$6.00")]},
            "o_hiji": {"name": "HIJI DIDI ROOT APK", "plans": [("1 Day", "$0.50"), ("7 Days", "$3.00"), ("30 Days", "$6.00")]},
            "o_immo": {"name": "IMMO BLOODY PRO", "plans": [("1 Day", "$0.60"), ("7 Days", "$3.20"), ("30 Days", "$6.50")]},
            "o_lunox": {"name": "LUNOX AIMKILL PC", "plans": [("1 Day", "$1.00"), ("7 Days", "$5.00"), ("30 Days", "$10.00")]},
            "o_sheru": {"name": "SHERU COME BACK", "plans": [("1 Day", "$0.50"), ("7 Days", "$3.00"), ("30 Days", "$6.00")]},
            "o_silent_b": {"name": "Silent Cheats Rooted Brutal", "plans": [("1 Day", "$0.60"), ("7 Days", "$3.20"), ("30 Days", "$6.50")]},
            "o_silent_s": {"name": "Silent Cheats Rooted Safe", "plans": [("1 Day", "$0.60"), ("7 Days", "$3.20"), ("30 Days", "$6.50")]},
            "o_spider": {"name": "Spider root", "plans": [("1 Day", "$0.50"), ("7 Days", "$3.00"), ("30 Days", "$6.00")]},
            "o_xcheats": {"name": "X Cheats non root", "plans": [("1 Day", "$0.50"), ("7 Days", "$3.00"), ("30 Days", "$6.00")]}
        }
    },
    "cat_proxy": {
        "title": "🏮 ANDROID PROXY + IOS PROXY IPHONE (NON ROOT)",
        "products": {
            "p_dripwire": {"name": "DRIP WIRE ANDROID + IOS", "plans": [("1 Day", "$1.00"), ("7 Days", "$5.00"), ("30 Days", "$10.00")]},
            "p_myth": {"name": "Myth Android + IOS", "plans": [("1 Day", "$1.00"), ("7 Days", "$5.00"), ("30 Days", "$10.00")]},
            "p_rezzx": {"name": "REZZX MOD ANDROID + IOS", "plans": [("1 Day", "$1.00"), ("7 Days", "$5.00"), ("30 Days", "$10.00")]},
            "p_xreg": {"name": "Xreg Android + IOS", "plans": [("1 Day", "$1.00"), ("7 Days", "$5.00"), ("30 Days", "$10.00")]},
            "p_zenreg": {"name": "ZenReg External IOS", "plans": [("1 Day", "$1.20"), ("7 Days", "$6.00"), ("30 Days", "$12.00")]},
            "p_zrax": {"name": "ZRAX PANEL NONROOT", "plans": [("1 Day", "$0.20"), ("3 Days", "$0.70"), ("7 Days", "$1.40")]},
            "p_zyro": {"name": "ZYRO PANEL", "plans": [("1 Day", "$0.80"), ("7 Days", "$4.00"), ("30 Days", "$8.00")]}
        }
    },
    "cat_iphone": {
        "title": "🍏 IPHONE PANEL",
        "products": {
            "i_alpha": {"name": "AlphaRegedit IOS", "plans": [("1 Day", "$1.50"), ("7 Days", "$7.00"), ("30 Days", "$15.00")]},
            "i_fl_new": {"name": "Fluorite ipa new iPhone", "plans": [("1 Day", "$1.50"), ("7 Days", "$7.00"), ("30 Days", "$15.00")]},
            "i_fl_magic": {"name": "Fluorite Magic One", "plans": [("1 Day", "$1.50"), ("7 Days", "$7.00"), ("30 Days", "$15.00")]},
            "i_onfire": {"name": "On fire ios", "plans": [("1 Day", "$1.20"), ("7 Days", "$6.00"), ("30 Days", "$12.00")]},
            "i_royal": {"name": "Royal x external ios", "plans": [("1 Day", "$1.50"), ("7 Days", "$7.00"), ("30 Days", "$15.00")]},
            "i_vintage": {"name": "VINTAGE IOS", "plans": [("1 Day", "$1.20"), ("7 Days", "$6.00"), ("30 Days", "$12.00")]},
            "i_xteam": {"name": "X TEAM IOS Ipa", "plans": [("1 Day", "$1.50"), ("7 Days", "$7.00"), ("30 Days", "$15.00")]}
        }
    },
    "cat_gbox": {
        "title": "🍎 GBOX + ESING CERTIFICATE",
        "products": {
            "g_gbox": {"name": "Gbox Esign Cert", "plans": [("1 Year Certificate", "$8.00")]}
        }
    },
    "cat_guild": {
        "title": "⚔️ GUILD BOT ALL SERVER",
        "products": {
            "gu_bot": {"name": "Guild Bot All Server", "plans": [("1 Day", "$1.45")]}
        }
    }
}

# লাকি স্পিন পুরস্কার তালিকা (প্রতি ২৪ ঘণ্টায় ১ বার)
SPIN_REWARDS = [
    {"label": "😔 Better Luck Next Time! ($0.00)", "usd": 0.00, "weight": 35},
    {"label": "🎉 অভিনন্দন! আপনি জিতেছেন **$0.02** বোনাস!", "usd": 0.02, "weight": 30},
    {"label": "🎉 দারুণ! আপনি জিতেছেন **$0.05** বোনাস!", "usd": 0.05, "weight": 20},
    {"label": "🔥 বাম্পার! আপনি জিতেছেন **$0.10** বোনাস!", "usd": 0.10, "weight": 10},
    {"label": "💎 মেগা উইন! আপনি জিতেছেন **$0.25** বোনাস!", "usd": 0.25, "weight": 4},
    {"label": "👑 জ্যাকপট! আপনি জিতেছেন **$0.50** বোনাস!", "usd": 0.50, "weight": 1}
]

def find_product(prod_key):
    for cat_key, cat_val in CATALOG.items():
        if prod_key in cat_val["products"]:
            return cat_key, cat_val["products"][prod_key]
    return None, None

# কাস্টমারকে প্যানেল ডেলিভারি দেওয়ার কমন ফাংশন
def complete_order_delivery(chat_id, user_id, user_name, prod_key, idx_str, message_id=None):
    cat_key, prod = find_product(prod_key)
    plan_name, price_str = prod["plans"][int(idx_str)]
    price_val = float(price_str.replace("$", ""))
    bal = get_user_balance(user_id)

    if bal < price_val:
        return False

    delivered_key = pop_key_from_stock(prod_key, plan_name)
    if not delivered_key:
        bot.send_message(
            chat_id,
            f"⚠️ আপনার ব্যালেন্সে **${bal:.2f}** যোগ হয়েছে, তবে **{prod['name']} ({plan_name})**-এর অটো-স্টক এই মুহূর্তে শেষ! অ্যাডমিন (@Riyad34ff)-কে মেসেজ দিন, ব্যালেন্স কাটা হয়নি।",
            parse_mode="Markdown"
        )
        notify_all_admins(
            f"⚠️ **স্টক শেষ হওয়ায় অর্ডার আটকে আছে!**\n👤 User: {safe_md(user_name)} (`{user_id}`)\n📦 Product: {prod['name']} ({plan_name})\n💰 ব্যালেন্স জমা আছে: ${bal:.2f}"
        )
        return False

    new_bal = update_user_balance(user_id, -price_val)
    save_user_order(user_id, prod["name"], plan_name, price_str, delivered_key)

    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton("📥 Download Panel & Files", url=DOWNLOAD_LINK))
    markup.add(types.InlineKeyboardButton("📋 View My Orders", callback_data="my_orders"))
    markup.add(types.InlineKeyboardButton("🔙 Back to Menu", callback_data="back_menu"))

    text = (
        f"🎉 **PURCHASE SUCCESSFUL!** 🎉\n\n"
        f"📦 Product: **{prod['name']}**\n"
        f"⏳ Plan: **{plan_name}**\n"
        f"💸 Paid: **{price_str}**\n"
        f"💰 Remaining Balance: **${new_bal:.2f}**\n\n"
        f"🔑 **Your Key / Panel Login:**\n`{delivered_key}`\n\n"
        f"📥 প্যানেল ডাউনলোড করতে নিচের **Download Panel & Files** বাটনে ক্লিক করুন।"
    )
    if message_id:
        bot.edit_message_text(text, chat_id=chat_id, message_id=message_id, parse_mode="Markdown", reply_markup=markup)
    else:
        bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=markup)

    notify_all_admins(
        f"🔔 **নতুন অটো সেল হয়েছে!**\n👤 User: {safe_md(user_name)} (`{user_id}`)\n📦 Product: {prod['name']} ({plan_name})\n💰 Price: {price_str}\n🔑 Key: `{delivered_key}`"
    )
    return True

# ২. মেইন মেনু বাটন ও ওয়েলকাম মেসেজ
def get_main_menu(user_id=None):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("💎 Shop Now", callback_data="shop_now"))
    markup.add(
        types.InlineKeyboardButton("📋 My Orders", callback_data="my_orders"),
        types.InlineKeyboardButton("👤 Profile", callback_data="profile")
    )
    markup.add(
        types.InlineKeyboardButton("💳 Add Balance", callback_data="add_balance"),
        types.InlineKeyboardButton("🤝 Referral", callback_data="referral")
    )
    markup.add(
        types.InlineKeyboardButton("🎰 Lucky Spin (Free)", callback_data="lucky_spin"),
        types.InlineKeyboardButton("📖 How to Use", callback_data="how_to_use")
    )
    markup.add(
        types.InlineKeyboardButton("🔑 Reset Key", callback_data="reset_key"),
        types.InlineKeyboardButton("💬 Support", callback_data="support")
    )
    markup.add(types.InlineKeyboardButton("💎 Become Premium Reseller", callback_data="vip_reseller"))
    markup.add(types.InlineKeyboardButton("📥 Download Panel & Files", url=DOWNLOAD_LINK))
    if is_admin(user_id):
        markup.add(types.InlineKeyboardButton("⚙️ ADMIN CONTROL PANEL", callback_data="admin_panel"))
    return markup

def get_welcome_text(user_name):
    return (
        f"🏪 — **MD RIYAD VAI** — 🏪\n\n"
        f"👋 Welcome, **{safe_md(user_name)}** !\n\n"
        f"╭─── **STORE HIGHLIGHTS** ───╮\n"
        f"🔑 Premium Game Keys\n"
        f"⚡ Instant Delivery 24/7\n"
        f"🛡️ 100% Secure Payment\n"
        f"💰 Best Prices Guaranteed\n"
        f"🎁 Daily Free Lucky Spin\n"
        f"📞 Professional Support (@Riyad34ff)\n"
        f"╰────────────────────────╯\n\n"
        f"🚀 **Tap Shop Now to Start!**"
    )

# অ্যাডমিন কন্ট্রোল প্যানেল মেনু
def get_admin_panel_markup():
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton("➕ Add Key / Password (টিপ দিয়ে যোগ করুন)", callback_data="adm_add_cat"))
    markup.add(types.InlineKeyboardButton("🗑️ Clear / Delete Stock (টিপ দিয়ে স্টক মুছুন)", callback_data="adm_del_cat"))
    markup.add(
        types.InlineKeyboardButton("📊 Shop Statistics", callback_data="adm_stats"),
        types.InlineKeyboardButton("📦 View All Stocks", callback_data="adm_stocks")
    )
    markup.add(
        types.InlineKeyboardButton("💰 Balance Commands", callback_data="adm_help_bal"),
        types.InlineKeyboardButton("📢 Broadcast Guide", callback_data="adm_help_bc")
    )
    markup.add(types.InlineKeyboardButton("🔙 Back to Main Menu", callback_data="back_menu"))
    return markup

# /start কমান্ড
@bot.message_handler(commands=['start'])
def send_start(message):
    register_user(message.from_user)
    user_states.pop(message.from_user.id, None)
    user_name = message.from_user.first_name or "User"
    bot.send_message(
        message.chat.id,
        get_welcome_text(user_name),
        parse_mode="Markdown",
        reply_markup=get_main_menu(message.from_user.id)
    )

# /help কমান্ড
@bot.message_handler(commands=['help'])
def send_help(message):
    register_user(message.from_user)
    user_states.pop(message.from_user.id, None)
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton("💎 Shop Now", callback_data="shop_now"))
    markup.add(types.InlineKeyboardButton("💳 Add Balance", callback_data="add_balance"))
    markup.add(types.InlineKeyboardButton("📥 Download Panel & Files", url=DOWNLOAD_LINK))
    markup.add(types.InlineKeyboardButton("💬 Contact Admin (@Riyad34ff)", url=ADMIN_TELEGRAM))
    markup.add(types.InlineKeyboardButton("🔙 Back to Main Menu", callback_data="back_menu"))

    help_text = (
        f"📖 — **HELP & HOW TO BUY** — 📖\n\n"
        f"১. **💎 Shop Now** থেকে সরাসরি আপনার পছন্দের প্যানেল সিলেক্ট করে ওই প্যানেলের টাকা পাঠিয়েই কিনতে পারবেন!\n"
        f"২. অথবা **💳 Add Balance** বাটনে ক্লিক করে বিকাশ/নগদ/রকেটে যেকোনো পরিমাণ টাকা পাঠিয়ে `TrxID` দিন।\n"
        f"৩. পেমেন্ট ভেরিফাই হলেই সাথে সাথে আপনার Key/পাসওয়ার্ড পেয়ে যাবেন!\n"
        f"৪. যেকোনো সময় আপনার কেনা Key দেখতে **📋 My Orders** চেক করুন।\n\n"
        f"📞 **Help & Support:**\n"
        f"• bKash/Nagad: `{BKASH_NAGAD_NUMBER}`\n"
        f"• Rocket: `{ROCKET_NUMBER}`\n"
        f"• Telegram: @Riyad34ff"
    )
    bot.send_message(message.chat.id, help_text, parse_mode="Markdown", reply_markup=markup)

# /admin কমান্ড (সুপার অ্যাডমিন প্যানেল)
@bot.message_handler(commands=['admin'])
def open_admin_panel(message):
    if not is_admin(message.from_user.id):
        bot.reply_to(message, "❌ এই প্যানেলটি শুধুমাত্র অ্যাডমিনের জন্য!")
        return
    user_states.pop(message.from_user.id, None)
    bot.send_message(
        message.chat.id,
        "⚙️ — **ADMIN CONTROL PANEL** — ⚙️\n\nস্বাগতম **ADMIN**! নিচের বাটনগুলোতে টিপ দিয়ে সরাসরি পাসওয়ার্ড/Key যোগ বা কন্ট্রোল করুন:",
        parse_mode="Markdown",
        reply_markup=get_admin_panel_markup()
    )

# অ্যাডমিন কমান্ড ১: ব্যালেন্স যোগ (/addbalance user_id amount)
@bot.message_handler(commands=['addbalance'])
def admin_add_balance(message):
    if not is_admin(message.from_user.id):
        return
    try:
        parts = message.text.split()
        target_id = parts[1]
        amount = float(parts[2])
        new_bal = update_user_balance(target_id, amount)
        bot.reply_to(message, f"✅ সফলভাবে `{target_id}` আইডিতে **${amount:.2f}** যোগ করা হয়েছে!\n💰 বর্তমান ব্যালেন্স: **${new_bal:.2f}**", parse_mode="Markdown")
        try:
            bot.send_message(int(target_id), f"🎉 আপনার অ্যাকাউন্টে **${amount:.2f}** ব্যালেন্স যোগ করা হয়েছে!\n💰 বর্তমান ব্যালেন্স: **${new_bal:.2f}**", parse_mode="Markdown")
        except Exception:
            pass
    except Exception:
        bot.reply_to(message, "⚠️ সঠিক নিয়ম:\n`/addbalance User_ID Amount`\n\nউদাহরণ: `/addbalance 9225920125 5`", parse_mode="Markdown")

# অ্যাডমিন কমান্ড ২: ব্যালেন্স কাটা (/cutbalance user_id amount)
@bot.message_handler(commands=['cutbalance'])
def admin_cut_balance(message):
    if not is_admin(message.from_user.id):
        return
    try:
        parts = message.text.split()
        target_id = parts[1]
        amount = float(parts[2])
        new_bal = update_user_balance(target_id, -amount)
        bot.reply_to(message, f"✅ `{target_id}` আইডি থেকে **${amount:.2f}** কেটে নেওয়া হয়েছে!\n💰 বর্তমান ব্যালেন্স: **${new_bal:.2f}**", parse_mode="Markdown")
    except Exception:
        bot.reply_to(message, "⚠️ সঠিক নিয়ম:\n`/cutbalance User_ID Amount`\n\nউদাহরণ: `/cutbalance 9225920125 2`", parse_mode="Markdown")

# অ্যাডমিন কমান্ড ৩: সব কাস্টমারকে একসাথে মেসেজ পাঠানো (/broadcast মেসেজ)
@bot.message_handler(commands=['broadcast'])
def admin_broadcast(message):
    if not is_admin(message.from_user.id):
        return
    try:
        msg_text = message.text.split(" ", 1)[1]
        users = load_json(USERS_FILE)
        sent = 0
        for uid in users.keys():
            try:
                bot.send_message(int(uid), f"📢 **ANNOUNCEMENT — MD RIYAD VAI**\n\n{msg_text}", parse_mode="Markdown")
                sent += 1
            except Exception:
                pass
        bot.reply_to(message, f"✅ সফলভাবে **{sent} জন** কাস্টমারকে মেসেজ পাঠানো হয়েছে!", parse_mode="Markdown")
    except Exception:
        bot.reply_to(message, "⚠️ নিয়ম: `/broadcast আপনার_মেসেজ`", parse_mode="Markdown")

# অ্যাডমিন যখন বাটনে টিপ দিয়ে পাসওয়ার্ড/Key পাঠাবেন অথবা bKash/Nagad/Rocket SMS ফরওয়ার্ড করবেন
@bot.message_handler(func=lambda m: is_admin(m.from_user.id) and m.text and not m.text.startswith('/'))
def admin_text_handler(message):
    aid = message.from_user.id
    state = user_states.get(aid)

    # ১. যদি অ্যাডমিন বাটন টিপে পাসওয়ার্ড যোগ করার মোডে থাকেন
    if state and state.get("step") == "admin_awaiting_key":
        prod_key = state["prod_key"]
        plan_name = state["plan_name"]
        _, prod = find_product(prod_key)
        lines = [line.strip() for line in message.text.splitlines() if line.strip()]
        total_stock = 0
        for k in lines:
            total_stock = add_key_to_stock(prod_key, plan_name, k)

        user_states.pop(aid, None)
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(types.InlineKeyboardButton("➕ আরও পাসওয়ার্ড/Key যোগ করুন", callback_data="adm_add_cat"))
        markup.add(types.InlineKeyboardButton("⚙️ Back to Admin Panel", callback_data="admin_panel"))

        bot.reply_to(
            message,
            f"✅ **সফলভাবে {len(lines)} টি পাসওয়ার্ড/Key যোগ হয়েছে!**\n\n"
            f"📦 প্যানেল: **{prod['name']}**\n"
            f"⏳ প্ল্যান: **{plan_name}**\n"
            f"📊 বর্তমানে মোট স্টক: **{total_stock} টি**",
            parse_mode="Markdown",
            reply_markup=markup
        )
        return

    # ২. যদি অ্যাডমিন কাস্টমার হিসেবে TrxID টেস্ট করতে চান
    if state and state.get("step") == "awaiting_trx":
        verify_user_trx(message)
        return

    # ৩. যদি অ্যাডমিন bKash/Nagad/Rocket-এর SMS ফরওয়ার্ড করেন
    txt = message.text
    trx_match = re.search(r'(?:TrxID|TxnID|TxnId)[:\s]+([A-Za-z0-9]{8,12})', txt, re.IGNORECASE)
    amt_match = re.search(r'(?:Tk|BDT|received\s+Tk)\s*([0-9,]+(?:\.[0-9]+)?)', txt, re.IGNORECASE)
    if trx_match and amt_match:
        trx_id = trx_match.group(1).upper()
        bdt_amt = float(amt_match.group(1).replace(",", ""))
        usd_amt = round(bdt_amt / BDT_RATE, 2)
        db = get_trx_db()
        db["verified_sms"][trx_id] = {"bdt": bdt_amt, "usd": usd_amt, "used": False}
        save_json(TRX_FILE, db)
        bot.reply_to(
            message,
            f"✅ **পেমেন্ট SMS ডাটাবেসে সেভ হয়েছে!**\n"
            f"🧾 TrxID: `{trx_id}`\n"
            f"💵 পরিমাণ: **{bdt_amt} Tk (${usd_amt})**\n\n"
            f"এখন কাস্টমার এই TrxID দিলেই অটো ব্যালেন্স যোগ হয়ে যাবে!",
            parse_mode="Markdown"
        )

# ৩. সব বাটন ক্লিকের রেসপন্স
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    register_user(call.from_user)
    user_name = call.from_user.first_name or "User"
    user_id = call.from_user.id
    data = call.data

    if data == "back_menu":
        user_states.pop(user_id, None)
        bot.edit_message_text(
            get_welcome_text(user_name),
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=get_main_menu(user_id)
        )

    # অ্যাডমিন কন্ট্রোল প্যানেল মূল পেজ
    elif data == "admin_panel" and is_admin(user_id):
        user_states.pop(user_id, None)
        bot.edit_message_text(
            "⚙️ — **ADMIN CONTROL PANEL** — ⚙️\n\nনিচের বাটনগুলোতে টিপ দিয়ে সরাসরি পাসওয়ার্ড/Key যোগ বা কন্ট্রোল করুন:",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=get_admin_panel_markup()
        )

    # ধাপ ১: অ্যাডমিন Key যোগ করার জন্য ক্যাটাগরি বাটন দেখানো
    elif data == "adm_add_cat" and is_admin(user_id):
        user_states.pop(user_id, None)
        markup = types.InlineKeyboardMarkup(row_width=1)
        for cat_key, cat_val in CATALOG.items():
            markup.add(types.InlineKeyboardButton(f"{cat_val['title']}", callback_data=f"adm_acat|{cat_key}"))
        markup.add(types.InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_panel"))
        bot.edit_message_text(
            "➕ **ADD PASSWORD / KEY (ধাপ ১/৩)**\n\n👇 কোন ক্যাটাগরির প্যানেলে পাসওয়ার্ড যোগ করবেন তা সিলেক্ট করুন:",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )

    # ধাপ ২: ওই ক্যাটাগরির সব প্যানেলের নাম বাটন আকারে দেখানো
    elif data.startswith("adm_acat|") and is_admin(user_id):
        cat_key = data.split("|")[1]
        cat = CATALOG[cat_key]
        markup = types.InlineKeyboardMarkup(row_width=1)
        for prod_key, prod_val in cat["products"].items():
            markup.add(types.InlineKeyboardButton(f"🎮 {prod_val['name']}", callback_data=f"adm_aprod|{prod_key}"))
        markup.add(types.InlineKeyboardButton("🔙 Back to Categories", callback_data="adm_add_cat"))
        bot.edit_message_text(
            f"➕ **ADD PASSWORD / KEY (ধাপ ২/৩)**\n📂 ক্যাটাগরি: **{cat['title']}**\n\n👇 নিচের যে প্যানেলে পাসওয়ার্ড যোগ করবেন সেটিতে টিপ দিন:",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )

    # ধাপ ৩: ওই প্যানেলের সব প্ল্যান বাটন আকারে দেখানো
    elif data.startswith("adm_aprod|") and is_admin(user_id):
        prod_key = data.split("|")[1]
        cat_key, prod = find_product(prod_key)
        markup = types.InlineKeyboardMarkup(row_width=1)
        for idx, (plan_name, price) in enumerate(prod["plans"]):
            stock = get_stock_count(prod_key, plan_name)
            markup.add(types.InlineKeyboardButton(f"⏳ {plan_name} ({price}) — স্টক: {stock} টি", callback_data=f"adm_aplan|{prod_key}|{idx}"))
        markup.add(types.InlineKeyboardButton("🔙 Back to Panels", callback_data=f"adm_acat|{cat_key}"))
        bot.edit_message_text(
            f"➕ **ADD PASSWORD / KEY (ধাপ ৩/৩)**\n🎮 প্যানেল: **{prod['name']}**\n\n👇 কোন প্ল্যানের পাসওয়ার্ড যোগ করবেন তা সিলেক্ট করুন:",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )

    # ধাপ ৪: প্ল্যান সিলেক্ট করার পর অ্যাডমিনের কাছ থেকে পাসওয়ার্ড চাওয়া
    elif data.startswith("adm_aplan|") and is_admin(user_id):
        _, prod_key, idx_str = data.split("|")
        cat_key, prod = find_product(prod_key)
        plan_name, price = prod["plans"][int(idx_str)]
        user_states[user_id] = {"step": "admin_awaiting_key", "prod_key": prod_key, "plan_name": plan_name}

        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(types.InlineKeyboardButton("❌ Cancel", callback_data="admin_panel"))
        bot.edit_message_text(
            f"✍️ **এখন পাসওয়ার্ড বা Key লিখে পাঠান!**\n\n"
            f"🎮 প্যানেল: **{prod['name']}**\n"
            f"⏳ প্ল্যান: **{plan_name} ({price})**\n\n"
            f"💡 *টিপস: আপনি চাইলে ১টি পাসওয়ার্ড পাঠাতে পারেন, অথবা নিচে নিচে (প্রতি লাইনে একটি করে) অনেকগুলো পাসওয়ার্ড একসাথে পেস্ট করে পাঠাতে পারেন!*",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )

    # বাটন টিপে স্টক ডিলিট করার মেনু
    elif data == "adm_del_cat" and is_admin(user_id):
        markup = types.InlineKeyboardMarkup(row_width=1)
        for cat_key, cat_val in CATALOG.items():
            markup.add(types.InlineKeyboardButton(f"{cat_val['title']}", callback_data=f"adm_dcat|{cat_key}"))
        markup.add(types.InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_panel"))
        bot.edit_message_text(
            "🗑️ **DELETE STOCK (ক্যাটাগরি বেছে নিন)**\n\n👇 কোন ক্যাটাগরির স্টক মুছতে চান?",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )

    elif data.startswith("adm_dcat|") and is_admin(user_id):
        cat_key = data.split("|")[1]
        cat = CATALOG[cat_key]
        markup = types.InlineKeyboardMarkup(row_width=1)
        for prod_key, prod_val in cat["products"].items():
            markup.add(types.InlineKeyboardButton(f"🎮 {prod_val['name']}", callback_data=f"adm_dprod|{prod_key}"))
        markup.add(types.InlineKeyboardButton("🔙 Back", callback_data="adm_del_cat"))
        bot.edit_message_text(
            f"🗑️ **DELETE STOCK** — **{cat['title']}**\n\n👇 প্যানেল সিলেক্ট করুন:",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )

    elif data.startswith("adm_dprod|") and is_admin(user_id):
        prod_key = data.split("|")[1]
        cat_key, prod = find_product(prod_key)
        markup = types.InlineKeyboardMarkup(row_width=1)
        for idx, (plan_name, price) in enumerate(prod["plans"]):
            stock = get_stock_count(prod_key, plan_name)
            markup.add(types.InlineKeyboardButton(f"🗑️ Clear {plan_name} (স্টক: {stock} টি)", callback_data=f"adm_dplan|{prod_key}|{idx}"))
        markup.add(types.InlineKeyboardButton("🔙 Back", callback_data=f"adm_dcat|{cat_key}"))
        bot.edit_message_text(
            f"🗑️ **DELETE STOCK** — **{prod['name']}**\n\n👇 যে প্ল্যানের সব স্টক মুছতে চান সেটিতে টিপ দিন:",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )

    elif data.startswith("adm_dplan|") and is_admin(user_id):
        _, prod_key, idx_str = data.split("|")
        cat_key, prod = find_product(prod_key)
        plan_name, _ = prod["plans"][int(idx_str)]
        keys_data = load_json(KEYS_FILE)
        item_id = f"{prod_key}|{plan_name}"
        if item_id in keys_data:
            del keys_data[item_id]
            save_json(KEYS_FILE, keys_data)
        bot.answer_callback_query(call.id, f"🗑️ {prod['name']} ({plan_name})-এর সব স্টক মুছে ফেলা হয়েছে!", show_alert=True)
        call.data = f"adm_dprod|{prod_key}"
        callback_handler(call)

    elif data == "adm_stats" and is_admin(user_id):
        users = load_json(USERS_FILE)
        orders = load_json(ORDERS_FILE)
        keys_data = load_json(KEYS_FILE)
        total_orders = sum(len(v) for v in orders.values())
        total_revenue = sum(float(o["price"].replace("$", "")) for u_orders in orders.values() for o in u_orders)
        total_stock = sum(len(v) for v in keys_data.values())
        text = (
            f"📊 — **LIVE SHOP STATISTICS** — 📊\n\n"
            f"👥 Total Users: **{len(users)}**\n"
            f"🛒 Total Orders Sold: **{total_orders}**\n"
            f"💰 Total Sales Revenue: **${total_revenue:.2f}**\n"
            f"🔑 Available Auto-Stock Keys: **{total_stock}**"
        )
        bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=get_admin_panel_markup())

    elif data == "adm_stocks" and is_admin(user_id):
        keys_data = load_json(KEYS_FILE)
        lines = ["📦 **CURRENT AUTO-STOCK LIST:**\n"]
        has_stock = False
        for item_id, k_list in keys_data.items():
            if len(k_list) > 0:
                has_stock = True
                p_key, p_plan = item_id.split("|")
                _, prod = find_product(p_key)
                p_name = prod["name"] if prod else p_key
                lines.append(f"• **{p_name}** ({p_plan}): **{len(k_list)} টি** বাকি আছে")
        if not has_stock:
            lines.append("⚠️ বর্তমানে স্টকে কোনো Key/পাসওয়ার্ড যোগ করা নেই।")
        bot.edit_message_text("\n".join(lines), chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=get_admin_panel_markup())

    elif data == "adm_help_bal" and is_admin(user_id):
        text = (
            "💰 **কাস্টমারের ব্যালেন্স কন্ট্রোল কমান্ড:**\n\n"
            "➕ **ব্যালেন্স যোগ করতে:**\n"
            "`/addbalance User_ID Amount`\n"
            "*(যেমন: `/addbalance 9225920125 5`)*\n\n"
            "➖ **ব্যালেন্স কাটতে:**\n"
            "`/cutbalance User_ID Amount`\n"
            "*(যেমন: `/cutbalance 9225920125 2`)*"
        )
        bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=get_admin_panel_markup())

    elif data == "adm_help_bc" and is_admin(user_id):
        text = (
            "📢 **সব ইউজারকে একসাথে মেসেজ (Broadcast) পাঠান:**\n\n"
            "যেকোনো নতুন আপডেট বা অফার সব কাস্টমারকে জানাতে লিখুন:\n"
            "`/broadcast আজকে সব প্যানেলে ২০% ডিসকাউন্ট চলছে!`"
        )
        bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=get_admin_panel_markup())

    # কাস্টমার শপ মেনু
    elif data == "shop_now":
        markup = types.InlineKeyboardMarkup(row_width=1)
        for cat_key, cat_val in CATALOG.items():
            count = len(cat_val["products"])
            markup.add(types.InlineKeyboardButton(f"{cat_val['title']} ({count})", callback_data=cat_key))
        markup.add(types.InlineKeyboardButton("🔙 Back to Menu", callback_data="back_menu"))

        bot.edit_message_text(
            "🎮 — **CHOOSE A CATEGORY** — 🎮\n\n👇 Pick what you play on:",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )

    elif data in CATALOG:
        cat = CATALOG[data]
        markup = types.InlineKeyboardMarkup(row_width=1)
        for prod_key, prod_val in cat["products"].items():
            markup.add(types.InlineKeyboardButton(f"🎮 {prod_val['name']}", callback_data=f"prod|{data}|{prod_key}"))
        markup.add(
            types.InlineKeyboardButton("🗂️ All Categories", callback_data="shop_now"),
            types.InlineKeyboardButton("🔙 Main Menu", callback_data="back_menu")
        )

        text = (
            f"{cat['title']} • Available Products\n\n"
            f"⚡ Instant auto key delivery\n"
            f"✅ Verified & updated builds\n"
            f"💳 Wallet Balance / bKash / Nagad / Rocket\n\n"
            f"Select a Mod below:"
        )
        bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=markup)

    elif data.startswith("prod|"):
        _, cat_key, prod_key = data.split("|")
        prod = CATALOG[cat_key]["products"][prod_key]
        bal = get_user_balance(user_id)

        text = f"🎮 **{prod['name']}**\n💰 Your Balance: **${bal:.2f}**\n\n"
        markup = types.InlineKeyboardMarkup(row_width=1)

        for idx, (plan_name, price) in enumerate(prod["plans"]):
            stock = get_stock_count(prod_key, plan_name)
            bdt_price = int(round(float(price.replace("$", "")) * BDT_RATE))
            stock_status = f"✅ In Stock ({stock})" if stock > 0 else "⚠️ Out of Stock"
            text += f"🔹 **{plan_name}** — **{price} ({bdt_price} Tk)**\n📦 Stock: {stock_status}\n\n"
            markup.add(types.InlineKeyboardButton(f"🛒 Buy {plan_name} – {price} ({bdt_price} Tk)", callback_data=f"buy|{prod_key}|{idx}"))

        text += "👇 Select your plan below:"
        markup.add(types.InlineKeyboardButton("📥 Download Panel / APK", url=DOWNLOAD_LINK))
        markup.add(types.InlineKeyboardButton("🔙 Back to Shop", callback_data=cat_key))

        bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=markup)

    # কেনার পেজ
    elif data.startswith("buy|"):
        _, prod_key, idx_str = data.split("|")
        cat_key, prod = find_product(prod_key)
        plan_name, price_str = prod["plans"][int(idx_str)]
        price_val = float(price_str.replace("$", ""))
        bdt_val = int(round(price_val * BDT_RATE))
        bal = get_user_balance(user_id)
        stock = get_stock_count(prod_key, plan_name)

        markup = types.InlineKeyboardMarkup(row_width=1)
        if bal >= price_val:
            markup.add(types.InlineKeyboardButton(f"✅ Pay with Balance (${price_val:.2f})", callback_data=f"paybal|{prod_key}|{idx_str}"))
        else:
            markup.add(types.InlineKeyboardButton(f"💳 Pay & Buy Now ({price_str} / {bdt_val} Tk)", callback_data=f"dirpay|{prod_key}|{idx_str}"))
            markup.add(types.InlineKeyboardButton("💰 Add Custom Balance", callback_data="add_balance"))
        markup.add(types.InlineKeyboardButton("📥 Download Panel / Files", url=DOWNLOAD_LINK))
        markup.add(types.InlineKeyboardButton("💬 Contact Admin", url=ADMIN_TELEGRAM))
        markup.add(types.InlineKeyboardButton("🔙 Back to Product", callback_data=f"prod|{cat_key}|{prod_key}"))

        text = (
            f"🛒 **ORDER SUMMARY**\n\n"
            f"📦 Product: **{prod['name']}**\n"
            f"⏳ Plan: **{plan_name}**\n"
            f"💰 Price: **{price_str} ({bdt_val} Taka)**\n"
            f"📊 Auto-Stock: **{stock} Available**\n\n"
            f"👛 **Your Wallet Balance: ${bal:.2f}**\n\n"
        )
        if bal >= price_val:
            text += "👇 নিচের বাটনে ক্লিক করলেই ব্যালেন্স কেটে সাথে সাথে Key/পাসওয়ার্ড পেয়ে যাবেন!"
        else:
            text += f"👇 আপনার ব্যালেন্স কম আছে। নিচের **Pay & Buy Now ({bdt_val} Tk)** বাটনে টিপ দিয়ে সরাসরি বিকাশ/নগদ/রকেটে **{bdt_val} টাকা** পাঠিয়ে প্যানেলটি কিনুন!"

        bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=markup)

    # সরাসরি প্যানেলের exact টাকা পেমেন্ট করে কেনার ধাপ
    elif data.startswith("dirpay|"):
        _, prod_key, idx_str = data.split("|")
        cat_key, prod = find_product(prod_key)
        plan_name, price_str = prod["plans"][int(idx_str)]
        price_val = float(price_str.replace("$", ""))
        bdt_val = int(round(price_val * BDT_RATE))

        user_states[user_id] = {
            "step": "awaiting_trx",
            "usd": price_val,
            "bdt": bdt_val,
            "auto_buy": {"prod_key": prod_key, "idx_str": idx_str}
        }

        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(types.InlineKeyboardButton("❌ Cancel", callback_data=f"buy|{prod_key}|{idx_str}"))

        text = (
            f"💳 **DIRECT PANEL PAYMENT**\n\n"
            f"📦 Panel: **{prod['name']} ({plan_name})**\n"
            f"💰 Exact Amount: **{price_str} ({bdt_val} Taka)**\n\n"
            f"📱 **bKash / Nagad:** `{BKASH_NAGAD_NUMBER}`\n"
            f"🚀 **Rocket:** `{ROCKET_NUMBER}`\n\n"
            f"১. প্রথমে উপরের যেকোনো একটি নম্বরে ঠিক **{bdt_val} টাকা Send Money** করুন।\n"
            f"২. এরপর বিকাশ/নগদ/রকেট থেকে পাওয়া **Transaction ID (TrxID)** নিচে লিখে পাঠান:\n\n"
            f"⚡ *পেমেন্ট ভেরিফাই হওয়া মাত্রই আপনার প্যানেলের Key/পাসওয়ার্ড অটোমেটিক চলে আসবে!*"
        )
        bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=markup)

    # ব্যালেন্স দিয়ে পেমেন্ট ও অটো Key ডেলিভারি
    elif data.startswith("paybal|"):
        _, prod_key, idx_str = data.split("|")
        cat_key, prod = find_product(prod_key)
        plan_name, price_str = prod["plans"][int(idx_str)]
        price_val = float(price_str.replace("$", ""))
        bal = get_user_balance(user_id)

        if bal < price_val:
            bot.answer_callback_query(call.id, "❌ আপনার অ্যাকাউন্টে পর্যাপ্ত ব্যালেন্স নেই!", show_alert=True)
            return

        complete_order_delivery(call.message.chat.id, user_id, user_name, prod_key, idx_str, message_id=call.message.message_id)

    # Add Balance মেনু
    elif data == "add_balance":
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.add(
            types.InlineKeyboardButton("💵 $0.40 (48 Tk)", callback_data="dep_0.40"),
            types.InlineKeyboardButton("💵 $1 (120 Tk)", callback_data="dep_1"),
            types.InlineKeyboardButton("💵 $2 (240 Tk)", callback_data="dep_2"),
            types.InlineKeyboardButton("💵 $5 (600 Tk)", callback_data="dep_5"),
            types.InlineKeyboardButton("💵 $10 (1200 Tk)", callback_data="dep_10"),
            types.InlineKeyboardButton("✍️ Custom Taka (নিজে লিখুন)", callback_data="dep_custom")
        )
        markup.add(types.InlineKeyboardButton("🔙 Back to Menu", callback_data="back_menu"))

        text = (
            f"💳 **AUTO ADD BALANCE (bKash / Nagad / Rocket)**\n\n"
            f"⚡ **Send Money (Personal Numbers):**\n"
            f"📱 **bKash / Nagad:** `{BKASH_NAGAD_NUMBER}`\n"
            f"🚀 **Rocket:** `{ROCKET_NUMBER}`\n"
            f"💱 Rate: **$1 = {int(BDT_RATE)} Taka**\n\n"
            f"👇 আপনি কত টাকা ডিপোজিট করতে চান তা সিলেক্ট করুন:"
        )
        bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=markup)

    elif data == "dep_custom":
        user_states[user_id] = {"step": "awaiting_custom_bdt"}
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(types.InlineKeyboardButton("❌ Cancel", callback_data="add_balance"))
        bot.edit_message_text(
            f"✍️ **আপনি কত টাকা ডিপোজিট করতে চান তা সংখ্যায় লিখে পাঠান:**\n\n"
            f"*(যেমন: `50` বা `150` বা `240` লিখুন। সর্বনিম্ন ২০ টাকা)*",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )

    elif data.startswith("dep_"):
        amt_usd = float(data.split("_")[1])
        amt_bdt = int(round(amt_usd * BDT_RATE))
        user_states[user_id] = {"step": "awaiting_trx", "usd": amt_usd, "bdt": amt_bdt}

        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(types.InlineKeyboardButton("❌ Cancel", callback_data="back_menu"))

        text = (
            f"💳 **PAYMENT VERIFICATION**\n\n"
            f"💰 Amount: **${amt_usd:.2f} ({amt_bdt} Taka)**\n"
            f"📱 **bKash / Nagad:** `{BKASH_NAGAD_NUMBER}`\n"
            f"🚀 **Rocket:** `{ROCKET_NUMBER}`\n\n"
            f"১. প্রথমে উপরের যেকোনো একটি নম্বরে **{amt_bdt} টাকা Send Money** করুন।\n"
            f"২. এরপর বিকাশ/নগদ/রকেট থেকে পাওয়া **Transaction ID (TrxID)** নিচে লিখে পাঠান:\n\n"
            f"⚠️ *সতর্কতা: ভুল বা ভুয়া TrxID দিলে ব্যালেন্স যোগ হবে না!*"
        )
        bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=markup)

    elif data.startswith("app_trx|") or data.startswith("rej_trx|"):
        if not is_admin(user_id):
            return
        action, trx_id = data.split("|")
        db = get_trx_db()
        req = db["pending"].get(trx_id)
        if not req:
            bot.answer_callback_query(call.id, "⚠️ এই রিকোয়েস্টটি ইতিমধ্যে প্রসেস হয়ে গেছে!", show_alert=True)
            return

        target_uid = req["user_id"]
        usd_amt = req["usd"]
        auto_buy = req.get("auto_buy")

        if action == "app_trx":
            if trx_id in db["used_trx"]:
                bot.answer_callback_query(call.id, "❌ এই TrxID আগেই ব্যবহৃত হয়েছে!", show_alert=True)
                return
            db["used_trx"].append(trx_id)
            del db["pending"][trx_id]
            save_json(TRX_FILE, db)

            new_bal = update_user_balance(target_uid, usd_amt)
            bot.edit_message_text(
                f"✅ **APPROVED!**\n👤 User ID: `{target_uid}`\n🧾 TrxID: `{trx_id}`\n💰 Added: **${usd_amt:.2f}** (New Bal: ${new_bal:.2f})",
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                parse_mode="Markdown"
            )
            try:
                bot.send_message(int(target_uid), f"🎉 আপনার পেমেন্ট ভেরিফাই সফল হয়েছে!\n🧾 TrxID: `{trx_id}`\n💰 যোগ হয়েছে: **${usd_amt:.2f}**\n👛 বর্তমান ব্যালেন্স: **${new_bal:.2f}**", parse_mode="Markdown")
                if auto_buy:
                    users = load_json(USERS_FILE)
                    t_name = users.get(str(target_uid), {}).get("name", "Customer")
                    complete_order_delivery(int(target_uid), int(target_uid), t_name, auto_buy["prod_key"], auto_buy["idx_str"])
            except Exception:
                pass

        elif action == "rej_trx":
            del db["pending"][trx_id]
            save_json(TRX_FILE, db)
            bot.edit_message_text(
                f"❌ **REJECTED (ভুল TrxID)!**\n👤 User ID: `{target_uid}`\n🧾 TrxID: `{trx_id}` বাতিল করা হয়েছে।",
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                parse_mode="Markdown"
            )
            try:
                bot.send_message(int(target_uid), f"❌ আপনার দেওয়া Transaction ID (`{trx_id}`) সঠিক নয় বা পেমেন্ট পাওয়া যায়নি! সঠিক TrxID দিয়ে আবার চেষ্টা করুন।", parse_mode="Markdown")
            except Exception:
                pass

    elif data == "profile":
        bal = get_user_balance(user_id)
        orders = get_user_orders(user_id)
        total_spent = sum(float(o["price"].replace("$", "")) for o in orders)
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(types.InlineKeyboardButton("💎 Activate VIP Reseller (50% OFF)", callback_data="vip_reseller"))
        markup.add(types.InlineKeyboardButton("🔙 Back to Menu", callback_data="back_menu"))

        text = (
            f"👤 — **YOUR PROFILE** — 👤\n\n"
            f"🆔 User ID: `{user_id}`\n"
            f"👤 Name: **{safe_md(user_name)}**\n"
            f"🏷️ Account: Customer\n\n"
            f"💰 **Main Balance: ${bal:.2f}**\n\n"
            f"📊 **Statistics**\n"
            f"• Orders: {len(orders)}\n"
            f"• Spent: ${total_spent:.2f}\n"
            f"• Referrals: 0"
        )
        bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=markup)

    elif data == "my_orders":
        orders = get_user_orders(user_id)
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(types.InlineKeyboardButton("📥 Download Panel & Files", url=DOWNLOAD_LINK))
        markup.add(types.InlineKeyboardButton("🔙 Back to Menu", callback_data="back_menu"))
        if not orders:
            text = "📋 **MY ORDERS**\n\nআপনার এখনো কোনো অর্ডার নেই!"
        else:
            text = "📋 **YOUR PURCHASED KEYS:**\n\n"
            for o in reversed(orders[-10:]):
                text += f"📦 **{o['product']}** ({o['plan']}) — {o['price']}\n🔑 `{o['key']}`\n🕒 {o['date']}\n\n"
        bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=markup)

    elif data == "referral":
        bot.answer_callback_query(call.id, f"🤝 আপনার রেফারেল আইডি: {user_id} — বন্ধুদের শেয়ার করে বোনাস পান!", show_alert=True)

    # লাকি স্পিন (প্রতি ২৪ ঘণ্টায় ১ বার ফ্রি স্পিন)
    elif data == "lucky_spin":
        spins_db = load_json(SPINS_FILE)
        uid = str(user_id)
        current_time = time.time()
        cooldown = 24 * 60 * 60  # ২৪ ঘণ্টা (৮৬,৪০০ সেকেন্ড)

        last_spin = float(spins_db.get(uid, 0))
        elapsed = current_time - last_spin

        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔙 Back to Menu", callback_data="back_menu"))

        if elapsed < cooldown:
            remaining = int(cooldown - elapsed)
            hours = remaining // 3600
            minutes = (remaining % 3600) // 60
            bot.edit_message_text(
                f"⏳ **DAILY LUCKY SPIN**\n\n"
                f"আপনি আজকের ফ্রি স্পিন ইতিমধ্যে ব্যবহার করেছেন!\n"
                f"🕒 আবার স্পিন করতে পারবেন **{hours} ঘণ্টা {minutes} মিনিট** পর।",
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                parse_mode="Markdown",
                reply_markup=markup
            )
            return

        bot.edit_message_text(
            "🎰 **লাকি স্পিন ঘুরছে...** 🎡",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown"
        )
        time.sleep(1.5)

        weights = [r["weight"] for r in SPIN_REWARDS]
        won = random.choices(SPIN_REWARDS, weights=weights, k=1)[0]

        spins_db[uid] = current_time
        save_json(SPINS_FILE, spins_db)

        if won["usd"] > 0:
            new_bal = update_user_balance(user_id, won["usd"])
            res_text = (
                f"🎡 **LUCKY SPIN RESULT** 🎡\n\n"
                f"{won['label']}\n"
                f"💰 বর্তমান ব্যালেন্স: **${new_bal:.2f}**\n\n"
                f"🕒 পরবর্তী ফ্রি স্পিন: **২৪ ঘণ্টা পর**।"
            )
        else:
            bal = get_user_balance(user_id)
            res_text = (
                f"🎡 **LUCKY SPIN RESULT** 🎡\n\n"
                f"{won['label']}\n"
                f"💰 বর্তমান ব্যালেন্স: **${bal:.2f}**\n\n"
                f"🕒 পরবর্তী ফ্রি স্পিন: **২৪ ঘণ্টা পর**।"
            )

        bot.edit_message_text(
            res_text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )

    elif data == "how_to_use":
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.add(
            types.InlineKeyboardButton("🇮🇳 India Tutorials", url=ADMIN_TELEGRAM),
            types.InlineKeyboardButton("🇧🇩 Bangladesh Tutorial", url=ADMIN_TELEGRAM),
            types.InlineKeyboardButton("🌍 Global Tutorials", url=ADMIN_TELEGRAM)
        )
        markup.add(types.InlineKeyboardButton("🔙 Back to Menu", callback_data="back_menu"))
        bot.edit_message_text(
            "📖 **How to Use — Video Tutorials**\n\nSelect your country to watch step-by-step purchase & setup guides:",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )

    elif data == "reset_key":
        markup = types.InlineKeyboardMarkup(row_width=2)
        mods = ["BRMODS", "HG CHEATS", "DRIPCLIENT", "ZYRTION PRO", "ANGRY MOD", "HAXXCKERPRO", "FLUORITE IOS", "REZZX MOD", "PHANTOM", "VOLUME STEAMER", "HEXBLADE", "ZENREG", "MYTH PANEL"]
        for m in mods:
            markup.add(types.InlineKeyboardButton(f"🔑 {m}", url=ADMIN_TELEGRAM))
        markup.add(types.InlineKeyboardButton("🔙 Back to Menu", callback_data="back_menu"))
        bot.edit_message_text(
            "🔑 **LICENSE KEY / HWID RESET**\n\nSelect your product / mod below to reset your key via Admin (@Riyad34ff):",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )

    elif data == "support":
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(types.InlineKeyboardButton("🎫 Open New Ticket (Admin)", url=ADMIN_TELEGRAM))
        markup.add(types.InlineKeyboardButton("🔙 Back to Menu", callback_data="back_menu"))
        bot.edit_message_text(
            f"💬 — **SUPPORT CENTER** — 💬\n\n"
            f"Need help? We're here for you!\n"
            f"📞 bKash/Nagad: `{BKASH_NAGAD_NUMBER}`\n"
            f"🚀 Rocket: `{ROCKET_NUMBER}`\n"
            f"👤 Telegram: @Riyad34ff",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="Markdown",
            reply_markup=markup
        )

    elif data == "vip_reseller":
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(types.InlineKeyboardButton("💎 Top-Up $20.00 & Activate", url=ADMIN_TELEGRAM))
        markup.add(types.InlineKeyboardButton("🔙 Back to Menu", callback_data="back_menu"))
        text = (
            "💎 **Become VIP Reseller — Auto 50% OFF**\n\n"
            "Upgrade your account to unlock **Auto 50% OFF** on ALL main store prices!\n\n"
            "💰 **Required Top-Up: $20.00 USD**\n"
            "💳 Main Balance: 100% goes to your Main Wallet Balance!\n"
            "🏷️ Reseller Discount: 50% OFF Auto on all main prices\n"
            "✅ Approval: Instant Auto-Approve"
        )
        bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=markup)

# কাস্টমার যখন Custom টাকার পরিমাণ লিখে পাঠাবে
@bot.message_handler(func=lambda m: m.from_user.id in user_states and user_states[m.from_user.id].get("step") == "awaiting_custom_bdt")
def handle_custom_bdt(message):
    user_id = message.from_user.id
    try:
        amt_bdt = int(float(message.text.strip()))
        if amt_bdt < 20:
            bot.reply_to(message, "⚠️ সর্বনিম্ন **২০ টাকা** ডিপোজিট করতে হবে! আবার লিখুন:", parse_mode="Markdown")
            return
        amt_usd = round(amt_bdt / BDT_RATE, 2)
        user_states[user_id] = {"step": "awaiting_trx", "usd": amt_usd, "bdt": amt_bdt}

        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(types.InlineKeyboardButton("❌ Cancel", callback_data="back_menu"))
        bot.reply_to(
            message,
            f"💳 **PAYMENT VERIFICATION**\n\n"
            f"💰 Amount: **{amt_bdt} Taka (${amt_usd:.2f})**\n"
            f"📱 **bKash / Nagad:** `{BKASH_NAGAD_NUMBER}`\n"
            f"🚀 **Rocket:** `{ROCKET_NUMBER}`\n\n"
            f"১. উপরের যেকোনো একটি নম্বরে **{amt_bdt} টাকা Send Money** করুন।\n"
            f"২. এরপর বিকাশ/নগদ/রকেট থেকে পাওয়া **Transaction ID (TrxID)** নিচে লিখে পাঠান:",
            parse_mode="Markdown",
            reply_markup=markup
        )
    except Exception:
        bot.reply_to(message, "⚠️ শুধুমাত্র ইংরেজি সংখ্যায় টাকার পরিমাণ লিখুন (যেমন: `50` বা `120`):", parse_mode="Markdown")

# কাস্টমার যখন TrxID লিখে পাঠাবে তখন চেক করার হ্যান্ডলার
@bot.message_handler(func=lambda m: m.from_user.id in user_states and user_states[m.from_user.id].get("step") == "awaiting_trx")
def verify_user_trx(message):
    user_id = message.from_user.id
    user_name = message.from_user.first_name or "User"
    trx_id = message.text.strip().upper()
    state = user_states[user_id]
    amt_usd = state["usd"]
    amt_bdt = state["bdt"]
    auto_buy = state.get("auto_buy")

    if not re.match(r'^[A-Z0-9]{8,12}$', trx_id):
        bot.reply_to(
            message,
            "❌ **ভুল Transaction ID!**\nবিকাশ, নগদ বা রকেট TrxID সাধারণত ৮ থেকে ১২ অক্ষরের ইংরেজি বর্ণ ও সংখ্যার হয় (যেমন: `BGH76K9L2M`)।\nসঠিক TrxID আবার লিখে পাঠান:",
            parse_mode="Markdown"
        )
        return

    db = get_trx_db()

    if trx_id in db["used_trx"] or trx_id in db["pending"]:
        bot.reply_to(
            message,
            "❌ **এই Transaction ID ইতিমধ্যে ব্যবহৃত হয়েছে বা প্রক্রিয়াধীন আছে!**\nভুল বা পুরোনো TrxID দিয়ে ব্যালেন্স যোগ করা যাবে না।",
            parse_mode="Markdown"
        )
        user_states.pop(user_id, None)
        return

    if trx_id in db["verified_sms"] and not db["verified_sms"][trx_id]["used"]:
        sms_info = db["verified_sms"][trx_id]
        if sms_info["bdt"] < amt_bdt:
            bot.reply_to(message, f"❌ আপনি **{amt_bdt} Tk** সিলেক্ট করেছেন, কিন্তু এই TrxID-তে এসেছে **{sms_info['bdt']} Tk**! সঠিক পরিমাণ সিলেক্ট করে আবার চেষ্টা করুন।", parse_mode="Markdown")
            return

        db["verified_sms"][trx_id]["used"] = True
        db["used_trx"].append(trx_id)
        save_json(TRX_FILE, db)
        user_states.pop(user_id, None)

        new_bal = update_user_balance(user_id, sms_info["usd"])
        bot.reply_to(
            message,
            f"🎉 **অটো পেমেন্ট ভেরিফাই সফল হয়েছে!** 🎉\n\n"
            f"🧾 TrxID: `{trx_id}`\n"
            f"💰 যোগ হয়েছে: **${sms_info['usd']:.2f} ({sms_info['bdt']} Tk)**\n"
            f"👛 বর্তমান ব্যালেন্স: **${new_bal:.2f}**",
            parse_mode="Markdown"
        )
        if auto_buy:
            complete_order_delivery(message.chat.id, user_id, user_name, auto_buy["prod_key"], auto_buy["idx_str"])
        return

    db["pending"][trx_id] = {
        "user_id": user_id,
        "usd": amt_usd,
        "bdt": amt_bdt,
        "auto_buy": auto_buy
    }
    save_json(TRX_FILE, db)
    user_states.pop(user_id, None)

    bot.reply_to(
        message,
        f"⏳ **আপনার ট্রানজেকশন আইডি (`{trx_id}`) যাচাইয়ের জন্য পাঠানো হয়েছে!**\n"
        f"পেমেন্ট সঠিক হলে কয়েক মুহূর্তের মধ্যেই আপনার অ্যাকাউন্টে **${amt_usd:.2f}** যোগ হয়ে যাবে" + (" এবং প্যানেলটি অটো ডেলিভারি হয়ে যাবে।" if auto_buy else "।"),
        parse_mode="Markdown"
    )

    product_info = ""
    if auto_buy:
        _, prod = find_product(auto_buy["prod_key"])
        if prod:
            p_name, _ = prod["plans"][int(auto_buy["idx_str"])]
            product_info = f"📦 Panel: **{prod['name']} ({p_name})**\n"

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton(f"✅ Approve (${amt_usd:.2f})", callback_data=f"app_trx|{trx_id}"),
        types.InlineKeyboardButton("❌ Reject (ভুল TrxID)", callback_data=f"rej_trx|{trx_id}")
    )
    notify_all_admins(
        f"💳 **নতুন ডিপোজিট / পেমেন্ট রিকোয়েস্ট!**\n\n"
        f"👤 User: {safe_md(user_name)} (`{user_id}`)\n"
        f"{product_info}"
        f"💰 Amount: **${amt_usd:.2f} ({amt_bdt} Tk)**\n"
        f"🧾 TrxID: `{trx_id}`\n\n"
        f"আপনার বিকাশ/নগদ/রকেট চেক করে নিচের বাটনে ক্লিক করুন:",
        reply_markup=markup
    )

print("MD RIYAD VAI বট চালু হয়েছে...")
bot.infinity_polling(skip_pending=True)