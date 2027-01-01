# ================================================
# 3MH TECHNOLOGIES
# Telegram: t.me/j49_c
# Website : 3mh.pages.dev
# ================================================
from concurrent.futures import ThreadPoolExecutor
import html as _html
import json
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

# --- توكن البوت مضبوط تلقائياً (السطر 16) ---
BOT_TOKEN = "9049417464:AAE3CLxYa2FdeBj9wVv8elJMVE3CVGrO410"
ADMIN_IDS = [8745391308, 8918794459]
STARS_OWNER_ID = 8745391308
CHANNELS = ["bandinsta123"]
USDT_TRC20_ADDR = "TJPSxMvpRmRFjjPWZWR372Sk1GPP35Zdgh"
BINANCE_PAY_ID = "1152107315"
OWNER_CREDIT = "@Tvuvtx"
REF_BONUS_PERCENT = 5.0
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev

if not BOT_TOKEN or BOT_TOKEN == "PUT_YOUR_BOT_TOKEN_HERE":
    BOT_TOKEN = input("أدخل توكن البوت (BOT_TOKEN): ").strip()

API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}/"
DB_PATH = "ban_bot.db"
DB_LOCK = threading.Lock()
JOIN_CACHE_LOCK = threading.Lock()
JOIN_CACHE: Dict[int, Tuple[float, bool, Optional[str]]] = {}
RATE_LOCK = threading.Lock()
USER_LAST_MSG: Dict[int, float] = {}
EXECUTOR = ThreadPoolExecutor(max_workers=6)
BOT_USERNAME: str = ""

E = {
    "eyes": "5210956306952758910",
    "smile": "5461117441612462242",
    "bolt": "5456140674028019486",
    "stop": "5260293700088511294",
    "ban": "5240241223632954241",
    "warn": "5447644880824181073",
    "globe": "5447410659077661506",
    "chat": "5443038326535759644",
    "chart": "5231200819986047254",
    "check": "5206607081334906820",
    "cross": "5210952531676504517",
    "bell": "5458603043203327669",
    "pin": "5397782960512444700",
    "dollar": "5409048419211682843",
    "crypto": "5231005931550030290",
    "arrow_r": "5416117059207572332",
    "flame": "5424972470023104089",
    "mega": "5424818078833715060",
    "search": "5231012545799666522",
    "shield": "5251203410396458957",
    "link": "5271604874419647061",
    "info": "5334544901428229844",
    "star": "5438496463044752972",
    "crown": "5217822164362739968",
    "lock": "5296369303661067030",
    "gear": "5341715473882955310",
    "spin": "5386367538735104399",
    "home": "5416041192905265756",
    "party": "5461151367559141950",
    "refresh": "5375338737028841420",
    "edit": "5395444784611480792",
}
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev

F = {
    "eyes": "👀", "smile": "🙂", "bolt": "⚡️", "stop": "⛔️", "ban": "🚫",
    "warn": "⚠️", "globe": "🌐", "chat": "💬", "chart": "📊", "check": "✔️",
    "cross": "❌", "bell": "🔔", "pin": "📌", "dollar": "💵", "crypto": "💸",
    "arrow_r": "➡️", "flame": "🔥", "mega": "📣", "search": "🔍", "shield": "🛡",
    "link": "🔗", "info": "ℹ️", "star": "⭐️", "crown": "👑", "lock": "🔒",
    "gear": "⚙️", "spin": "⌛", "home": "🏠", "party": "🎉", "refresh": "🔄",
    "edit": "✏️",
}

I18N: Dict[str, Dict[str, str]] = {
    "ar": {
        "home_title": "بوت خدمات التبنيد",
        "home_desc": "أرسل رابط أو يوزر الحساب وعدد المتابعين لتحديد السعر تلقائياً.",
        "refund_note": "في حال عدم التنفيذ أو الرفض يتم إرجاع نجومك أو مبلغك.",
        "help_text": "الأوامر: /start، /ban، /prices، /orders، /ref، /promo، /lang، /owner.",
        "btn_new": "طلب تبنيد حساب جديد",
        "btn_orders": "طلباتي السابقة",
        "btn_prices": "الأسعار",
        "btn_ref": "نظام الإحالات",
        "btn_promo": "كود خصم",
        "btn_lang": "تغيير اللغة",
        "btn_help": "المساعدة",
        "btn_owner": "لوحة المالك",
        "btn_back": "العودة للقائمة الرئيسية",
        "join_title": "اشتراك إجباري",
        "join_desc": "عليك الاشتراك في القناة أولاً لاستخدام البوت.",
        "join_btn": "قناة الاشتراك",
        "verify_btn": "تحقق",
        "ask_target": "أرسل الرابط أو اليوزر وعدد المتابعين (مثال: @nsjkdc 8436 أو في سطرين).",
        "ask_followers": "أرسل عدد المتابعين كرقم فقط (مثال: 8436).",
        "price_title": "تفاصيل التسعير",
        "pay_stars": "الدفع بنجوم تليجرام",
        "pay_usdt": "الدفع USDT TRC20",
        "pay_binance": "الدفع Binance Pay",
        "pay_shamcash": "شام كاش (تواصل خاص مع المالك)",
        "pay_free_ref": "تأكيد الطلب مجاناً (مكافأة الإحالات)",
        "cancel": "إلغاء الطلب",
        "ask_wallet": "أرسل معلومات محفظتك/حسابك ورقم العملية (TxID) لنتأكد من التحويل.",
        "order_sent": "تم إرسال طلبك رقم #{oid} للمراجعة.",
        "no_orders": "لا توجد طلبات مسجلة حتى الآن.",
        "ref_title": "نظام الإحالات",
        "ref_count": "عدد الإحالات",
        "ref_balance": "رصيد المكافآت ($)",
        "ref_free_label": "طلبات تبنيد مجانية متاحة (≤ 1,000 متابع)",
        "ref_link_label": "رابط الإحالة الخاص بك",
        "ref_bonus_note": "كل {req} إحالات تمنحك تبنيد مجاني لحساب حتى {max_f:,} متابع + {pct}% مكافأة من قيمة طلبات المدعوين.",
        "ban_msg": "منذ دقيقة تقريبًا\nلقد أزلنا حساب {target} لانتهاك معايير مجتمعنا\n\nلقد راجعنا الحساب وتبيّن لنا أنه ينتهك معايير مجتمعنا.\nلقد أخبرنا الشخص بأنه قد تمت إزالة منشوره ولكن دون الإفصاح عن هوية مقدم البلاغ.\nتعد البلاغات المماثلة لبلاغك هذا جزءًا مهمًا في جعل Instagram مكانًا آمنًا ويرحب بالجميع.",
        "refunded_msg": "تم رفض الطلب رقم #{oid} وتمت معالجة الاسترجاع ({note}).",
        "owner_locked": "هذا الزر مقفول ومخصص للملاك فقط.",
        "banned_user": "تم حظر حسابك من استخدام هذا البوت.",
        "dup_order": "يوجد طلب مفتوح بالفعل لهذا الحساب.",
        "maint_msg": "البوت في وضع الصيانة حالياً، يرجى المحاولة لاحقاً.",
    },
    "en": {
        "home_title": "Account Ban Service Bot",
        "home_desc": "Send the account link or username and follower count for automatic pricing.",
        "refund_note": "If rejected or not executed, your Stars or payment is refunded.",
        "help_text": "Commands: /start, /ban, /prices, /orders, /ref, /promo, /lang, /owner.",
        "btn_new": "New Ban Order",
        "btn_orders": "My Orders",
        "btn_prices": "Pricing",
        "btn_ref": "Referrals",
        "btn_promo": "Promo Code",
        "btn_lang": "Change Language",
        "btn_help": "Help",
        "btn_owner": "Owner Panel",
        "btn_back": "Back to Main Menu",
        "join_title": "Mandatory Subscription",
        "join_desc": "You must join the channel first to use the bot.",
        "join_btn": "Join Channel",
        "verify_btn": "Verify",
        "ask_target": "Send target and followers (e.g. @nsjkdc 8436 or on two lines).",
        "ask_followers": "Send follower count as a number (e.g. 8436).",
        "price_title": "Pricing Details",
        "pay_stars": "Pay with Telegram Stars",
        "pay_usdt": "Pay USDT TRC20",
        "pay_binance": "Pay Binance Pay",
        "pay_shamcash": "ShamCash (DM Owner)",
        "pay_free_ref": "Confirm Free Order (Referral Reward)",
        "cancel": "Cancel Order",
        "ask_wallet": "Send your wallet/account details and TxID so we can verify your transfer.",
        "order_sent": "Order #{oid} has been submitted for review.",
        "no_orders": "No orders found yet.",
        "ref_title": "Referral System",
        "ref_count": "Total Referrals",
        "ref_balance": "Bonus Balance ($)",
        "ref_free_label": "Free Ban Credits (≤ 1,000 followers)",
        "ref_link_label": "Your Referral Link",
        "ref_bonus_note": "Every {req} referrals earn 1 free ban for accounts up to {max_f:,} followers + {pct}% bonus from referred orders.",
        "ban_msg": "About a minute ago\nWe removed {target} for violating our Community Standards\n\nWe reviewed the account and found it violates our Community Standards.\nWe let the person know their post was removed without revealing who reported it.\nReports like yours help keep Instagram safe and welcoming.",
        "refunded_msg": "Order #{oid} was rejected and refund was processed ({note}).",
        "owner_locked": "This button is locked for owners only.",
        "banned_user": "Your account is banned from using this bot.",
        "dup_order": "There is already an open order for this account.",
        "maint_msg": "Bot is currently under maintenance. Please try again later.",
    },
    "hi": {
        "home_title": "अकाउंट बैन सर्विस बॉट",
        "home_desc": "ऑटोमैटिक प्राइसिंग के लिए अकाउंट लिंक/यूज़रनेम और फॉलोअर्स भेजें।",
        "refund_note": "अस्वीकार होने पर आपके स्टार्स या भुगतान वापस कर दिए जाएंगे।",
        "help_text": "कमांड्स: /start, /ban, /prices, /orders, /ref, /promo, /lang, /owner.",
        "btn_new": "नया ऑर्डर",
        "btn_orders": "मेरे ऑर्डर",
        "btn_prices": "कीमतें",
        "btn_ref": "रेफरल सिस्टम",
        "btn_promo": "प्रोमो कोड",
        "btn_lang": "भाषा बदलें",
        "btn_help": "सहायता",
        "btn_owner": "ओनर पैनल",
        "btn_back": "मुख्य मेनू",
        "join_title": "अनिवार्य सदस्यता",
        "join_desc": "बॉट का उपयोग करने के लिए पहले चैनल जॉइन करें।",
        "join_btn": "चैनल जॉइन करें",
        "verify_btn": "सत्यापित करें",
        "ask_target": "यूज़रनेम और फॉलोअर्स भेजें (जैसे: @nsjkdc 8436 या दो लाइनों में)।",
        "ask_followers": "फॉलोअर्स की संख्या लिखें (जैसे: 8436)।",
        "price_title": "कीमत विवरण",
        "pay_stars": "Telegram Stars से भुगतान",
        "pay_usdt": "USDT TRC20 भुगतान",
        "pay_binance": "Binance Pay भुगतान",
        "pay_shamcash": "ShamCash (ओनर से संपर्क)",
        "pay_free_ref": "मुफ्त ऑर्डर कन्फर्म करें (रेफरल रिवॉर्ड)",
        "cancel": "ऑर्डर रद्द करें",
        "ask_wallet": "सत्यापन के लिए अपना वॉलेट/अकाउंट विवरण और TxID भेजें।",
        "order_sent": "आपका ऑर्डर #{oid} समीक्षा के लिए भेज दिया गया है।",
        "no_orders": "अभी तक कोई ऑर्डर नहीं है।",
        "ref_title": "रेफरल सिस्टम",
        "ref_count": "कुल रेफरल",
        "ref_balance": "बोनस बैलेंस ($)",
        "ref_free_label": "मुफ्त बैन क्रेडिट (≤ 1,000 फॉलोअर्स)",
        "ref_link_label": "आपका रेफरल लिंक",
        "ref_bonus_note": "हर {req} रेफरल पर {max_f:,} फॉलोअर्स तक का 1 मुफ्त बैन + {pct}% बोनस पाएं।",
        "ban_msg": "लगभग एक मिनट पहले\nहमने हमारे सामुदायिक मानकों का उल्लंघन करने पर {target} हटा दिया है\n\nहमने अकाउंट की समीक्षा की और पाया कि यह मानकों के विरुद्ध है।\nहमने रिपोर्ट करने वाले की पहचान बताए बिना सूचना दे दी है।",
        "refunded_msg": "ऑर्डर #{oid} अस्वीकार कर दिया गया और रिफंड प्रक्रिया हुई ({note})।",
        "owner_locked": "यह बटन केवल ओनर्स के लिए लॉक है।",
        "banned_user": "आपका अकाउंट इस बॉट के उपयोग से प्रतिबंधित है।",
        "dup_order": "इस अकाउंट के लिए पहले से एक खुला ऑर्डर मौजूद है।",
        "maint_msg": "बॉट अभी मेंटेनेंस में है, कृपया बाद में प्रयास करें।",
    },
}
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev


def ce(k: str) -> str:
    return f'<tg-emoji emoji-id="{E[k]}">{F[k]}</tg-emoji>'


def esc(val: Any) -> str:
    return _html.escape(str(val), quote=True)


def btn(text: str, style: str = "primary", icon: str = "info", **kw) -> Dict[str, Any]:
    d = {"text": text, "style": style, "icon_custom_emoji_id": E[icon]}
    d.update(kw)
    return d


def api_call(method: str, params: Optional[Dict[str, Any]] = None, timeout: int = 12) -> Dict[str, Any]:
    data = json.dumps(params or {}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        API_URL + method,
        data=data,
        headers={"Content-Type": "application/json", "Connection": "close"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode("utf-8"))
        except Exception:
            return {"ok": False, "description": str(e)}
    except Exception as e:
        return {"ok": False, "description": str(e)}


def rich_html(html_text: str, media: Optional[List[Dict[str, Any]]] = None, rtl: bool = True) -> Dict[str, Any]:
    rm: Dict[str, Any] = {"html": html_text, "is_rtl": rtl}
    if media:
        rm["media"] = media
    return rm
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev


def send_rich(chat_id: Any, html_text: str, reply_markup: Optional[Dict[str, Any]] = None, rtl: bool = True, **kw) -> Dict[str, Any]:
    p: Dict[str, Any] = {"chat_id": chat_id, "rich_message": rich_html(html_text, rtl=rtl)}
    if reply_markup:
        p["reply_markup"] = reply_markup
    p.update(kw)
    res = api_call("sendRichMessage", p)
    if not res.get("ok") and "method not found" in str(res.get("description", "")).lower():
        fallback: Dict[str, Any] = {"chat_id": chat_id, "text": html_text, "parse_mode": "HTML"}
        if reply_markup:
            fallback["reply_markup"] = reply_markup
        return api_call("sendMessage", fallback)
    return res


def edit_rich(chat_id: Any, message_id: int, html_text: str, reply_markup: Optional[Dict[str, Any]] = None, rtl: bool = True, **kw) -> Dict[str, Any]:
    p: Dict[str, Any] = {"chat_id": chat_id, "message_id": message_id, "rich_message": rich_html(html_text, rtl=rtl)}
    if reply_markup:
        p["reply_markup"] = reply_markup
    p.update(kw)
    res = api_call("editMessageText", p)
    if not res.get("ok") and "rich_message" in str(res.get("description", "")).lower():
        fallback: Dict[str, Any] = {"chat_id": chat_id, "message_id": message_id, "text": html_text, "parse_mode": "HTML"}
        if reply_markup:
            fallback["reply_markup"] = reply_markup
        return api_call("editMessageText", fallback)
    return res
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev


def remove_reply_keyboard(chat_id: int) -> None:
    api_call("sendMessage", {"chat_id": chat_id, "text": ".", "reply_markup": {"remove_keyboard": True}, "disable_notification": True})


def register_commands() -> None:
    global BOT_USERNAME
    me = api_call("getMe", timeout=8)
    if me.get("ok"):
        BOT_USERNAME = me.get("result", {}).get("username", "")
    cmds = [
        {"command": "start", "description": "Start / البدء"},
        {"command": "ban", "description": "New ban order / طلب تبنيد"},
        {"command": "prices", "description": "Pricing / الأسعار"},
        {"command": "orders", "description": "My orders / طلباتي"},
        {"command": "ref", "description": "Referrals / الإحالات"},
        {"command": "promo", "description": "Promo code / كود خصم"},
        {"command": "lang", "description": "Change language / تغيير اللغة"},
        {"command": "help", "description": "Help / المساعدة"},
        {"command": "owner", "description": "Owner panel / لوحة المالك"},
    ]
    api_call("setMyCommands", {"commands": cmds})


def _connect_db() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH, timeout=30.0, check_same_thread=False)
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA synchronous=NORMAL;")
    con.execute("PRAGMA busy_timeout=30000;")
    return con


def _ensure_columns(cur: sqlite3.Cursor, table: str, columns: Dict[str, str]) -> None:
    cur.execute(f"PRAGMA table_info({table})")
    existing = {row[1] for row in cur.fetchall()}
    for col_name, col_def in columns.items():
        if col_name not in existing:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}")


def init_db() -> None:
    with DB_LOCK:
        con = _connect_db()
        cur = con.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                lang TEXT DEFAULT 'ar',
                lang_selected INTEGER DEFAULT 0,
                is_banned INTEGER DEFAULT 0,
                is_vip INTEGER DEFAULT 0,
                referred_by INTEGER DEFAULT 0,
                ref_count INTEGER DEFAULT 0,
                ref_bonus REAL DEFAULT 0.0,
                free_bans_used INTEGER DEFAULT 0,
                free_bans_extra INTEGER DEFAULT 0,
                promo_discount REAL DEFAULT 0.0,
                state TEXT DEFAULT '',
                temp_target TEXT DEFAULT '',
                temp_followers INTEGER DEFAULT 0,
                temp_price REAL DEFAULT 0,
                temp_stars INTEGER DEFAULT 0
            )
        """)
        _ensure_columns(cur, "users", {
            "lang": "TEXT DEFAULT 'ar'",
            "lang_selected": "INTEGER DEFAULT 0",
            "is_banned": "INTEGER DEFAULT 0",
            "is_vip": "INTEGER DEFAULT 0",
            "referred_by": "INTEGER DEFAULT 0",
            "ref_count": "INTEGER DEFAULT 0",
            "ref_bonus": "REAL DEFAULT 0.0",
            "free_bans_used": "INTEGER DEFAULT 0",
            "free_bans_extra": "INTEGER DEFAULT 0",
            "promo_discount": "REAL DEFAULT 0.0",
            "state": "TEXT DEFAULT ''",
            "temp_target": "TEXT DEFAULT ''",
            "temp_followers": "INTEGER DEFAULT 0",
            "temp_price": "REAL DEFAULT 0",
            "temp_stars": "INTEGER DEFAULT 0",
        })
        cur.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT DEFAULT '',
                target TEXT,
                followers INTEGER,
                price_usd REAL,
                stars INTEGER,
                pay_method TEXT,
                wallet_info TEXT DEFAULT '',
                tx_id TEXT DEFAULT '',
                status TEXT DEFAULT 'pending'
            )
        """)
        _ensure_columns(cur, "orders", {
            "username": "TEXT DEFAULT ''",
            "wallet_info": "TEXT DEFAULT ''",
            "tx_id": "TEXT DEFAULT ''",
        })
        cur.execute("""
            CREATE TABLE IF NOT EXISTS promos (
                code TEXT PRIMARY KEY,
                discount_pct REAL DEFAULT 10.0,
                uses_left INTEGER DEFAULT 50
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS bot_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                tier_small REAL DEFAULT 3.0,
                tier_mid REAL DEFAULT 6.0,
                tier_high REAL DEFAULT 12.0,
                per_1k_extra REAL DEFAULT 1.5,
                stars_per_usd REAL DEFAULT 50.0,
                vip_discount_pct REAL DEFAULT 20.0,
                publish_channel TEXT DEFAULT '',
                ref_required INTEGER DEFAULT 4,
                ref_max_followers INTEGER DEFAULT 1000,
                ref_bonus_pct REAL DEFAULT 5.0,
                maintenance_mode INTEGER DEFAULT 0
            )
        """)
        cur.execute("INSERT OR IGNORE INTO bot_settings (id) VALUES (1)")
        _ensure_columns(cur, "bot_settings", {
            "vip_discount_pct": "REAL DEFAULT 20.0",
            "publish_channel": "TEXT DEFAULT ''",
            "ref_required": "INTEGER DEFAULT 4",
            "ref_max_followers": "INTEGER DEFAULT 1000",
            "ref_bonus_pct": "REAL DEFAULT 5.0",
            "maintenance_mode": "INTEGER DEFAULT 0",
        })
        con.commit()
        con.close()
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev


def db_exec(query: str, args: tuple = (), fetchone: bool = False, fetchall: bool = False):
    with DB_LOCK:
        con = _connect_db()
        try:
            cur = con.cursor()
            cur.execute(query, args)
            out = None
            if fetchone:
                out = cur.fetchone()
            elif fetchall:
                out = cur.fetchall()
            last_id = cur.lastrowid
            con.commit()
            return out if (fetchone or fetchall) else last_id
        finally:
            con.close()


def get_settings() -> Tuple[float, float, float, float, float, float, str, int, int, float, int]:
    row = db_exec(
        "SELECT tier_small, tier_mid, tier_high, per_1k_extra, stars_per_usd, vip_discount_pct, publish_channel, ref_required, ref_max_followers, ref_bonus_pct, maintenance_mode FROM bot_settings WHERE id=1",
        fetchone=True,
    )
    return row or (3.0, 6.0, 12.0, 1.5, 50.0, 20.0, "", 4, 1000, 5.0, 0)


def calc_price(followers: int, is_vip: int = 0, promo_pct: float = 0.0) -> Tuple[float, int]:
    ts, tm, th, p1k, spu, vip_pct, _, _, _, _, _ = get_settings()
    if followers < 1000:
        usd = ts
    elif followers <= 6000:
        usd = tm
    elif followers <= 10000:
        usd = th
    else:
        usd = round(th + ((followers - 10000) / 1000.0) * p1k, 2)
    discount = max(vip_pct if is_vip else 0.0, promo_pct)
    if discount > 0:
        usd = round(max(0.5, usd * (1.0 - discount / 100.0)), 2)
    stars = max(1, int(round(usd * spu)))
    return usd, stars


def get_free_bans_available(ref_count: int, free_bans_used: int, free_bans_extra: int) -> int:
    _, _, _, _, _, _, _, ref_req, _, _, _ = get_settings()
    ref_req = max(1, int(ref_req or 4))
    earned = (ref_count or 0) // ref_req
    return max(0, earned + (free_bans_extra or 0) - (free_bans_used or 0))
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev


def rate_limited(user_id: int) -> bool:
    if user_id in ADMIN_IDS:
        return False
    now = time.time()
    with RATE_LOCK:
        last = USER_LAST_MSG.get(user_id, 0.0)
        if (now - last) < 0.15:
            return True
        USER_LAST_MSG[user_id] = now
        return False


def ensure_user(user_id: int) -> None:
    db_exec("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))


def apply_referral(user_id: int, referrer_id: int) -> None:
    if referrer_id <= 0 or referrer_id == user_id:
        return
    ensure_user(user_id)
    ensure_user(referrer_id)
    row = db_exec("SELECT referred_by FROM users WHERE user_id=?", (user_id,), fetchone=True)
    if row and (row[0] or 0) == 0:
        db_exec("UPDATE users SET referred_by=? WHERE user_id=?", (referrer_id, user_id))
        db_exec("UPDATE users SET ref_count = COALESCE(ref_count, 0) + 1 WHERE user_id=?", (referrer_id,))
        r_info = db_exec("SELECT ref_count, free_bans_used, free_bans_extra FROM users WHERE user_id=?", (referrer_id,), fetchone=True)
        if r_info:
            rc, fbu, fbe = r_info
            avail = get_free_bans_available(rc or 0, fbu or 0, fbe or 0)
            _, _, _, _, _, _, _, ref_req, ref_max_f, _, _ = get_settings()
            rem = ref_req - ((rc or 0) % ref_req) if ((rc or 0) % ref_req) != 0 else 0
            msg_note = f"🎉 لديك الآن <b>{avail}</b> طلب تبنيد مجاني (≤ {ref_max_f:,} متابع)!" if rem == 0 else f"باقي لك <b>{rem}</b> إحالات على التبنيد المجاني."
            EXECUTOR.submit(send_rich, referrer_id, f'<h2>{ce("link")} إحالة جديدة!</h2><p>سجّل مستخدم جديد عبر رابطك. الإجمالي: <b>{rc}</b></p><p>{msg_note}</p>')


def set_lang(user_id: int, lang: str) -> None:
    ensure_user(user_id)
    db_exec("UPDATE users SET lang=?, lang_selected=1 WHERE user_id=?", (lang, user_id))


def set_state(user_id: int, state: str, target: str = "", followers: int = 0, price: float = 0.0, stars: int = 0) -> None:
    ensure_user(user_id)
    db_exec(
        "UPDATE users SET state=?, temp_target=?, temp_followers=?, temp_price=?, temp_stars=? WHERE user_id=?",
        (state, target, followers, price, stars, user_id),
    )


def get_user(user_id: int):
    ensure_user(user_id)
    return db_exec(
        "SELECT lang, lang_selected, is_banned, is_vip, referred_by, ref_count, ref_bonus, free_bans_used, free_bans_extra, promo_discount, state, temp_target, temp_followers, temp_price, temp_stars FROM users WHERE user_id=?",
        (user_id,),
        fetchone=True,
    )


def parse_target_and_followers(raw: str) -> Tuple[Optional[str], Optional[int]]:
    cleaned = raw.strip()
    if not cleaned:
        return None, None
    m = re.search(r"((?:https?://\S+|@\w+))\s+([\d,]+)\s*$", cleaned, flags=re.MULTILINE)
    if m:
        return m.group(1).strip(), int(m.group(2).replace(",", ""))
    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]
    if len(lines) >= 2:
        digits = re.sub(r"[^\d]", "", lines[-1])
        if digits:
            return lines[0], int(digits)
    return None, None
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev


def check_user_join(user_id: int, force: bool = False) -> Tuple[bool, Optional[str]]:
    now = time.time()
    if not force:
        with JOIN_CACHE_LOCK:
            cached = JOIN_CACHE.get(user_id)
            if cached and (now - cached[0]) < 120:
                return cached[1], cached[2]
    valid_statuses = {"administrator", "creator", "member", "restricted"}
    for ch in CHANNELS:
        res = api_call("getChatMember", {"chat_id": f"@{ch}", "user_id": user_id}, timeout=5)
        status = res.get("result", {}).get("status") if res.get("ok") else None
        if status not in valid_statuses:
            with JOIN_CACHE_LOCK:
                JOIN_CACHE[user_id] = (now, False, ch)
            return False, ch
    with JOIN_CACHE_LOCK:
        JOIN_CACHE[user_id] = (now, True, None)
    return True, None


def kb_lang() -> Dict[str, Any]:
    return {
        "inline_keyboard": [
            [
                btn("العربية", style="success", icon="globe", callback_data="set_lang:ar"),
                btn("English", style="primary", icon="globe", callback_data="set_lang:en"),
                btn("हिन्दी", style="primary", icon="globe", callback_data="set_lang:hi"),
            ]
        ]
    }


def kb_join(channel: str, lang: str) -> Dict[str, Any]:
    t = I18N[lang]
    return {
        "inline_keyboard": [
            [
                btn(t["join_btn"], style="primary", icon="mega", url=f"https://t.me/{channel}"),
                btn(t["verify_btn"], style="success", icon="check", callback_data="checkjoin"),
            ]
        ]
    }
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev


def kb_main(lang: str, user_id: int) -> Dict[str, Any]:
    t = I18N[lang]
    rows = [
        [btn(t["btn_new"], style="success", icon="flame", callback_data="new_order")],
        [
            btn(t["btn_orders"], style="primary", icon="chart", callback_data="my_orders"),
            btn(t["btn_prices"], style="primary", icon="dollar", callback_data="prices"),
        ],
        [
            btn(t["btn_ref"], style="success", icon="link", callback_data="my_ref"),
            btn(t["btn_promo"], style="primary", icon="bolt", callback_data="use_promo"),
        ],
        [
            btn(t["btn_lang"], style="primary", icon="globe", callback_data="choose_lang"),
            btn(t["btn_help"], style="primary", icon="info", callback_data="show_help"),
        ],
    ]
    if user_id in ADMIN_IDS:
        rows.append([btn(t["btn_owner"], style="danger", icon="lock", callback_data="owner_panel")])
    return {"inline_keyboard": rows}


def kb_payment(usd: float, stars: int, lang: str, can_free_ref: bool = False) -> Dict[str, Any]:
    t = I18N[lang]
    rows = []
    if can_free_ref:
        rows.append([btn(t["pay_free_ref"], style="success", icon="party", callback_data="pay_free_ref")])
    rows.extend([
        [btn(f'{t["pay_stars"]} ({stars})', style="success", icon="star", callback_data="pay_stars")],
        [btn(f'{t["pay_usdt"]} (${usd:.2f})', style="primary", icon="crypto", callback_data="pay_usdt")],
        [btn(f'{t["pay_binance"]} (${usd:.2f})', style="primary", icon="dollar", callback_data="pay_binance")],
        [btn(t["pay_shamcash"], style="primary", icon="chat", url=f'https://t.me/{OWNER_CREDIT.lstrip("@")}')],
        [btn(t["cancel"], style="danger", icon="cross", callback_data="back_home")],
    ])
    return {"inline_keyboard": rows}


def kb_back(lang: str) -> Dict[str, Any]:
    return {"inline_keyboard": [[btn(I18N[lang]["btn_back"], style="primary", icon="home", callback_data="back_home")]]}
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev


def kb_owner_panel() -> Dict[str, Any]:
    _, _, _, _, _, _, _, _, _, _, maint = get_settings()
    maint_txt = "إيقاف الصيانة ✅" if maint else "تفعيل الصيانة 🛠"
    return {
        "inline_keyboard": [
            [btn("الطلبات المعلقة", style="primary", icon="bell", callback_data="owner_orders")],
            [
                btn("إذاعة جماعية", style="success", icon="mega", callback_data="owner_broadcast"),
                btn("الإحصائيات", style="primary", icon="chart", callback_data="owner_stats"),
            ],
            [
                btn("حظر / فك حظر", style="danger", icon="ban", callback_data="owner_ban_ask"),
                btn("منح / إزالة VIP", style="success", icon="crown", callback_data="owner_vip_ask"),
            ],
            [
                btn("منح تبنيد مجاني", style="success", icon="party", callback_data="owner_gift_free"),
                btn("بحث عن مستخدم", style="primary", icon="search", callback_data="owner_find_user"),
            ],
            [
                btn("إعدادات الإحالة", style="primary", icon="link", callback_data="owner_ref_cfg"),
                btn("أكواد الخصم", style="primary", icon="bolt", callback_data="owner_promos"),
            ],
            [
                btn("تعيين قناة النشر", style="primary", icon="pin", callback_data="owner_pub_ask"),
                btn("تعديل الأسعار", style="success", icon="gear", callback_data="owner_prices"),
            ],
            [
                btn(maint_txt, style="danger" if maint else "primary", icon="shield", callback_data="owner_toggle_maint"),
                btn("العودة للقائمة", style="primary", icon="home", callback_data="back_home"),
            ],
        ]
    }


def kb_owner_prices() -> Dict[str, Any]:
    return {
        "inline_keyboard": [
            [btn("سعر < 1,000 متابع", style="primary", icon="edit", callback_data="set_price:tier_small")],
            [btn("سعر 1,000 - 6,000 متابع", style="success", icon="edit", callback_data="set_price:tier_mid")],
            [btn("سعر 6,001 - 10,000 متابع", style="primary", icon="edit", callback_data="set_price:tier_high")],
            [btn("سعر لكل 1,000 إضافي", style="primary", icon="edit", callback_data="set_price:per_1k_extra")],
            [btn("سعر النجمة (نجمة لكل 1$)", style="success", icon="star", callback_data="set_price:stars_per_usd")],
            [btn("خصم VIP (%)", style="success", icon="crown", callback_data="set_price:vip_discount_pct")],
            [btn("رجوع للوحة المالك", style="danger", icon="lock", callback_data="owner_panel")],
        ]
    }


def kb_owner_ref_cfg() -> Dict[str, Any]:
    return {
        "inline_keyboard": [
            [btn("عدد الإحالات المطلوبة", style="primary", icon="link", callback_data="set_price:ref_required")],
            [btn("أقصى متابعين للمجاني", style="success", icon="chart", callback_data="set_price:ref_max_followers")],
            [btn("نسبة مكافأة الإحالة (%)", style="primary", icon="dollar", callback_data="set_price:ref_bonus_pct")],
            [btn("رجوع للوحة المالك", style="danger", icon="lock", callback_data="owner_panel")],
        ]
    }


def kb_admin_order(order_id: int, ouid: int) -> Dict[str, Any]:
    return {
        "inline_keyboard": [
            [
                btn("قبول ونشر بالقناة", style="success", icon="check", callback_data=f"adm_ok:{order_id}"),
                btn("رفض واسترجاع", style="danger", icon="cross", callback_data=f"adm_no:{order_id}"),
            ],
            [btn("تواصل مع الطالب", style="primary", icon="chat", url=f"tg://user?id={ouid}")],
        ]
    }
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev


def html_join(channel: str, lang: str) -> str:
    t = I18N[lang]
    return (
        f'<h2>{ce("lock")} {esc(t["join_title"])}</h2>'
        f'<p>{esc(t["join_desc"])}</p>'
        f'<blockquote>@{esc(channel)}</blockquote>'
        f'<p>Credits: <b>{esc(OWNER_CREDIT)}</b></p>'
    )


def html_home(lang: str, is_vip: int = 0) -> str:
    t = I18N[lang]
    vip_badge = f'<p>{ce("crown")} <b>VIP</b></p>' if is_vip else ""
    return (
        f'<h2>{ce("crown")} {esc(t["home_title"])}</h2>'
        f'{vip_badge}'
        f'<p>{esc(t["home_desc"])}</p>'
        f'<hr/>'
        f'<p>{ce("shield")} {esc(t["refund_note"])}</p>'
        f'<p>Credits: <b>{esc(OWNER_CREDIT)}</b></p>'
    )


def html_prices() -> str:
    ts, tm, th, p1k, spu, vip_pct, pub_ch, ref_req, ref_max_f, ref_pct, _ = get_settings()
    return (
        f'<h2>{ce("dollar")} الأسعار / Pricing / कीमतें</h2>'
        f'<table>'
        f'<tr><th>Followers</th><th>USD</th><th>Stars (~)</th></tr>'
        f'<tr><td>&lt; 1,000</td><td>${ts:.2f}</td><td>{int(round(ts * spu))}</td></tr>'
        f'<tr><td>1,000 - 6,000</td><td>${tm:.2f}</td><td>{int(round(tm * spu))}</td></tr>'
        f'<tr><td>6,001 - 10,000</td><td>${th:.2f}</td><td>{int(round(th * spu))}</td></tr>'
        f'<tr><td>&gt; 10,000 (+1k)</td><td>+${p1k:.2f}</td><td>{int(round(p1k * spu))}</td></tr>'
        f'</table>'
        f'<p>VIP Discount: <b>{vip_pct:.0f}%</b> | Ref Reward: <b>{ref_req} refs = free ≤{ref_max_f:,}</b> | Channel: <code>{esc(pub_ch or "none")}</code></p>'
    )


def html_referral(user_id: int, ref_count: int, ref_bonus: float, free_used: int, free_extra: int, lang: str) -> str:
    t = I18N[lang]
    _, _, _, _, _, _, _, ref_req, ref_max_f, ref_pct, _ = get_settings()
    uname = BOT_USERNAME or "bot"
    link = f"https://t.me/{uname}?start=ref_{user_id}"
    avail = get_free_bans_available(ref_count, free_used, free_extra)
    return (
        f'<h2>{ce("link")} {esc(t["ref_title"])}</h2>'
        f'<ul>'
        f'<li><p><b>{esc(t["ref_count"])}:</b> {ref_count}</p></li>'
        f'<li><p><b>{esc(t["ref_free_label"])}:</b> {avail}</p></li>'
        f'<li><p><b>{esc(t["ref_balance"])}:</b> ${ref_bonus:.2f}</p></li>'
        f'</ul>'
        f'<blockquote><code>{esc(link)}</code></blockquote>'
        f'<p>{esc(t["ref_bonus_note"].format(req=ref_req, max_f=ref_max_f, pct=ref_pct))}</p>'
    )
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev


def notify_admins_order(order_id: int, user_id: int, username: str, target: str, followers: int, usd: float, stars: int, method: str, wallet_info: str) -> None:
    ref_row = db_exec("SELECT referred_by, is_vip FROM users WHERE user_id=?", (user_id,), fetchone=True)
    ref_by = ref_row[0] if ref_row else 0
    is_vip = "VIP" if (ref_row and ref_row[1]) else "Normal"
    stars_note = f" (Stars Owner: {STARS_OWNER_ID} / {OWNER_CREDIT})" if method == "Stars" else ""
    text = (
        f'<h2>{ce("bell")} طلب جديد رقم #{order_id}</h2>'
        f'<ul>'
        f'<li><p><b>المستخدم:</b> @{esc(username or "none")} | <code>{user_id}</code> ({is_vip})</p></li>'
        f'<li><p><b>المُحيل:</b> <code>{ref_by or "none"}</code></p></li>'
        f'<li><p><b>الحساب:</b> <code>{esc(target)}</code> ({followers:,})</p></li>'
        f'<li><p><b>السعر:</b> ${usd:.2f} ({stars} نجمة){esc(stars_note)}</p></li>'
        f'<li><p><b>طريقة الدفع:</b> {esc(method)}</p></li>'
        f'<li><p><b>معلومات المحفظة:</b> <code>{esc(wallet_info or "Stars Invoice")}</code></p></li>'
        f'</ul>'
        f'<p>Credits: <b>{esc(OWNER_CREDIT)}</b></p>'
    )
    for aid in ADMIN_IDS:
        EXECUTOR.submit(send_rich, aid, text, kb_admin_order(order_id, user_id))


def publish_approved_order(order_id: int, target: str, followers: int, method: str) -> None:
    _, _, _, _, _, _, pub_ch, _, _, _, _ = get_settings()
    if not pub_ch:
        return
    ch_id = pub_ch if pub_ch.startswith("@") or pub_ch.startswith("-") else f"@{pub_ch}"
    txt = (
        f'<h2>{ce("check")} تم قبول وتنفيذ الطلب #{order_id}</h2>'
        f'<ul>'
        f'<li><p><b>الحساب:</b> <code>{esc(target)}</code></p></li>'
        f'<li><p><b>المتابعين:</b> {followers:,}</p></li>'
        f'<li><p><b>طريقة الدفع:</b> {esc(method)}</p></li>'
        f'</ul>'
        f'<p>Credits: <b>{esc(OWNER_CREDIT)}</b></p>'
    )
    EXECUTOR.submit(send_rich, ch_id, txt)
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev


def show_pricing_screen(chat_id: int, user_id: int, lang: str, target: str, followers: int, is_vip: int, promo_pct: float, ref_count: int, free_used: int, free_extra: int) -> None:
    t = I18N[lang]
    dup = db_exec("SELECT id FROM orders WHERE target=? AND status IN ('pending','paid','await_pay')", (target,), fetchone=True)
    if dup and user_id not in ADMIN_IDS:
        send_rich(chat_id, f'<p>{ce("warn")} {esc(t["dup_order"])}</p>', reply_markup=kb_back(lang), rtl=(lang == "ar"))
        return
    _, _, _, _, _, _, _, _, ref_max_f, _, _ = get_settings()
    avail_free = get_free_bans_available(ref_count, free_used, free_extra)
    can_free = (avail_free > 0 and followers <= ref_max_f)
    usd, stars = calc_price(followers, is_vip=is_vip, promo_pct=promo_pct)
    set_state(user_id, "await_payment", target=target, followers=followers, price=usd, stars=stars)
    free_note = f'<li><p>{ce("party")} <b>متاح لك استخدام مكافأة الإحالة المجانية لهذا الطلب!</b></p></li>' if can_free else ""
    send_rich(
        chat_id,
        f'<h2>{ce("chart")} {esc(t["price_title"])}</h2>'
        f'<ul>'
        f'<li><p><code>{esc(target)}</code> — <b>{followers:,}</b></p></li>'
        f'<li><p><mark>${usd:.2f}</mark> | <b>{stars}</b></p></li>'
        f'{free_note}'
        f'</ul>',
        reply_markup=kb_payment(usd, stars, lang, can_free_ref=can_free),
        rtl=(lang == "ar"),
    )


def format_ban_notice(target: str, lang: str) -> str:
    tpl = I18N.get(lang, I18N["ar"])["ban_msg"]
    body = tpl.format(target=esc(target))
    paragraphs = "".join(f"<p>{line}</p>" for line in body.splitlines() if line.strip())
    return f'<h2>{ce("ban")} Instagram</h2>{paragraphs}'


def send_my_orders(chat_id: int, user_id: int, lang: str) -> None:
    rows = db_exec("SELECT id, target, price_usd, status FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 10", (user_id,), fetchall=True)
    if not rows:
        send_rich(chat_id, f'<p>{esc(I18N[lang]["no_orders"])}</p>', reply_markup=kb_back(lang), rtl=(lang == "ar"))
        return
    items = "".join(f'<li><p><b>#{r[0]}</b> <code>{esc(r[1])}</code> ${r[2]:.2f} <i>{esc(r[3])}</i></p></li>' for r in rows)
    send_rich(chat_id, f'<ul>{items}</ul>', reply_markup=kb_back(lang), rtl=(lang == "ar"))
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev


def handle_message(msg: Dict[str, Any]) -> None:
    chat_id = msg["chat"]["id"]
    frm = msg.get("from", {})
    user_id = frm.get("id", chat_id)
    username = frm.get("username", "")
    text = msg.get("text", "").strip()
    if rate_limited(user_id):
        return
    lang, lang_selected, is_banned, is_vip, referred_by, ref_count, ref_bonus, free_used, free_extra, promo_discount, state, temp_target, temp_followers, temp_price, temp_stars = get_user(user_id)
    if lang not in I18N:
        lang = "ar"
    if is_banned and user_id not in ADMIN_IDS:
        send_rich(chat_id, f'<p>{ce("ban")} {esc(I18N[lang]["banned_user"])}</p>', rtl=(lang == "ar"))
        return
    _, _, _, _, _, _, _, _, _, _, maint = get_settings()
    if maint and user_id not in ADMIN_IDS:
        send_rich(chat_id, f'<p>{ce("warn")} {esc(I18N[lang]["maint_msg"])}</p>', rtl=(lang == "ar"))
        return

    if "successful_payment" in msg:
        sp = msg["successful_payment"]
        payload = sp.get("invoice_payload", "")
        charge_id = sp.get("telegram_payment_charge_id", "")
        if payload.startswith("order:"):
            order_id = int(payload.split(":")[1])
            db_exec("UPDATE orders SET tx_id=?, wallet_info=?, status='paid' WHERE id=?", (charge_id, f"StarsCharge:{charge_id}", order_id))
            row = db_exec("SELECT user_id, username, target, followers, price_usd, stars, pay_method, wallet_info FROM orders WHERE id=?", (order_id,), fetchone=True)
            if row:
                send_rich(chat_id, f'<h2>{ce("party")}</h2><p>{esc(I18N[lang]["order_sent"].format(oid=order_id))}</p>', reply_markup=kb_back(lang), rtl=(lang == "ar"))
                notify_admins_order(order_id, *row)
        return
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev

    if text.startswith("/start"):
        parts = text.split(maxsplit=1)
        if len(parts) == 2 and parts[1].startswith("ref_"):
            try:
                apply_referral(user_id, int(parts[1].replace("ref_", "", 1)))
            except ValueError:
                pass
        remove_reply_keyboard(chat_id)

    joined, ch = check_user_join(user_id)
    if not joined:
        send_rich(chat_id, html_join(ch, lang), reply_markup=kb_join(ch, lang), rtl=(lang == "ar"))
        return

    if text.startswith("/start"):
        set_state(user_id, "")
        if not lang_selected:
            send_rich(chat_id, f'<h2>{ce("globe")} اختر اللغة / Language / भाषा</h2>', reply_markup=kb_lang())
        else:
            send_rich(chat_id, html_home(lang, is_vip), reply_markup=kb_main(lang, user_id), rtl=(lang == "ar"))
        return
    if text == "/lang":
        send_rich(chat_id, f'<h2>{ce("globe")} اختر اللغة / Language / भाषा</h2>', reply_markup=kb_lang())
        return
    if text == "/ref":
        send_rich(chat_id, html_referral(user_id, ref_count or 0, ref_bonus or 0.0, free_used or 0, free_extra or 0, lang), reply_markup=kb_back(lang), rtl=(lang == "ar"))
        return
    if text == "/promo":
        set_state(user_id, "await_promo")
        send_rich(chat_id, f'<p>{ce("bolt")} أرسل كود الخصم.</p>', reply_markup=kb_back(lang))
        return
    if text == "/help":
        send_rich(chat_id, f'<h2>{ce("info")}</h2><p>{esc(I18N[lang]["help_text"])}</p>', reply_markup=kb_main(lang, user_id), rtl=(lang == "ar"))
        return
    if text == "/prices":
        send_rich(chat_id, html_prices(), reply_markup=kb_back(lang))
        return
    if text == "/orders":
        send_my_orders(chat_id, user_id, lang)
        return
    if text == "/ban":
        set_state(user_id, "await_target")
        send_rich(chat_id, f'<h2>{ce("edit")}</h2><p>{esc(I18N[lang]["ask_target"])}</p>', reply_markup=kb_back(lang), rtl=(lang == "ar"))
        return
    if text == "/owner":
        if user_id not in ADMIN_IDS:
            send_rich(chat_id, f'<p>{ce("lock")} {esc(I18N[lang]["owner_locked"])}</p>', reply_markup=kb_main(lang, user_id), rtl=(lang == "ar"))
            return
        send_rich(chat_id, f'<h2>{ce("lock")} لوحة المالك</h2><p>تحكم كامل بالبوت.</p>', reply_markup=kb_owner_panel())
        return
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev

    if user_id in ADMIN_IDS:
        if state.startswith("owner_set_price:"):
            col = state.split(":", 1)[1]
            try:
                val = int(float(text.replace(",", "."))) if col in ("ref_required", "ref_max_followers") else float(text.replace(",", "."))
                if val <= 0:
                    raise ValueError()
                db_exec(f"UPDATE bot_settings SET {col}=? WHERE id=1", (val,))
                set_state(user_id, "")
                send_rich(chat_id, f'<p>{ce("check")} تم تحديث <code>{esc(col)}</code> إلى <b>{val}</b>.</p>', reply_markup=kb_owner_panel())
            except Exception:
                send_rich(chat_id, f'<p>{ce("warn")} أرسل رقماً صحيحاً أكبر من صفر.</p>', reply_markup=kb_owner_panel())
            return
        if state == "owner_broadcast":
            set_state(user_id, "")
            uids = db_exec("SELECT user_id FROM users WHERE is_banned=0", fetchall=True) or []
            sent = 0
            for (u,) in uids:
                EXECUTOR.submit(send_rich, u, f'<h2>{ce("mega")} إشعار عام</h2><p>{esc(text)}</p>')
                sent += 1
            send_rich(chat_id, f'<p>{ce("check")} تم إطلاق الإذاعة إلى <b>{sent}</b> مستخدم.</p>', reply_markup=kb_owner_panel())
            return
        if state == "owner_ban_toggle":
            set_state(user_id, "")
            try:
                tid = int(re.sub(r"[^\d]", "", text))
                ensure_user(tid)
                cur_b = db_exec("SELECT is_banned FROM users WHERE user_id=?", (tid,), fetchone=True)[0]
                nb = 0 if cur_b else 1
                db_exec("UPDATE users SET is_banned=? WHERE user_id=?", (nb, tid))
                send_rich(chat_id, f'<p>{ce("check")} حالة الحظر لـ <code>{tid}</code>: <b>{"محظور" if nb else "مفكوك"}</b>.</p>', reply_markup=kb_owner_panel())
            except Exception:
                send_rich(chat_id, f'<p>{ce("warn")} آيدي غير صحيح.</p>', reply_markup=kb_owner_panel())
            return
        if state == "owner_vip_toggle":
            set_state(user_id, "")
            try:
                tid = int(re.sub(r"[^\d]", "", text))
                ensure_user(tid)
                cur_v = db_exec("SELECT is_vip FROM users WHERE user_id=?", (tid,), fetchone=True)[0]
                nv = 0 if cur_v else 1
                db_exec("UPDATE users SET is_vip=? WHERE user_id=?", (nv, tid))
                send_rich(chat_id, f'<p>{ce("crown")} حالة VIP لـ <code>{tid}</code>: <b>{"مفعل" if nv else "ملغى"}</b>.</p>', reply_markup=kb_owner_panel())
            except Exception:
                send_rich(chat_id, f'<p>{ce("warn")} آيدي غير صحيح.</p>', reply_markup=kb_owner_panel())
            return
        if state == "owner_gift_free":
            set_state(user_id, "")
            try:
                parts = text.split()
                tid = int(re.sub(r"[^\d]", "", parts[0]))
                amt = int(parts[1]) if len(parts) >= 2 else 1
                ensure_user(tid)
                db_exec("UPDATE users SET free_bans_extra = COALESCE(free_bans_extra, 0) + ? WHERE user_id=?", (amt, tid))
                send_rich(chat_id, f'<p>{ce("party")} تم منح <b>{amt}</b> تبنيد مجاني لـ <code>{tid}</code>.</p>', reply_markup=kb_owner_panel())
            except Exception:
                send_rich(chat_id, f'<p>{ce("warn")} الصيغة: <code>USER_ID 1</code></p>', reply_markup=kb_owner_panel())
            return
        if state == "owner_find_user":
            set_state(user_id, "")
            try:
                tid = int(re.sub(r"[^\d]", "", text))
                r = db_exec("SELECT is_banned, is_vip, ref_count, ref_bonus, free_bans_used, free_bans_extra FROM users WHERE user_id=?", (tid,), fetchone=True)
                if not r:
                    send_rich(chat_id, f'<p>{ce("warn")} المستخدم غير مسجل.</p>', reply_markup=kb_owner_panel())
                else:
                    avail = get_free_bans_available(r[2] or 0, r[4] or 0, r[5] or 0)
                    send_rich(chat_id, f'<h2>{ce("search")} مستخدم <code>{tid}</code></h2><ul><li><p>محظور: <b>{bool(r[0])}</b> | VIP: <b>{bool(r[1])}</b></p></li><li><p>الإحالات: <b>{r[2]}</b> | رصيد: <b>${r[3]:.2f}</b> | مجاني متاح: <b>{avail}</b></p></li></ul>', reply_markup=kb_owner_panel())
            except Exception:
                send_rich(chat_id, f'<p>{ce("warn")} آيدي غير صحيح.</p>', reply_markup=kb_owner_panel())
            return
        if state == "owner_pub_channel":
            set_state(user_id, "")
            ch_clean = text.lstrip("@").strip()
            db_exec("UPDATE bot_settings SET publish_channel=? WHERE id=1", (ch_clean,))
            send_rich(chat_id, f'<p>{ce("pin")} تم تعيين قناة النشر: <code>@{esc(ch_clean)}</code> (تأكد من رفع البوت مشرفاً).</p>', reply_markup=kb_owner_panel())
            return
        if state == "owner_add_promo":
            set_state(user_id, "")
            parts = text.split()
            if len(parts) >= 2:
                code = parts[0].upper()
                pct = float(parts[1])
                uses = int(parts[2]) if len(parts) >= 3 else 50
                db_exec("INSERT OR REPLACE INTO promos (code, discount_pct, uses_left) VALUES (?, ?, ?)", (code, pct, uses))
                send_rich(chat_id, f'<p>{ce("check")} تم حفظ الكود <code>{esc(code)}</code> ({pct}%).</p>', reply_markup=kb_owner_panel())
            else:
                send_rich(chat_id, f'<p>{ce("warn")} الصيغة: <code>CODE 15 50</code></p>', reply_markup=kb_owner_panel())
            return
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev

    if state == "await_promo":
        set_state(user_id, "")
        code = text.upper()
        row = db_exec("SELECT discount_pct, uses_left FROM promos WHERE code=?", (code,), fetchone=True)
        if row and row[1] > 0:
            db_exec("UPDATE users SET promo_discount=? WHERE user_id=?", (row[0], user_id))
            db_exec("UPDATE promos SET uses_left = uses_left - 1 WHERE code=?", (code,))
            send_rich(chat_id, f'<p>{ce("party")} تم تفعيل خصم <b>{row[0]}%</b>.</p>', reply_markup=kb_back(lang))
        else:
            send_rich(chat_id, f'<p>{ce("cross")} كود غير صالح أو منتهي.</p>', reply_markup=kb_back(lang))
        return

    if state == "await_target":
        parsed_target, parsed_followers = parse_target_and_followers(text)
        if parsed_target and parsed_followers is not None:
            show_pricing_screen(chat_id, user_id, lang, parsed_target, parsed_followers, is_vip, promo_discount, ref_count or 0, free_used or 0, free_extra or 0)
            return
        set_state(user_id, "await_followers", target=text)
        send_rich(chat_id, f'<p>{ce("search")} {esc(I18N[lang]["ask_followers"])}</p>', reply_markup=kb_back(lang), rtl=(lang == "ar"))
        return

    if state == "await_followers":
        digits = re.sub(r"[^\d]", "", text)
        if not digits:
            send_rich(chat_id, f'<p>{ce("warn")} {esc(I18N[lang]["ask_followers"])}</p>', reply_markup=kb_back(lang), rtl=(lang == "ar"))
            return
        show_pricing_screen(chat_id, user_id, lang, temp_target, int(digits), is_vip, promo_discount, ref_count or 0, free_used or 0, free_extra or 0)
        return

    if state.startswith("await_wallet:"):
        method = state.split(":", 1)[1]
        if not text:
            send_rich(chat_id, f'<p>{ce("warn")} {esc(I18N[lang]["ask_wallet"])}</p>', reply_markup=kb_back(lang), rtl=(lang == "ar"))
            return
        order_id = db_exec(
            "INSERT INTO orders (user_id, username, target, followers, price_usd, stars, pay_method, wallet_info, tx_id, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')",
            (user_id, username, temp_target, temp_followers, temp_price, temp_stars, method, text, text),
        )
        set_state(user_id, "")
        send_rich(chat_id, f'<h2>{ce("check")}</h2><p>{esc(I18N[lang]["order_sent"].format(oid=order_id))}</p>', reply_markup=kb_back(lang), rtl=(lang == "ar"))
        notify_admins_order(order_id, user_id, username, temp_target, temp_followers, temp_price, temp_stars, method, text)
        return

    send_rich(chat_id, html_home(lang, is_vip), reply_markup=kb_main(lang, user_id), rtl=(lang == "ar"))
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev


def handle_callback(cq: Dict[str, Any]) -> None:
    cq_id = cq["id"]
    data = cq.get("data", "")
    frm = cq.get("from", {})
    user_id = frm.get("id")
    msg = cq.get("message", {})
    chat_id = msg.get("chat", {}).get("id")
    msg_id = msg.get("message_id")
    lang, lang_selected, is_banned, is_vip, referred_by, ref_count, ref_bonus, free_used, free_extra, promo_discount, state, temp_target, temp_followers, temp_price, temp_stars = get_user(user_id)
    if lang not in I18N:
        lang = "ar"
    if is_banned and user_id not in ADMIN_IDS:
        api_call("answerCallbackQuery", {"callback_query_id": cq_id, "text": I18N[lang]["banned_user"], "show_alert": True})
        return

    if data.startswith("set_lang:"):
        new_lang = data.split(":", 1)[1]
        if new_lang in I18N:
            set_lang(user_id, new_lang)
            lang = new_lang
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        remove_reply_keyboard(chat_id)
        edit_rich(chat_id, msg_id, html_home(lang, is_vip), reply_markup=kb_main(lang, user_id), rtl=(lang == "ar"))
        return
    if data == "choose_lang":
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<h2>{ce("globe")} اختر اللغة / Language / भाषा</h2>', reply_markup=kb_lang())
        return
    if data == "use_promo":
        set_state(user_id, "await_promo")
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<p>{ce("bolt")} أرسل كود الخصم.</p>', reply_markup=kb_back(lang))
        return
    if data == "my_ref":
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, html_referral(user_id, ref_count or 0, ref_bonus or 0.0, free_used or 0, free_extra or 0, lang), reply_markup=kb_back(lang), rtl=(lang == "ar"))
        return
    if data == "show_help":
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<h2>{ce("info")}</h2><p>{esc(I18N[lang]["help_text"])}</p>', reply_markup=kb_main(lang, user_id), rtl=(lang == "ar"))
        return
    if data == "checkjoin":
        joined, ch = check_user_join(user_id, force=True)
        if not joined:
            api_call("answerCallbackQuery", {"callback_query_id": cq_id, "text": I18N[lang]["join_desc"], "show_alert": True})
            edit_rich(chat_id, msg_id, html_join(ch, lang), reply_markup=kb_join(ch, lang), rtl=(lang == "ar"))
            return
        api_call("answerCallbackQuery", {"callback_query_id": cq_id, "text": "OK", "show_alert": False})
        edit_rich(chat_id, msg_id, f'<h2>{ce("globe")} اختر اللغة / Language / भाषा</h2>' if not lang_selected else html_home(lang, is_vip), reply_markup=kb_lang() if not lang_selected else kb_main(lang, user_id), rtl=(lang == "ar"))
        return
    if data == "back_home":
        set_state(user_id, "")
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, html_home(lang, is_vip), reply_markup=kb_main(lang, user_id), rtl=(lang == "ar"))
        return
    if data == "prices":
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, html_prices(), reply_markup=kb_back(lang))
        return
    if data == "new_order":
        set_state(user_id, "await_target")
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<h2>{ce("edit")}</h2><p>{esc(I18N[lang]["ask_target"])}</p>', reply_markup=kb_back(lang), rtl=(lang == "ar"))
        return
    if data == "my_orders":
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        rows = db_exec("SELECT id, target, price_usd, status FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 10", (user_id,), fetchall=True)
        if not rows:
            edit_rich(chat_id, msg_id, f'<p>{esc(I18N[lang]["no_orders"])}</p>', reply_markup=kb_back(lang), rtl=(lang == "ar"))
            return
        items = "".join(f'<li><p><b>#{r[0]}</b> <code>{esc(r[1])}</code> ${r[2]:.2f} <i>{esc(r[3])}</i></p></li>' for r in rows)
        edit_rich(chat_id, msg_id, f'<ul>{items}</ul>', reply_markup=kb_back(lang), rtl=(lang == "ar"))
        return
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev

    if data == "pay_free_ref":
        _, _, _, _, _, _, _, _, ref_max_f, _, _ = get_settings()
        avail = get_free_bans_available(ref_count or 0, free_used or 0, free_extra or 0)
        if avail <= 0 or temp_followers > ref_max_f:
            api_call("answerCallbackQuery", {"callback_query_id": cq_id, "text": "غير متاح لهذا الطلب.", "show_alert": True})
            return
        db_exec("UPDATE users SET free_bans_used = COALESCE(free_bans_used, 0) + 1 WHERE user_id=?", (user_id,))
        order_id = db_exec(
            "INSERT INTO orders (user_id, username, target, followers, price_usd, stars, pay_method, wallet_info, tx_id, status) VALUES (?, ?, ?, ?, 0, 0, 'FREE_REF', 'ReferralReward', 'FREE_REF', 'pending')",
            (user_id, frm.get("username", ""), temp_target, temp_followers),
        )
        set_state(user_id, "")
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<h2>{ce("party")}</h2><p>{esc(I18N[lang]["order_sent"].format(oid=order_id))}</p>', reply_markup=kb_back(lang), rtl=(lang == "ar"))
        notify_admins_order(order_id, user_id, frm.get("username", ""), temp_target, temp_followers, 0.0, 0, "FREE_REF", "ReferralReward")
        return

    if data == "pay_stars":
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        order_id = db_exec(
            "INSERT INTO orders (user_id, username, target, followers, price_usd, stars, pay_method, wallet_info, tx_id, status) VALUES (?, ?, ?, ?, ?, ?, 'Stars_DM', ?, 'DM_OWNER', 'pending')",
            (user_id, frm.get("username", ""), temp_target, temp_followers, temp_price, temp_stars, f"Direct DM to {OWNER_CREDIT} ({STARS_OWNER_ID})"),
        )
        set_state(user_id, "")
        owner_uname = OWNER_CREDIT.lstrip("@")
        dm_msgs = {
            "ar": (
                f'<h2>{ce("star")} الدفع بنجوم تليجرام (خاص)</h2>'
                f'<ul>'
                f'<li><p><b>رقم الطلب:</b> #{order_id}</p></li>'
                f'<li><p><b>الحساب:</b> <code>{esc(temp_target)}</code> ({temp_followers:,})</p></li>'
                f'<li><p><b>المبلغ:</b> <b>{int(temp_stars)} نجمة</b> (${temp_price:.2f})</p></li>'
                f'<li><p><b>الحساب المستلم:</b> {esc(OWNER_CREDIT)} | <code>{STARS_OWNER_ID}</code></p></li>'
                f'</ul>'
                f'<p>اضغط على الزر بالأسفل للتحويل إلى الحساب الشخصي وإتمام الدفع بالنجوم.</p>'
            ),
            "en": (
                f'<h2>{ce("star")} Pay with Telegram Stars (Direct)</h2>'
                f'<ul>'
                f'<li><p><b>Order ID:</b> #{order_id}</p></li>'
                f'<li><p><b>Target:</b> <code>{esc(temp_target)}</code> ({temp_followers:,})</p></li>'
                f'<li><p><b>Amount:</b> <b>{int(temp_stars)} Stars</b> (${temp_price:.2f})</p></li>'
                f'<li><p><b>Receiver:</b> {esc(OWNER_CREDIT)} | <code>{STARS_OWNER_ID}</code></p></li>'
                f'</ul>'
                f'<p>Tap the button below to open the owner profile and complete your Stars payment.</p>'
            ),
            "hi": (
                f'<h2>{ce("star")} Telegram Stars भुगतान (डायरेक्ट)</h2>'
                f'<ul>'
                f'<li><p><b>ऑर्डर नंबर:</b> #{order_id}</p></li>'
                f'<li><p><b>अकाउंट:</b> <code>{esc(temp_target)}</code> ({temp_followers:,})</p></li>'
                f'<li><p><b>राशि:</b> <b>{int(temp_stars)} Stars</b> (${temp_price:.2f})</p></li>'
                f'<li><p><b>ओनर:</b> {esc(OWNER_CREDIT)} | <code>{STARS_OWNER_ID}</code></p></li>'
                f'</ul>'
                f'<p>स्टार्स से भुगतान पूरा करने के लिए नीचे दिए गए बटन से ओनर की प्रोफ़ाइल खोलें।</p>'
            ),
        }
        stars_btn_labels = {
            "ar": f"فتح حساب المالك {OWNER_CREDIT}",
            "en": f"Open Owner Profile {OWNER_CREDIT}",
            "hi": f"ओनर प्रोफ़ाइल खोलें {OWNER_CREDIT}",
        }
        stars_id_labels = {
            "ar": f"فتح بالآيدي ({STARS_OWNER_ID})",
            "en": f"Open by ID ({STARS_OWNER_ID})",
            "hi": f"ID से खोलें ({STARS_OWNER_ID})",
        }
        kb_stars_dm = {
            "inline_keyboard": [
                [btn(stars_btn_labels[lang], style="success", icon="star", url=f"https://t.me/{owner_uname}")],
                [btn(stars_id_labels[lang], style="primary", icon="chat", url=f"tg://user?id={STARS_OWNER_ID}")],
                [btn(I18N[lang]["btn_back"], style="danger", icon="home", callback_data="back_home")],
            ]
        }
        edit_rich(chat_id, msg_id, dm_msgs[lang], reply_markup=kb_stars_dm, rtl=(lang == "ar"))
        notify_admins_order(order_id, user_id, frm.get("username", ""), temp_target, temp_followers, temp_price, temp_stars, "Stars_DM", f"Direct DM to {OWNER_CREDIT} ({STARS_OWNER_ID})")
        return
    if data in ("pay_usdt", "pay_binance"):
        method = "USDT_TRC20" if data == "pay_usdt" else "Binance_Pay"
        addr_label = f"USDT TRC20: <code>{USDT_TRC20_ADDR}</code>" if data == "pay_usdt" else f"Binance Pay ID: <code>{BINANCE_PAY_ID}</code>"
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        set_state(user_id, f"await_wallet:{method}", temp_target, temp_followers, temp_price, temp_stars)
        edit_rich(chat_id, msg_id, f'<h2>{ce("crypto")} ${temp_price:.2f}</h2><blockquote>{addr_label}</blockquote><p>{esc(I18N[lang]["ask_wallet"])}</p>', reply_markup=kb_back(lang), rtl=(lang == "ar"))
        return

    if data.startswith(("owner_", "set_price:")) and user_id not in ADMIN_IDS:
        api_call("answerCallbackQuery", {"callback_query_id": cq_id, "text": I18N[lang]["owner_locked"], "show_alert": True})
        return
    if data == "owner_panel":
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<h2>{ce("lock")} لوحة المالك</h2><p>تحكم كامل بالبوت.</p>', reply_markup=kb_owner_panel())
        return
    if data == "owner_toggle_maint":
        _, _, _, _, _, _, _, _, _, _, maint = get_settings()
        nm = 0 if maint else 1
        db_exec("UPDATE bot_settings SET maintenance_mode=? WHERE id=1", (nm,))
        api_call("answerCallbackQuery", {"callback_query_id": cq_id, "text": "تم التحديث.", "show_alert": False})
        edit_rich(chat_id, msg_id, f'<h2>{ce("lock")} لوحة المالك</h2><p>وضع الصيانة: <b>{"مفعل" if nm else "موقف"}</b></p>', reply_markup=kb_owner_panel())
        return
    if data == "owner_ref_cfg":
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        _, _, _, _, _, _, _, ref_req, ref_max_f, ref_pct, _ = get_settings()
        edit_rich(chat_id, msg_id, f'<h2>{ce("link")} إعدادات الإحالة</h2><p>المطلوب: <b>{ref_req}</b> | أقصى متابعين: <b>{ref_max_f:,}</b> | المكافأة: <b>{ref_pct}%</b></p>', reply_markup=kb_owner_ref_cfg())
        return
    if data == "owner_gift_free":
        set_state(user_id, "owner_gift_free")
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<p>{ce("party")} أرسل آيدي المستخدم والعدد (مثال: <code>123456 1</code>).</p>', reply_markup=kb_owner_panel())
        return
    if data == "owner_find_user":
        set_state(user_id, "owner_find_user")
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<p>{ce("search")} أرسل آيدي المستخدم للبحث عن بياناته.</p>', reply_markup=kb_owner_panel())
        return
    if data == "owner_stats":
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        users_cnt = db_exec("SELECT COUNT(*) FROM users", fetchone=True)[0]
        vip_cnt = db_exec("SELECT COUNT(*) FROM users WHERE is_vip=1", fetchone=True)[0]
        ban_cnt = db_exec("SELECT COUNT(*) FROM users WHERE is_banned=1", fetchone=True)[0]
        done_cnt = db_exec("SELECT COUNT(*), COALESCE(SUM(price_usd),0) FROM orders WHERE status='done'", fetchone=True)
        edit_rich(chat_id, msg_id, f'<h2>{ce("chart")} الإحصائيات</h2><ul><li><p>المستخدمون: <b>{users_cnt}</b> | VIP: <b>{vip_cnt}</b> | محظور: <b>{ban_cnt}</b></p></li><li><p>المنفذة: <b>{done_cnt[0]}</b> | الإيراد: <b>${done_cnt[1]:.2f}</b></p></li></ul>', reply_markup=kb_owner_panel())
        return
    if data == "owner_broadcast":
        set_state(user_id, "owner_broadcast")
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<p>{ce("mega")} أرسل نص الإذاعة الجماعية.</p>', reply_markup=kb_owner_panel())
        return
    if data == "owner_ban_ask":
        set_state(user_id, "owner_ban_toggle")
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<p>{ce("ban")} أرسل آيدي المستخدم لحظر أو فك حظره.</p>', reply_markup=kb_owner_panel())
        return
    if data == "owner_vip_ask":
        set_state(user_id, "owner_vip_toggle")
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<p>{ce("crown")} أرسل آيدي المستخدم لمنح أو إزالة VIP.</p>', reply_markup=kb_owner_panel())
        return
    if data == "owner_pub_ask":
        set_state(user_id, "owner_pub_channel")
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<p>{ce("pin")} أرسل يوزر قناة النشر (بدون @).</p>', reply_markup=kb_owner_panel())
        return
    if data == "owner_promos":
        set_state(user_id, "owner_add_promo")
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<p>{ce("bolt")} أرسل الكود والنسبة والعدد: <code>VIP10 10 50</code></p>', reply_markup=kb_owner_panel())
        return
    if data == "owner_orders":
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        rows = db_exec("SELECT id, user_id, username, target, followers, price_usd, pay_method, wallet_info FROM orders WHERE status IN ('pending','paid') ORDER BY id DESC LIMIT 10", fetchall=True)
        if not rows:
            edit_rich(chat_id, msg_id, f'<p>{ce("info")} لا توجد طلبات معلقة.</p>', reply_markup=kb_owner_panel())
            return
        for r in rows:
            oid, ouid, oun, otarget, ofol, ousd, ometh, owal = r
            txt = f'<h2>{ce("bell")} طلب #{oid}</h2><p>@{esc(oun or "none")} | <code>{ouid}</code></p><p><code>{esc(otarget)}</code> ({ofol:,}) | ${ousd:.2f} | {esc(ometh)}</p><p><code>{esc(owal)}</code></p>'
            send_rich(chat_id, txt, reply_markup=kb_admin_order(oid, ouid))
        return
    if data == "owner_prices":
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<h2>{ce("gear")} التحكم بالأسعار</h2>' + html_prices(), reply_markup=kb_owner_prices())
        return
    if data.startswith("set_price:"):
        col = data.split(":", 1)[1]
        set_state(user_id, f"owner_set_price:{col}")
        api_call("answerCallbackQuery", {"callback_query_id": cq_id})
        edit_rich(chat_id, msg_id, f'<p>{ce("edit")} أرسل القيمة الجديدة لـ <code>{esc(col)}</code>.</p>', reply_markup=kb_owner_panel())
        return
# 3MH TECHNOLOGIES | t.me/j49_c | 3mh.pages.dev

    if data.startswith(("adm_ok:", "adm_no:")) and user_id in ADMIN_IDS:
        action, oid_str = data.split(":")
        order_id = int(oid_str)
        row = db_exec("SELECT user_id, target, followers, price_usd, pay_method, tx_id, status FROM orders WHERE id=?", (order_id,), fetchone=True)
        if not row:
            api_call("answerCallbackQuery", {"callback_query_id": cq_id, "text": "الطلب غير موجود.", "show_alert": True})
            return
        ouid, target, followers, usd, method, tx_id, status = row
        ul_row = db_exec("SELECT lang, referred_by FROM users WHERE user_id=?", (ouid,), fetchone=True)
        ulang = ul_row[0] if ul_row and ul_row[0] in I18N else "ar"
        ref_by = ul_row[1] if ul_row else 0
        _, _, _, _, _, _, _, _, _, ref_pct, _ = get_settings()
        if action == "adm_ok":
            db_exec("UPDATE orders SET status='done' WHERE id=?", (order_id,))
            if ref_by and status != "done" and float(usd) > 0:
                bonus = round(float(usd) * (float(ref_pct) / 100.0), 2)
                db_exec("UPDATE users SET ref_bonus = COALESCE(ref_bonus, 0.0) + ? WHERE user_id=?", (bonus, ref_by))
                send_rich(ref_by, f'<p>{ce("party")} مكافأة إحالة <b>+${bonus:.2f}</b> من الطلب #{order_id}.</p>')
            publish_approved_order(order_id, target, followers, method)
            api_call("answerCallbackQuery", {"callback_query_id": cq_id, "text": "تم القبول والنشر.", "show_alert": False})
            edit_rich(chat_id, msg_id, f'<h2>{ce("check")} تم قبول الطلب #{order_id}</h2><p><code>{esc(target)}</code></p>')
            send_rich(ouid, format_ban_notice(target, ulang), rtl=(ulang == "ar"))
        else:
            db_exec("UPDATE orders SET status='refunded' WHERE id=?", (order_id,))
            refund_note = "Wallet/Transfer refund"
            if method == "FREE_REF":
                db_exec("UPDATE users SET free_bans_used = MAX(0, COALESCE(free_bans_used, 0) - 1) WHERE user_id=?", (ouid,))
                refund_note = "Free referral credit returned"
            elif method == "Stars" and tx_id:
                r = api_call("refundStarPayment", {"user_id": ouid, "telegram_payment_charge_id": tx_id})
                refund_note = "Stars refunded" if r.get("ok") else "Manual Stars refund"
            api_call("answerCallbackQuery", {"callback_query_id": cq_id, "text": "تم الرفض.", "show_alert": False})
            edit_rich(chat_id, msg_id, f'<h2>{ce("cross")} تم رفض الطلب #{order_id}</h2><p>{esc(refund_note)}</p>')
            send_rich(ouid, f'<p>{esc(I18N[ulang]["refunded_msg"].format(oid=order_id, note=refund_note))}</p>', rtl=(ulang == "ar"))


def _safe_dispatch(upd: Dict[str, Any]) -> None:
    try:
        if "pre_checkout_query" in upd:
            pq = upd["pre_checkout_query"]
            api_call("answerPreCheckoutQuery", {"pre_checkout_query_id": pq["id"], "ok": True})
        elif "message" in upd:
            handle_message(upd["message"])
        elif "callback_query" in upd:
            handle_callback(upd["callback_query"])
    except Exception as exc:
        print(f"Dispatch error: {exc}")


def main() -> None:
    init_db()
    api_call("deleteWebhook", {"drop_pending_updates": True}, timeout=10)
    EXECUTOR.submit(register_commands)
    offset = 0
    print(f"Bot is running... Credits: {OWNER_CREDIT}")
    while True:
        try:
            res = api_call("getUpdates", {"offset": offset, "timeout": 10, "limit": 25}, timeout=18)
            if not res.get("ok"):
                time.sleep(0.5)
                continue
            for upd in res.get("result", []):
                offset = upd["update_id"] + 1
                _safe_dispatch(upd)
        except Exception as exc:
            print(f"Loop error: {exc}")
            time.sleep(0.5)


if __name__ == "__main__":
    main()