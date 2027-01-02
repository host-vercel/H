#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mode Agent Bot v2 — بوت تيليجرام متخصص في بناء المشاريع الكبيرة (كود + ملفات جاهزة)
يستخدم nokeep.ai كخلفية للموديلات مع أدوات إنشاء الملفات (artifacts/documents).
"""
import os
import time
import sqlite3
import logging
import secrets
import threading
import re
import json
import base64
import hashlib
import io
import zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ───────────────────────────── إعدادات عامة ─────────────────────────────
HTTP = requests.Session()
retries = Retry(total=2, backoff_factor=0.4, status_forcelist=[429, 500, 502, 503, 504])
HTTP.mount("https://", HTTPAdapter(max_retries=retries))
HTTP.headers.update({
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36"
    )
})

log = logging.getLogger("modebot")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

SERVERLESS = os.environ.get("VERCEL") == "1"
STATE = os.environ.get("STATE_DIR") or ("/tmp/mode-telegram" if SERVERLESS else "/var/lib/mode-telegram")
os.makedirs(STATE, mode=0o700, exist_ok=True)

CREDENTIALS = os.environ.get("CREDENTIALS_DIRECTORY", "")
TOKEN = (
    os.environ.get("TELEGRAM_BOT_TOKEN")
    or (
        open(os.path.join(CREDENTIALS, "telegram-token"), encoding="ascii").read().strip()
        if CREDENTIALS
        else "8795681214:AAGQMDkruTjPFYZDuJP__aerlvilnP05hJo"
    )
)
TG = "https://api.telegram.org/bot" + TOKEN + "/"
_SELF_HOST = (os.environ.get("VERCEL_PROJECT_PRODUCTION_URL") or os.environ.get("VERCEL_URL") or "").strip("/")
_SELF = ("https://" + _SELF_HOST) if _SELF_HOST else ""
DB = os.path.join(STATE, "bot.sqlite3")

ADMIN_IDS = {8945731220} | {
    int(x) for x in os.environ.get("ADMIN_IDS", "").replace(";", ",").split(",") if x.strip().isdigit()
}

DEFAULT_CREDITS = 200
REFERRAL_CREDITS = 100
CHAT_COST = 2
IMAGE_COST = 8
BUILD_BASE_COST = 15
BUILD_PER_TOOL_COST = 8
BUILD_MAX_STEPS = 6          # أقل خطوات = أسرع وأقل تكرار

WORKERS = 24
pool = ThreadPoolExecutor(max_workers=WORKERS)
callback_pool = ThreadPoolExecutor(max_workers=4)
access_pool = ThreadPoolExecutor(max_workers=12)

BUILD = "2027-01-02-v2.3-legendary"
DEV_CONTACT = "@kza_4z"

# ───────────────────────────── nokeep.ai ─────────────────────────────
NOKEEP_BASE = "https://nokeep.ai"
NOKEEP_CHAT = NOKEEP_BASE + "/api/chat"
DEFAULT_MODEL = "deepseek-v4-1-flash-1017-uncensored"

# قائمة موديلات مقترحة (يمكن تغييرها بـ /model لأي اسم مدعوم)
AI_MODELS = [
    "deepseek-v4-1-flash-1017-uncensored",
    "nvidia/nemotron-3.5-lightning",
    "google/gemma-4-26b-a4b-it",
    "nvidia/nemotron-3-ultra-550b-a55b",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
    "nvidia/nemotron-3.5-super-vl",
    "prime-intellect/intellect-4",
    "liquid/lfm-3-1.7b",
]

TOOLS = [
    "create_document",
    "read_document",
    "revise_document",
    "patch_document",
    "create_artifact",
    "read_artifact",
    "patch_artifact",
    "revise_artifact",
    "search_files",
    "read_file_section",
    "remember",
    "forget",
    "task_plan",
]

SYSTEM_NOTE = (
    "No picture in this chat can be edited now: call edit_image only on a picture the "
    "person attaches or one a step of this reply makes or finds, never on another id "
    "or \"attached\". It joins your tools once there is one; until then only a plan "
    "names it, on an earlier step's picture. Asked to change a picture that is not "
    "here, find it with a tool you have or ask them to attach it."
)

AGENT_SYSTEM = (
    "أنت وكيل برمجي محترف متخصص في بناء المشاريع الكبيرة (بوتات تيليجرام، مواقع، APIs، سكربتات، أدوات).\n"
    "قواعد إلزامية:\n"
    "1. أي مشروع أو بوت أو كود كامل → استخدم أدوات create_artifact أو create_document لإنشاء الملفات.\n"
    "2. لا ترسل كودًا طويلًا داخل الرسالة النصية. ضع الكود داخل artifact/document.\n"
    "3. بعد إنشاء الملفات، اشرح باختصار كيفية التشغيل (مثل بوتات الـ agent على تيليجرام).\n"
    "4. ردّك بالعربية، واضح، مباشر، وبدون حشو.\n"
    "5. لو الطلب غير واضح تمامًا اسأل سؤالًا واحدًا فقط.\n"
    "6. للمشاريع الكبيرة قسّم إلى ملفات منطقية (main.py, requirements.txt, README.md, config...).\n"
)

EXT = {
    "python": ".py", "py": ".py", "javascript": ".js", "js": ".js",
    "typescript": ".ts", "ts": ".ts", "tsx": ".tsx", "jsx": ".jsx",
    "html": ".html", "css": ".css", "scss": ".scss", "json": ".json",
    "bash": ".sh", "sh": ".sh", "shell": ".sh", "sql": ".sql",
    "go": ".go", "rust": ".rs", "rs": ".rs", "c": ".c", "cpp": ".cpp",
    "java": ".java", "php": ".php", "ruby": ".rb", "swift": ".swift",
    "kotlin": ".kt", "dart": ".dart", "yaml": ".yml", "yml": ".yml",
    "toml": ".toml", "xml": ".xml", "markdown": ".md", "md": ".md",
    "text": ".txt", "txt": ".txt", "vue": ".vue", "dockerfile": ".dockerfile",
}

# ───────────────────────────── قاعدة البيانات ─────────────────────────────
def db():
    c = sqlite3.connect(DB, timeout=30)
    c.row_factory = sqlite3.Row
    return c


def init():
    with db() as c:
        c.executescript(
            """
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY,
                password BLOB,
                device BLOB,
                cid TEXT DEFAULT '',
                created INTEGER NOT NULL,
                account_mode TEXT NOT NULL DEFAULT 'shared'
            );
            CREATE TABLE IF NOT EXISTS conversations(
                user_id INTEGER NOT NULL,
                cid TEXT NOT NULL,
                title TEXT NOT NULL,
                created INTEGER NOT NULL,
                PRIMARY KEY(user_id, cid)
            );
            CREATE TABLE IF NOT EXISTS state(k TEXT PRIMARY KEY, v TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS user_settings(
                user_id INTEGER PRIMARY KEY,
                voice_output INTEGER NOT NULL DEFAULT 0,
                model TEXT,
                img_style TEXT,
                img_ratio TEXT
            );
            CREATE TABLE IF NOT EXISTS wallet(
                user_id INTEGER PRIMARY KEY,
                credits INTEGER NOT NULL DEFAULT 200,
                updated INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS wallet_ledger(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                delta INTEGER NOT NULL,
                reason TEXT NOT NULL,
                actor INTEGER,
                created INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS user_flags(
                user_id INTEGER PRIMARY KEY,
                banned INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS referrals(
                invitee INTEGER PRIMARY KEY,
                inviter INTEGER NOT NULL,
                created INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS admin_sessions(
                user_id INTEGER PRIMARY KEY,
                action TEXT NOT NULL,
                created INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS webhook_updates(
                update_id INTEGER PRIMARY KEY,
                at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS chat_history(
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_history_user ON chat_history(user_id, created);
            CREATE TABLE IF NOT EXISTS user_busy(
                user_id INTEGER PRIMARY KEY,
                until_ts INTEGER NOT NULL,
                progress_mid INTEGER,
                kind TEXT DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS pending_build(
                user_id INTEGER PRIMARY KEY,
                prompt TEXT NOT NULL,
                model TEXT NOT NULL,
                partial TEXT DEFAULT '',
                created INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sent_hash(
                user_id INTEGER NOT NULL,
                h TEXT NOT NULL,
                created INTEGER NOT NULL,
                PRIMARY KEY(user_id, h)
            );
            """
        )
        cols = {r["name"] for r in c.execute("PRAGMA table_info(users)")}
        if "device" not in cols:
            c.execute("ALTER TABLE users ADD COLUMN device BLOB")
        if "account_mode" not in cols:
            c.execute("ALTER TABLE users ADD COLUMN account_mode TEXT NOT NULL DEFAULT 'shared'")
        scols = {r["name"] for r in c.execute("PRAGMA table_info(user_settings)")}
        if "model" not in scols:
            c.execute("ALTER TABLE user_settings ADD COLUMN model TEXT")
        if "img_style" not in scols:
            c.execute("ALTER TABLE user_settings ADD COLUMN img_style TEXT")
        if "img_ratio" not in scols:
            c.execute("ALTER TABLE user_settings ADD COLUMN img_ratio TEXT")
    try:
        os.chmod(DB, 0o600)
    except Exception:
        pass


def is_admin(uid):
    return int(uid) in ADMIN_IDS


def wallet(uid):
    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO wallet(user_id, credits, updated) VALUES(?,?,?)",
            (uid, DEFAULT_CREDITS, int(time.time())),
        )
        return int(c.execute("SELECT credits FROM wallet WHERE user_id=?", (uid,)).fetchone()["credits"])


def change_credits(uid, delta, reason, actor=None):
    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO wallet(user_id, credits, updated) VALUES(?,?,?)",
            (uid, DEFAULT_CREDITS, int(time.time())),
        )
        c.execute(
            "UPDATE wallet SET credits=MAX(0, credits+?), updated=? WHERE user_id=?",
            (int(delta), int(time.time()), uid),
        )
        c.execute(
            "INSERT INTO wallet_ledger(user_id, delta, reason, actor, created) VALUES(?,?,?,?,?)",
            (uid, int(delta), reason, actor, int(time.time())),
        )
        return int(c.execute("SELECT credits FROM wallet WHERE user_id=?", (uid,)).fetchone()["credits"])


def charge_credits(uid, amount, reason="استهلاك"):
    """يخصم الكريدت فقط إذا كان الرصيد كافيًا. يرجع True لو نجح."""
    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO wallet(user_id, credits, updated) VALUES(?,?,?)",
            (uid, DEFAULT_CREDITS, int(time.time())),
        )
        r = c.execute("SELECT credits FROM wallet WHERE user_id=?", (uid,)).fetchone()
        if int(r["credits"]) < amount:
            return False
        c.execute(
            "UPDATE wallet SET credits=credits-?, updated=? WHERE user_id=?",
            (amount, int(time.time()), uid),
        )
        c.execute(
            "INSERT INTO wallet_ledger(user_id, delta, reason, created) VALUES(?,?,?,?)",
            (uid, -amount, reason, int(time.time())),
        )
        return True


def maintenance():
    with db() as c:
        r = c.execute("SELECT v FROM state WHERE k='maintenance'").fetchone()
        return bool(r and r["v"] == "1")


def is_banned(uid):
    with db() as c:
        r = c.execute("SELECT banned FROM user_flags WHERE user_id=?", (uid,)).fetchone()
        return bool(r and r["banned"])


# ───────────────────────────── لوحة الأدمن ─────────────────────────────
def admin_panel(uid):
    if not is_admin(uid):
        return
    with db() as c:
        n = c.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
        cr = c.execute("SELECT COALESCE(SUM(credits),0) n FROM wallet").fetchone()["n"]
        banned = c.execute("SELECT COUNT(*) n FROM user_flags WHERE banned=1").fetchone()["n"]
    channel = channel_config()
    text = (
        f"🛠 <b>لوحة الإدارة</b>\n\n"
        f"المستخدمون: <b>{n}</b>\n"
        f"المحظورون: <b>{banned}</b>\n"
        f"إجمالي الكريدت: <b>{cr}</b>\n"
        f"قناة الاشتراك: {channel['id'] if channel else 'غير مفعّلة'}\n"
        f"الصيانة: {'مفعّلة' if maintenance() else 'متوقفة'}"
    )
    kb = {
        "inline_keyboard": [
            [
                {"text": "🚫 حظر", "callback_data": "adm:ban"},
                {"text": "🔓 فك الحظر", "callback_data": "adm:unban"},
            ],
            [
                {"text": "🧰 صيانة", "callback_data": "adm:maintenance"},
                {"text": "📊 إحصائيات", "callback_data": "adm:stats"},
            ],
            [
                {"text": "👥 المستخدمون", "callback_data": "adm:users"},
                {"text": "📢 إذاعة", "callback_data": "adm:broadcast"},
            ],
            [
                {"text": "➕ إضافة كريدت", "callback_data": "adm:credit"},
                {"text": "📣 قناة الاشتراك", "callback_data": "adm:channel"},
            ],
        ]
    }
    send(uid, text, kb, parse_mode="HTML")


def admin_prompt(uid, action):
    with db() as c:
        c.execute(
            "INSERT OR REPLACE INTO admin_sessions VALUES(?,?,?)",
            (uid, action, int(time.time())),
        )
    prompts = {
        "ban": "أرسل ID المستخدم لحظره.",
        "unban": "أرسل ID المستخدم لفك حظره.",
        "credit": "أرسل: ID عدد_الكريدت\nمثال: 123456789 50",
        "broadcast": "أرسل نص الإذاعة.",
        "channel": "أرسل معرّف قناة الاشتراك (@اسم أو -100...) أو «إيقاف» لإلغاء الشرط.",
    }
    send(uid, prompts.get(action, "أرسل البيانات."))


def admin_text(uid, text):
    with db() as c:
        r = c.execute("SELECT action FROM admin_sessions WHERE user_id=?", (uid,)).fetchone()
    if not r:
        return False
    a = r["action"]
    if a in ("ban", "unban"):
        try:
            t = int(text.strip())
        except ValueError:
            send(uid, "أرسل ID رقميًا.")
            return True
        if t in ADMIN_IDS:
            send(uid, "لا يمكن حظر الأدمن.")
            return True
        with db() as c:
            c.execute("INSERT OR REPLACE INTO user_flags VALUES(?,?)", (t, int(a == "ban")))
            c.execute("DELETE FROM admin_sessions WHERE user_id=?", (uid,))
        send(uid, "✅ تم تحديث حالة المستخدم.")
        return True
    if a == "credit":
        try:
            parts = text.split()
            t, n = int(parts[0]), int(parts[1])
        except Exception:
            send(uid, "الصيغة: ID عدد_الكريدت")
            return True
        if n < 1 or n > 1_000_000:
            send(uid, "عدد غير صالح.")
            return True
        change_credits(t, n, "إضافة إدارية", uid)
        with db() as c:
            c.execute("DELETE FROM admin_sessions WHERE user_id=?", (uid,))
        send(uid, f"✅ تمت إضافة {n} كريدت للمستخدم {t}.")
        return True
    if a == "broadcast":
        with db() as c:
            ids = [x["id"] for x in c.execute("SELECT id FROM users")]
            c.execute("DELETE FROM admin_sessions WHERE user_id=?", (uid,))
        ok = 0
        for t in ids:
            try:
                send(t, text)
                ok += 1
            except Exception:
                pass
        send(uid, f"✅ أُرسلت إلى {ok} مستخدم.")
        return True
    if a == "channel":
        value = text.strip()
        if value in ("إيقاف", "ايقاف", "إلغاء", "الغاء", "off", "-", "ايقاف الشرط", "إيقاف الشرط"):
            with db() as c:
                c.execute("DELETE FROM state WHERE k IN ('channel_id','channel_url')")
                c.execute("DELETE FROM admin_sessions WHERE user_id=?", (uid,))
            with member_guard:
                member_cache.clear()
            send(uid, "✅ تم إيقاف شرط الاشتراك في القناة.")
            return True
        if "t.me/" in value:
            value = "@" + value.split("t.me/", 1)[1].split("/")[0].split("?")[0]
        if value.startswith("@") and len(value) > 1:
            cid = value
            url = "https://t.me/" + value[1:]
        elif value.lstrip("-").isdigit():
            cid = value
            url = ""
        else:
            send(uid, "معرّف غير صالح. أرسل @اسم_القناة أو -100... أو «إيقاف».")
            return True
        with db() as c:
            c.execute("INSERT OR REPLACE INTO state VALUES('channel_id',?)", (cid,))
            c.execute("INSERT OR REPLACE INTO state VALUES('channel_url',?)", (url,))
            c.execute("DELETE FROM admin_sessions WHERE user_id=?", (uid,))
        with member_guard:
            member_cache.clear()
        send(uid, f"✅ تم ضبط قناة الاشتراك: {cid}")
        return True
    return False


def referral_start(uid, payload):
    wallet(uid)
    if not payload.startswith("ref_"):
        return
    try:
        inv = int(payload[4:])
    except ValueError:
        return
    if inv == uid:
        return
    with db() as c:
        # منع الإحالات الوهمية: المستخدم يجب ألا يكون مسجلاً من قبل
        if c.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone():
            return
        if c.execute("SELECT 1 FROM referrals WHERE invitee=?", (uid,)).fetchone():
            return
        if not c.execute("SELECT 1 FROM users WHERE id=?", (inv,)).fetchone():
            return
        c.execute("INSERT INTO referrals VALUES(?,?,?)", (uid, inv, int(time.time())))
    change_credits(inv, REFERRAL_CREDITS, "إحالة ناجحة")
    try:
        send(inv, f"🎉 إحالة ناجحة! حصلت على {REFERRAL_CREDITS} كريدت.")
    except Exception:
        pass


# ───────────────────────────── تيليجرام ─────────────────────────────
def tg(method, data=None, timeout=(5, 30), files=None):
    url = TG + method
    try:
        if files:
            r = HTTP.post(url, data=data or {}, files=files, timeout=timeout)
        else:
            r = HTTP.post(url, json=data or {}, timeout=timeout)
        if r.status_code == 429:
            retry = int(r.headers.get("Retry-After", 2))
            time.sleep(min(retry, 8))
            return tg(method, data, timeout, files)
        if not r.ok:
            log.warning("Telegram method=%s status=%s body=%s", method, r.status_code, r.text[:200])
        r.raise_for_status()
        j = r.json()
        if not j.get("ok"):
            raise RuntimeError(j.get("description", "Telegram error"))
        return j.get("result")
    except requests.exceptions.RequestException as e:
        log.warning("tg %s failed: %s", method, type(e).__name__)
        raise


def typing_start(uid):
    try:
        tg("sendChatAction", {"chat_id": uid, "action": "typing"}, timeout=(2, 5))
    except Exception:
        pass


def typing_stop(uid):
    pass


def _esc(s):
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def md_to_html(text):
    """تحويل markdown بسيط إلى HTML لتيليجرام."""
    text = str(text or "")
    out = []
    in_code = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            if in_code:
                out.append("</pre>")
                in_code = False
            else:
                in_code = True
                out.append("<pre>")
            continue
        if in_code:
            out.append(_esc(line))
            continue
        row = _esc(line)
        row = re.sub(r"`([^`\n]+)`", r"<code>\1</code>", row)
        row = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", row)
        row = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", row)
        out.append(row)
    if in_code:
        out.append("</pre>")
    return "\n".join(out)


def send(uid, text, reply_markup=None, parse_mode=None, disable_preview=True):
    """إرسال رسالة عادية مع تقسيم آمن."""
    text = str(text or "")
    if not text.strip():
        return None
    chunks = split_text(text, 3900)
    last_id = None
    for i, chunk in enumerate(chunks):
        data = {
            "chat_id": uid,
            "text": chunk if parse_mode is None else md_to_html(chunk) if parse_mode == "HTML" else chunk,
            "disable_web_page_preview": disable_preview,
        }
        if parse_mode:
            data["parse_mode"] = parse_mode
        if reply_markup and i == len(chunks) - 1:
            data["reply_markup"] = reply_markup
        try:
            result = tg("sendMessage", data)
            last_id = result.get("message_id") if isinstance(result, dict) else None
        except Exception as e:
            # fallback بدون parse_mode
            if parse_mode:
                data.pop("parse_mode", None)
                data["text"] = chunk
                try:
                    result = tg("sendMessage", data)
                    last_id = result.get("message_id") if isinstance(result, dict) else None
                except Exception:
                    log.warning("send failed: %s", type(e).__name__)
            else:
                log.warning("send failed: %s", type(e).__name__)
    return last_id


def send_plain(uid, text):
    data = {"chat_id": uid, "text": str(text)[:4000], "disable_web_page_preview": True}
    result = tg("sendMessage", data)
    return result.get("message_id") if isinstance(result, dict) else None


def split_text(text, limit=3900):
    text = str(text or "")
    if len(text) <= limit:
        return [text]
    parts = []
    while text:
        if len(text) <= limit:
            parts.append(text)
            break
        cut = text.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = limit
        parts.append(text[:cut])
        text = text[cut:].lstrip("\n")
    return parts


def send_document(uid, filename, content_bytes, caption=None):
    """إرسال ملف كمستند."""
    files = {"document": (filename, content_bytes, "application/octet-stream")}
    data = {"chat_id": uid}
    if caption:
        data["caption"] = str(caption)[:900]
    try:
        tg("sendDocument", data, files=files, timeout=(10, 120))
        return True
    except Exception as e:
        log.warning("sendDocument failed: %s", type(e).__name__)
        return False


def delete_message(uid, message_id):
    if not message_id:
        return
    try:
        tg("deleteMessage", {"chat_id": uid, "message_id": message_id}, timeout=(3, 8))
    except Exception:
        pass


# ───────────────────────────── إعدادات المستخدم ─────────────────────────────
def user_prefs(uid):
    with db() as c:
        row = c.execute(
            "SELECT model, img_style, img_ratio FROM user_settings WHERE user_id=?", (uid,)
        ).fetchone()
    model = (row["model"] if row and row["model"] else "") or DEFAULT_MODEL
    style = (row["img_style"] if row and row["img_style"] else "") or "photo"
    ratio = (row["img_ratio"] if row and row["img_ratio"] else "") or "1:1"
    return {"model": model, "style": style, "ratio": ratio}


def save_pref(uid, column, value):
    with db() as c:
        c.execute("INSERT OR IGNORE INTO user_settings(user_id) VALUES(?)", (uid,))
        c.execute(f"UPDATE user_settings SET {column}=? WHERE user_id=?", (value, uid))


def ensure_user(uid):
    with db() as c:
        c.execute(
            "INSERT OR IGNORE INTO users(id, password, created) VALUES(?,?,?)",
            (uid, secrets.token_bytes(16), int(time.time())),
        )
    wallet(uid)


# ───────────────────────────── التاريخ (ذاكرة المحادثة) ─────────────────────────────
def clear_history(uid):
    with db() as c:
        c.execute("DELETE FROM chat_history WHERE user_id=?", (uid,))


def add_history(uid, role, content):
    with db() as c:
        c.execute(
            "INSERT INTO chat_history(user_id, role, content, created) VALUES(?,?,?,?)",
            (uid, role, str(content)[:12000], int(time.time())),
        )
        # حافظ على آخر 30 رسالة فقط
        c.execute(
            """
            DELETE FROM chat_history WHERE user_id=? AND created NOT IN (
                SELECT created FROM chat_history WHERE user_id=? ORDER BY created DESC LIMIT 30
            )
            """,
            (uid, uid),
        )


def get_history(uid, limit=20):
    with db() as c:
        rows = c.execute(
            "SELECT role, content FROM chat_history WHERE user_id=? ORDER BY created DESC LIMIT ?",
            (uid, limit),
        ).fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]


# ───────────────────────────── nokeep client (مبسط + أدوات) ─────────────────────────────
def b64url(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def solve_challenge(challenge):
    p = challenge["parameters"]
    nonce = bytes.fromhex(p["nonce"])
    salt = bytes.fromhex(p["salt"])
    cost = int(p["cost"])
    klen = int(p.get("keyLength", 32))
    prefix = p["keyPrefix"].lower()
    counter = 0
    started = time.time()
    while True:
        msg = nonce + counter.to_bytes(4, "big")
        dk = hashlib.pbkdf2_hmac("sha256", msg, salt, cost, dklen=klen)
        if dk.hex().startswith(prefix):
            return {
                "challenge": challenge,
                "solution": {
                    "counter": counter,
                    "derivedKey": dk.hex(),
                    "time": round((time.time() - started) * 1000) / 1000,
                },
            }
        counter += 1
        if counter > 8_000_000:  # حد أمان
            raise RuntimeError("challenge not solvable")


def guard_header(proof=None):
    payload = {"d": None, "p": 0, "b": 0}
    if proof is not None:
        payload["k"] = proof
    return b64url(json.dumps(payload, separators=(",", ":")).encode())


class ArtifactStore:
    """تخزين محلي للوثائق والـ artifacts أثناء جلسة الـ agent."""

    def __init__(self):
        self.docs = {}
        self.arts = {}
        self._seen = set()

    def run_tool(self, name, args):
        if name == "create_document":
            did = "document:" + secrets.token_hex(12)
            self.docs[did] = {
                "title": args.get("title") or "document",
                "markdown": args.get("markdown") or "",
                "version": 1,
            }
            return {
                "document_id": did,
                "title": self.docs[did]["title"],
                "version": 1,
                "format": "md",
            }
        if name in ("revise_document", "patch_document"):
            did = args.get("document_id") or ""
            doc = self.docs.get(did)
            if not doc:
                for k, v in self.docs.items():
                    if v["title"] == args.get("title"):
                        doc, did = v, k
                        break
            if doc:
                if args.get("markdown"):
                    doc["markdown"] = args["markdown"]
                elif args.get("edits") and isinstance(args["edits"], list):
                    md = doc["markdown"]
                    for e in args["edits"]:
                        if isinstance(e, dict) and e.get("find"):
                            md = md.replace(e["find"], e.get("replace", ""))
                    doc["markdown"] = md
                doc["version"] += 1
                return {"document_id": did, "title": doc["title"], "version": doc["version"]}
            return {"error": "document_not_found"}
        if name == "read_document":
            did = args.get("document_id") or ""
            doc = self.docs.get(did)
            if doc:
                return {
                    "document_id": did,
                    "title": doc["title"],
                    "markdown": doc["markdown"],
                    "version": doc["version"],
                }
            return {"error": "document_not_found"}
        if name == "create_artifact":
            aid = "artifact:" + secrets.token_hex(12)
            self.arts[aid] = {
                "title": args.get("title") or "artifact",
                "kind": args.get("kind") or "html",
                "code": args.get("code") or "",
                "version": 1,
            }
            return {
                "artifact_id": aid,
                "title": self.arts[aid]["title"],
                "kind": self.arts[aid]["kind"],
                "version": 1,
            }
        if name in ("revise_artifact", "patch_artifact"):
            aid = args.get("artifact_id") or ""
            art = self.arts.get(aid)
            if not art:
                for k, v in self.arts.items():
                    if v["title"] == args.get("title"):
                        art, aid = v, k
                        break
            if art:
                if args.get("code"):
                    art["code"] = args["code"]
                elif args.get("edits") and isinstance(args["edits"], list):
                    code = art["code"]
                    for e in args["edits"]:
                        if isinstance(e, dict) and e.get("find"):
                            code = code.replace(e["find"], e.get("replace", ""))
                    art["code"] = code
                art["version"] += 1
                return {
                    "artifact_id": aid,
                    "title": art["title"],
                    "kind": art["kind"],
                    "version": art["version"],
                }
            return {"error": "artifact_not_found"}
        if name == "read_artifact":
            aid = args.get("artifact_id") or ""
            art = self.arts.get(aid)
            if art:
                return {
                    "artifact_id": aid,
                    "title": art["title"],
                    "kind": art["kind"],
                    "code": art["code"],
                    "version": art["version"],
                }
            return {"error": "artifact_not_found"}
        if name in ("search_files", "read_file_section", "remember", "forget"):
            return {"ok": True}
        if name == "task_plan":
            return {"ok": True, "plan": args.get("steps") or args.get("plan") or []}
        return {"error": "unsupported_tool", "tool": name}

    def collect_files(self):
        """يرجع قائمة (اسم_ملف, محتوى) من كل الـ artifacts والوثائق."""
        files = []
        for art in self.arts.values():
            title = re.sub(r"[^\w\u0600-\u06FF .-]+", "_", art["title"] or "file").strip(" ._") or "file"
            ext = EXT.get((art["kind"] or "").lower().strip(), "")
            if not ext and "." in title:
                ext = ""
            elif not title.lower().endswith(tuple(EXT.values())):
                if not ext:
                    ext = ".txt"
                title = title + ext
            files.append((title, art["code"] or ""))
        for doc in self.docs.values():
            title = re.sub(r"[^\w\u0600-\u06FF .-]+", "_", doc["title"] or "doc").strip(" ._") or "doc"
            if not title.lower().endswith((".md", ".txt")):
                title += ".md"
            files.append((title, doc["markdown"] or ""))
        return files


def nokeep_stream(model, messages, tools=None, timeout=120):
    """طلب واحد إلى nokeep مع دعم الـ challenge والبث — UTF-8 إجباري."""
    visitor = secrets.token_hex(16)
    cache_key = secrets.token_hex(4)
    proof = None

    for attempt in range(3):
        headers = {
            "content-type": "application/json; charset=utf-8",
            "accept": "text/event-stream, application/json, */*",
            "accept-charset": "utf-8",
            "origin": NOKEEP_BASE,
            "referer": NOKEEP_BASE + "/chat",
            "user-agent": HTTP.headers["User-Agent"],
            "x-nokeep-visitor": visitor,
        }
        if proof is not None:
            headers["x-freeguard"] = guard_header(proof)

        payload = {
            "model": model,
            "messages": messages,
            "thread": "new",
            "cacheKey": cache_key,
            "tools": tools if tools is not None else TOOLS,
            "remember": False,
            "today": time.strftime("%Y-%m-%d"),
            "turn": {"id": secrets.token_hex(12), "step": 0},
            "spendAsk": 500,
        }

        try:
            resp = HTTP.post(
                NOKEEP_CHAT,
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers=headers,
                timeout=(15, timeout),
                stream=True,
            )
        except requests.exceptions.Timeout:
            raise RuntimeError("⏱️ الموديل تأخر في الرد. جرّب موديل أسرع من /model")
        except requests.exceptions.RequestException:
            visitor = secrets.token_hex(16)
            proof = None
            continue

        if resp.status_code == 402:
            try:
                raw = resp.content.decode("utf-8", errors="replace")
                if "challenge" in raw or "verify" in raw:
                    j = json.loads(raw)
                    proof = solve_challenge(j["challenge"])
                    continue
            except Exception:
                pass
            visitor = secrets.token_hex(16)
            proof = None
            continue

        if resp.status_code != 200:
            visitor = secrets.token_hex(16)
            proof = None
            continue

        content = []
        reasoning = []
        calls = {}
        # فك الترميز يدويًا كـ UTF-8 دائمًا (يمنع الـ mojibake)
        for raw_line in resp.iter_lines():
            if not raw_line:
                continue
            try:
                line = raw_line.decode("utf-8", errors="replace").strip()
            except Exception:
                continue
            if not line.startswith("data: "):
                continue
            data = line[6:].strip()
            if data == "[DONE]":
                break
            try:
                d = json.loads(data)
            except Exception:
                continue
            choices = d.get("choices") or []
            if not choices:
                continue
            delta = choices[0].get("delta") or {}
            if delta.get("reasoning"):
                reasoning.append(str(delta["reasoning"]))
            if delta.get("content"):
                content.append(str(delta["content"]))
            for tc in delta.get("tool_calls") or []:
                idx = tc.get("index", 0)
                cur = calls.setdefault(
                    idx,
                    {"id": "", "type": "function", "function": {"name": "", "arguments": ""}},
                )
                if tc.get("id"):
                    cur["id"] = tc["id"]
                fn = tc.get("function") or {}
                if fn.get("name"):
                    cur["function"]["name"] += fn["name"]
                if fn.get("arguments"):
                    cur["function"]["arguments"] += fn["arguments"]

        return "".join(content), "".join(reasoning), list(calls.values())

    raise RuntimeError("تعذر الاتصال بـ nokeep.ai. حاول لاحقًا.")


def run_agent(uid, user_text, model, progress_cb=None, max_steps=BUILD_MAX_STEPS):
    """
    يشغّل الـ agent مع أدوات إنشاء الملفات.
    يرجع: (نص_الرد, قائمة_الملفات, عدد_الأدوات_المستخدمة)
    """
    store = ArtifactStore()
    history = get_history(uid, limit=12)
    messages = [{"role": "user", "content": SYSTEM_NOTE + "\n\n" + AGENT_SYSTEM}]
    for h in history:
        messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": user_text})

    final_content = ""
    tools_used = 0

    for step in range(max_steps):
        if progress_cb:
            progress_cb(f"🛠️ الخطوة {step + 1}/{max_steps}…")

        content, reasoning, calls = nokeep_stream(model, messages, tools=TOOLS, timeout=90)

        if not calls:
            final_content = content or final_content
            break

        tools_used += len(calls)
        messages.append(
            {
                "role": "assistant",
                "content": content or "",
                "tool_calls": calls,
                "reasoning_content": reasoning or "",
            }
        )

        for c in calls:
            name = c["function"]["name"]
            raw_args = c["function"]["arguments"] or "{}"
            try:
                args = json.loads(raw_args)
            except Exception:
                args = {}
            result = store.run_tool(name, args)
            if progress_cb and name.startswith("create"):
                progress_cb(f"📄 إنشاء: {result.get('title', name)}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": c["id"],
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )

        # بعد الأدوات نطلب الرد النهائي أو الخطوة التالية
        if step == max_steps - 1:
            # آخر خطوة: نطلب تلخيصًا بدون أدوات
            messages.append(
                {
                    "role": "user",
                    "content": "الآن أرسل الرد النهائي للمستخدم بالعربية مع شرح مختصر لكيفية تشغيل الملفات التي أنشأتها. لا تستدعِ أدوات جديدة.",
                }
            )
            content, _, _ = nokeep_stream(model, messages, tools=[], timeout=60)
            final_content = content or final_content

    files = store.collect_files()
    return final_content.strip(), files, tools_used


# ───────────────────────────── قفل + تقدم مبني على قاعدة البيانات (يعمل على Vercel) ─────────────────────────────
def try_acquire_busy(uid, kind="chat", ttl=180):
    """يحاول حجز المستخدم. يرجع True لو نجح. يمنع التكرار بين نسخ Vercel."""
    now = int(time.time())
    with db() as c:
        row = c.execute("SELECT until_ts, progress_mid FROM user_busy WHERE user_id=?", (uid,)).fetchone()
        if row and int(row["until_ts"]) > now:
            # ما زال مشغولاً
            return False
        # امسح أي رسالة تقدم قديمة
        if row and row["progress_mid"]:
            try:
                delete_message(uid, int(row["progress_mid"]))
            except Exception:
                pass
        c.execute(
            "INSERT OR REPLACE INTO user_busy(user_id, until_ts, progress_mid, kind) VALUES(?,?,NULL,?)",
            (uid, now + ttl, kind),
        )
    return True


def set_progress_mid(uid, mid):
    with db() as c:
        c.execute("UPDATE user_busy SET progress_mid=? WHERE user_id=?", (mid, uid))


def release_busy(uid):
    with db() as c:
        row = c.execute("SELECT progress_mid FROM user_busy WHERE user_id=?", (uid,)).fetchone()
        c.execute("DELETE FROM user_busy WHERE user_id=?", (uid,))
    if row and row["progress_mid"]:
        try:
            delete_message(uid, int(row["progress_mid"]))
        except Exception:
            pass


def already_sent(uid, content, window=600):
    """يمنع إرسال نفس المحتوى مرتين خلال window ثانية."""
    h = hashlib.sha256((str(uid) + "|" + (content or "")[:2000]).encode("utf-8")).hexdigest()[:24]
    now = int(time.time())
    with db() as c:
        c.execute("DELETE FROM sent_hash WHERE created<?", (now - window,))
        if c.execute("SELECT 1 FROM sent_hash WHERE user_id=? AND h=?", (uid, h)).fetchone():
            return True
        c.execute("INSERT OR IGNORE INTO sent_hash(user_id, h, created) VALUES(?,?,?)", (uid, h, now))
    return False


class Progress:
    """رسالة تقدم واحدة فقط، مخزنة في DB لتعمل عبر نسخ Vercel."""

    def __init__(self, uid, start_text="🤔 جاري التفكير…"):
        self.uid = uid
        self.message_id = None
        self.closed = False
        self.current = ""
        try:
            self.message_id = send_plain(uid, start_text)
            self.current = start_text
            if self.message_id:
                set_progress_mid(uid, self.message_id)
        except Exception:
            self.message_id = None

    def set(self, text):
        if self.closed or not self.message_id or text == self.current:
            return
        self.current = text
        try:
            tg(
                "editMessageText",
                {
                    "chat_id": self.uid,
                    "message_id": self.message_id,
                    "text": str(text)[:4000],
                    "disable_web_page_preview": True,
                },
                timeout=(3, 8),
            )
        except Exception:
            pass

    def finish(self, text):
        if self.closed:
            return
        self.closed = True
        text = str(text or "").strip()
        mid = self.message_id
        self.message_id = None
        set_progress_mid(self.uid, None)

        if not text:
            if mid:
                delete_message(self.uid, mid)
            return

        if already_sent(self.uid, text):
            if mid:
                delete_message(self.uid, mid)
            return

        if mid and len(text) <= 3900:
            try:
                tg(
                    "editMessageText",
                    {
                        "chat_id": self.uid,
                        "message_id": mid,
                        "text": text,
                        "disable_web_page_preview": True,
                    },
                    timeout=(5, 15),
                )
                return
            except Exception:
                pass
            delete_message(self.uid, mid)
        send(self.uid, text)

    def close(self):
        if self.closed:
            return
        self.closed = True
        mid = self.message_id
        self.message_id = None
        set_progress_mid(self.uid, None)
        if mid:
            delete_message(self.uid, mid)


# ───────────────────────────── القوائم والأوامر ─────────────────────────────
def show_menu(uid):
    prefs = user_prefs(uid)
    cr = wallet(uid)
    text = (
        "╭─ ⋅ ⋅ ── ✦ ── ⋅ ⋅ ─╮\n"
        "     🤖 Mode Agent Bot\n"
        "╰─ ⋅ ⋅ ── ✦ ── ⋅ ⋅ ─╯\n\n"
        "أنا وكيل متخصص في بناء المشاريع الكبيرة:\n"
        "بوتات تيليجرام • مواقع • APIs • سكربتات\n\n"
        f"🧠 الموديل: <code>{prefs['model']}</code>\n"
        f"💰 رصيدك: <b>{cr}</b> كريدت\n\n"
        "الأوامر:\n"
        "/new — محادثة جديدة\n"
        "/slip — قائمة المحادثات\n"
        "/model — تغيير الموديل\n"
        "/balance — الرصيد والكريدت\n"
        "/invite — رابط الدعوة (+100 كريدت)\n"
        "/help — المساعدة\n"
        "/admin — لوحة الإدارة (للأدمن)\n\n"
        "✨ اكتب طلبك مباشرة لبناء مشروع."
    )
    send(uid, text, parse_mode="HTML")


def show_model_menu(uid):
    prefs = user_prefs(uid)
    rows = []
    for i, m in enumerate(AI_MODELS):
        mark = "✅ " if m == prefs["model"] else ""
        rows.append([{"text": mark + m, "callback_data": f"mdl:{i}"}])
    rows.append([{"text": "✏️ موديل مخصص (اكتب /model اسم)", "callback_data": "mdl:custom"}])
    send(uid, "🧠 اختر موديل المحادثة:", {"inline_keyboard": rows})


def show_balance(uid):
    cr = wallet(uid)
    with db() as c:
        refs = c.execute("SELECT COUNT(*) n FROM referrals WHERE inviter=?", (uid,)).fetchone()["n"]
    text = (
        f"💰 <b>رصيدك:</b> {cr} كريدت\n"
        f"👥 الإحالات الناجحة: {refs}\n\n"
        f"كل محادثة عادية ≈ {CHAT_COST} كريدت\n"
        f"بناء مشروع يبدأ من {BUILD_BASE_COST} كريدت ويزيد حسب الحجم.\n\n"
        "عند نفاد الرصيد أثناء البناء يتوقف الوكيل ويطلب منك شحن رصيد أو دعوة أصدقاء."
    )
    send(uid, text, parse_mode="HTML")


def show_invite(uid):
    me = tg("getMe", {})
    username = me.get("username") or "ModeAgentBot"
    link = f"https://t.me/{username}?start=ref_{uid}"
    text = (
        f"🔗 <b>رابط دعوتك:</b>\n<code>{link}</code>\n\n"
        f"كل صديق يشترك عبر رابطك ويبدأ استخدام البوت → تحصل على <b>+{REFERRAL_CREDITS}</b> كريدت.\n"
        "النظام يرفض الإحالات الوهمية تلقائيًا."
    )
    send(uid, text, parse_mode="HTML")


def show_conversations(uid):
    """/slip — عرض المحادثات (آخر العناوين من التاريخ)."""
    with db() as c:
        rows = c.execute(
            """
            SELECT content, created FROM chat_history
            WHERE user_id=? AND role='user'
            ORDER BY created DESC LIMIT 12
            """,
            (uid,),
        ).fetchall()
    if not rows:
        send(uid, "لا توجد محادثات سابقة. ابدأ بكتابة طلبك.")
        return
    lines = ["📜 <b>آخر طلباتك:</b>\n"]
    for i, r in enumerate(rows, 1):
        preview = (r["content"] or "")[:60].replace("\n", " ")
        lines.append(f"{i}. {preview}…")
    lines.append("\nاستخدم /new لبدء محادثة جديدة نظيفة.")
    send(uid, "\n".join(lines), parse_mode="HTML")


# ───────────────────────────── كشف طلب مشروع ─────────────────────────────
PROJECT_KEYWORDS = re.compile(
    r"(بوت|مشروع|ابني|اصنع|سوي|اعمل|برنامج|سكربت|موقع|تطبيق|api|bot|project|create|build|make|website|script)",
    re.I,
)


def looks_like_project(text):
    t = (text or "").strip()
    if len(t) < 8:
        return False
    return bool(PROJECT_KEYWORDS.search(t))


def is_vague_project(text):
    """الطلب يبدو مشروعًا لكن وصفه غير كافٍ → نعرض استبيان."""
    t = (text or "").strip()
    if not looks_like_project(t):
        return False
    # لو قصير جدًا أو بدون تفاصيل كافية
    if len(t) < 45:
        return True
    detail_words = re.compile(
        r"(ميزات|مميزات|وظائف|أوامر|لوحة|ادمن|كريدت|اشتراك|قناة|دفع|صور|ملفات|مستخدمين|قاعدة|بيانات|api|webhook|زر|أزرار)",
        re.I,
    )
    return not bool(detail_words.search(t))


def send_project_survey(uid, original_text):
    """استبيان شفاف بأسئلة سريعة + أزرار."""
    with db() as c:
        c.execute(
            "INSERT OR REPLACE INTO pending_build(user_id, prompt, model, partial, created) VALUES(?,?,?,?,?)",
            (uid, original_text, user_prefs(uid)["model"], "survey", int(time.time())),
        )
    text = (
        "📋 <b>قبل ما أبدأ البناء، وضح لي بسرعة:</b>\n\n"
        "اختر نوع المشروع أو اضغط «فكرة أخرى» واكتب التفاصيل."
    )
    kb = {
        "inline_keyboard": [
            [
                {"text": "🤖 بوت تيليجرام", "callback_data": "survey:bot"},
                {"text": "🌐 موقع ويب", "callback_data": "survey:web"},
            ],
            [
                {"text": "🔌 API / سكربت", "callback_data": "survey:api"},
                {"text": "🛠️ أداة أخرى", "callback_data": "survey:tool"},
            ],
            [
                {"text": "✏️ فكرة أخرى / توضيح", "callback_data": "survey:custom"},
            ],
        ]
    }
    send(uid, text, kb, parse_mode="HTML")


def save_pending_build(uid, prompt, model, partial=""):
    with db() as c:
        c.execute(
            "INSERT OR REPLACE INTO pending_build(user_id, prompt, model, partial, created) VALUES(?,?,?,?,?)",
            (uid, prompt, model, partial, int(time.time())),
        )


def get_pending_build(uid):
    with db() as c:
        return c.execute("SELECT * FROM pending_build WHERE user_id=?", (uid,)).fetchone()


def clear_pending_build(uid):
    with db() as c:
        c.execute("DELETE FROM pending_build WHERE user_id=?", (uid,))


def do_build(uid, prompt, model, progress):
    """تنفيذ البناء مرة واحدة مع حماية من التكرار وإرسال الملفات مرة واحدة."""
    def on_progress(msg):
        if progress:
            progress.set(msg)

    reply, files, tools_used = run_agent(
        uid, prompt, model, progress_cb=on_progress, max_steps=BUILD_MAX_STEPS
    )

    cost = BUILD_BASE_COST + (tools_used * BUILD_PER_TOOL_COST)
    if wallet(uid) < cost:
        # نفد الكريدت أثناء/قبل الخصم
        save_pending_build(uid, prompt, model, partial=reply or "")
        if progress:
            progress.close()
        send(
            uid,
            "⚠️ <b>نفد رصيدك أثناء البناء.</b>\n\n"
            f"رصيدك الحالي: {wallet(uid)} كريدت\n"
            f"المطلوب تقريبًا: {cost} كريدت\n\n"
            f"• شارك رابط الدعوة: /invite  (+{REFERRAL_CREDITS} كريدت لكل إحالة)\n"
            f"• أو تواصل مع المطور للشراء: {DEV_CONTACT}\n\n"
            "بعد ما يصلك كريدت كافٍ اكتب:\n"
            "<b>فيكمل من حيث توقف</b>",
            parse_mode="HTML",
        )
        return

    if not charge_credits(uid, cost, f"بناء مشروع ({tools_used} أداة)"):
        save_pending_build(uid, prompt, model, partial=reply or "")
        if progress:
            progress.close()
        send(uid, "⚠️ تعذر خصم الكريدت. حاول لاحقًا أو استخدم /invite.")
        return

    clear_pending_build(uid)

    # إرسال الملفات مرة واحدة فقط
    file_payload = ""
    if files:
        if len(files) == 1:
            name, content = files[0]
            file_payload = name + content[:500]
            if not already_sent(uid, "file:" + file_payload):
                send_document(uid, name, content.encode("utf-8"), caption="📄 الملف الجاهز")
        else:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for name, content in files:
                    zf.writestr(name, content.encode("utf-8"))
            data = buf.getvalue()
            file_payload = hashlib.sha256(data).hexdigest()
            if not already_sent(uid, "zip:" + file_payload):
                send_document(
                    uid,
                    "project.zip",
                    data,
                    caption=f"📦 المشروع ({len(files)} ملف)",
                )

        how_to = (
            reply
            or "تم إنشاء الملفات.\n\n"
            "طريقة التشغيل:\n"
            "1. فك الضغط (لو zip)\n"
            "2. pip install -r requirements.txt (إن وجد)\n"
            "3. ضع التوكن/المفاتيح في .env أو المتغيرات البيئية\n"
            "4. شغّل الملف الرئيسي"
        )
        if progress:
            progress.finish(how_to)
        else:
            if not already_sent(uid, how_to):
                send(uid, how_to)
    else:
        msg = reply or "لم أتمكن من إنشاء ملفات. جرّب وصفًا أوضح."
        if progress:
            progress.finish(msg)
        else:
            if not already_sent(uid, msg):
                send(uid, msg)

    add_history(uid, "user", prompt)
    add_history(uid, "assistant", (reply or "")[:3000])


# ───────────────────────────── العمل الرئيسي ─────────────────────────────
def work(uid, text, media=None):
    # قفل مبني على DB (يعمل عبر نسخ Vercel)
    if not try_acquire_busy(uid, kind="work", ttl=200):
        # لا ترسل رسالة إضافية لو فيه طلب شغال — فقط تجاهل بهدوء أو رسالة واحدة
        return

    typing_start(uid)
    progress = None
    try:
        ensure_user(uid)
        if is_banned(uid) and not is_admin(uid):
            send(uid, "🚫 تم حظر استخدامك.")
            return
        if maintenance() and not is_admin(uid):
            send(uid, "🧰 البوت في وضع الصيانة. حاول لاحقًا.")
            return

        if media:
            send(uid, "📎 إرسال الملفات والوسائط غير مدعوم حاليًا.\nاكتب طلبك نصًا.")
            return

        text = (text or "").strip()
        if not text:
            return

        prefs = user_prefs(uid)
        model = prefs["model"]

        # استكمال بناء متوقف بعد شحن الكريدت
        low = text.replace(" ", "").replace("ـ", "")
        if "فيكملمنحيثتوقف" in low or text.strip() in ("فيكمل", "استمر", "كمل", "resume"):
            pending = get_pending_build(uid)
            if not pending:
                send(uid, "مفيش بناء متوقف حاليًا. اكتب طلب مشروع جديد.")
                return
            if wallet(uid) < BUILD_BASE_COST:
                send(
                    uid,
                    f"رصيدك لسه غير كافٍ ({wallet(uid)} كريدت).\n"
                    f"استخدم /invite أو تواصل مع {DEV_CONTACT}",
                )
                return
            progress = Progress(uid, "🛠️ جاري استكمال البناء…")
            do_build(uid, pending["prompt"], pending["model"] or model, progress)
            return

        if is_greeting(text) and len(text) <= 20:
            show_menu(uid)
            return

        is_project = looks_like_project(text)

        if is_project:
            if is_vague_project(text):
                send_project_survey(uid, text)
                return

            if wallet(uid) < BUILD_BASE_COST:
                save_pending_build(uid, text, model)
                send(
                    uid,
                    f"رصيدك غير كافٍ لبناء مشروع.\n"
                    f"الرصيد: {wallet(uid)} · الحد الأدنى: {BUILD_BASE_COST}\n\n"
                    f"• /invite  (+{REFERRAL_CREDITS} كريدت)\n"
                    f"• أو الشراء عبر المطور: {DEV_CONTACT}\n\n"
                    "بعد الشحن اكتب: <b>فيكمل من حيث توقف</b>",
                    parse_mode="HTML",
                )
                return

            progress = Progress(uid, "🛠️ جاري تجهيز المشروع…")
            do_build(uid, text, model, progress)
            return

        # محادثة عادية
        if wallet(uid) < CHAT_COST:
            send(uid, f"رصيدك غير كافٍ. رصيدك الحالي {wallet(uid)}.")
            return
        charge_credits(uid, CHAT_COST, "محادثة")

        progress = Progress(uid, "🤔 جاري التفكير…")

        history = get_history(uid, limit=8)
        messages = [{"role": "user", "content": SYSTEM_NOTE + "\n\n" + AGENT_SYSTEM}]
        for h in history:
            messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": text})

        try:
            content, _, _ = nokeep_stream(model, messages, tools=[], timeout=70)
            reply = (content or "").strip() or "لم أستطع توليد رد. جرّب مرة أخرى."
        except Exception:
            if progress:
                progress.close()
            raise

        if progress:
            progress.finish(reply)
        else:
            if not already_sent(uid, reply):
                send(uid, reply)

        add_history(uid, "user", text)
        add_history(uid, "assistant", reply[:3000])

    except Exception as e:
        log.warning("work failed type=%s msg=%s", type(e).__name__, str(e)[:200])
        try:
            if progress:
                progress.close()
            msg = str(e)[:350] if isinstance(e, RuntimeError) else "تعذر الاتصال بخدمة الذكاء الاصطناعي. حاول لاحقًا."
            if not already_sent(uid, "err:" + msg):
                send(uid, "⚠️ " + msg)
        except Exception:
            pass
    finally:
        typing_stop(uid)
        release_busy(uid)


def stop(uid):
    release_busy(uid)
    send(uid, "✅ تم إيقاف أي طلب جاري.")


# ───────────────────────────── الترحيب ─────────────────────────────
GREETING_WORDS = {
    "مرحبا", "مرحبين", "مرحبتين", "هلا", "سهلا", "وسهلا", "اهلا", "اهلين", "حياك", "حياكم",
    "السلام", "عليكم", "وعليكم", "سلام", "صباح", "مساء", "الخير", "النور", "صباحو", "منور",
    "نورت", "ازيك", "اخبارك", "شخبارك", "كيفك", "حالك", "الحمدلله", "hi", "hello", "hey",
    "السلام عليكم", "مرحبا بك", "اهلا وسهلا",
}


def is_greeting(text):
    """يُعتبر ترحيبًا فقط إذا كانت الرسالة قصيرة وكل كلماتها من قائمة الترحيب."""
    t = str(text or "").strip()
    if not t or len(t) > 40:
        return False
    tokens = re.findall(r"[\w\u0600-\u06FF]+", t.lower())
    if not tokens or len(tokens) > 5:
        return False
    return all(tok in GREETING_WORDS for tok in tokens)


# ───────────────────────────── Callback & Handle ─────────────────────────────
def callback(q):
    uid = q.get("from", {}).get("id")
    msg = q.get("message") or {}
    chat = msg.get("chat") or {}
    if not uid or chat.get("type") != "private" or chat.get("id") != uid:
        return
    try:
        tg("answerCallbackQuery", {"callback_query_id": q["id"]})
    except Exception:
        pass
    data = q.get("data", "")

    if data.startswith("adm:"):
        if not is_admin(uid):
            return
        a = data[4:]
        if a == "maintenance":
            with db() as c:
                old = c.execute("SELECT v FROM state WHERE k='maintenance'").fetchone()
                v = "0" if old and old["v"] == "1" else "1"
                c.execute("INSERT OR REPLACE INTO state VALUES('maintenance',?)", (v,))
            send(uid, "الصيانة " + ("مفعلة — الأدمن فقط" if v == "1" else "متوقفة."))
        elif a == "stats":
            with db() as c:
                n = c.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
                r = c.execute("SELECT COUNT(*) n FROM referrals").fetchone()["n"]
                cr = c.execute("SELECT COALESCE(SUM(credits),0) n FROM wallet").fetchone()["n"]
                banned = c.execute("SELECT COUNT(*) n FROM user_flags WHERE banned=1").fetchone()["n"]
            send(uid, f"📊 المستخدمون: {n}\nالمحظرون: {banned}\nالإحالات: {r}\nالكريدت: {cr}")
        elif a == "users":
            with db() as c:
                rows = c.execute(
                    """
                    SELECT u.id, COALESCE(w.credits,200) credits
                    FROM users u LEFT JOIN wallet w ON w.user_id=u.id
                    ORDER BY u.created DESC LIMIT 40
                    """
                ).fetchall()
            lines = [f"{r['id']} — {r['credits']} كريدت" for r in rows]
            send(uid, "👥 المستخدمون (آخر 40)\n" + "\n".join(lines))
        elif a in ("ban", "unban", "credit", "broadcast", "channel"):
            admin_prompt(uid, a)
        return

    if data.startswith("mdl:"):
        key = data[4:]
        if key == "custom":
            send(uid, "أرسل الأمر بهذا الشكل:\n/model اسم_الموديل\nمثال:\n/model deepseek-v4-1-flash-1017-uncensored")
            return
        try:
            model = AI_MODELS[int(key)]
        except (ValueError, IndexError):
            return
        save_pref(uid, "model", model)
        send(uid, f"✅ الموديل الحالي: {model}")
        return

    if data.startswith("survey:"):
        kind = data.split(":", 1)[1]
        pending = get_pending_build(uid)
        base = (pending["prompt"] if pending else "") or ""
        if kind == "custom":
            send(uid, "✏️ اكتب الآن وصف المشروع بالتفصيل (الميزات، الأوامر، هل فيه لوحة أدمن، كريدت، اشتراك قناة...).")
            return
        labels = {
            "bot": "بوت تيليجرام",
            "web": "موقع ويب",
            "api": "API / سكربت",
            "tool": "أداة برمجية",
        }
        label = labels.get(kind, "مشروع")
        prompt = f"{base}\n\nالنوع المطلوب: {label}. ابنِ الملفات كاملة جاهزة للتشغيل مع README وشرح."
        if wallet(uid) < BUILD_BASE_COST:
            save_pending_build(uid, prompt, user_prefs(uid)["model"])
            send(
                uid,
                f"رصيدك غير كافٍ.\nاستخدم /invite أو تواصل مع {DEV_CONTACT}\nثم اكتب: فيكمل من حيث توقف",
            )
            return
        if not try_acquire_busy(uid, kind="build", ttl=200):
            return
        try:
            progress = Progress(uid, "🛠️ جاري بناء المشروع…")
            do_build(uid, prompt, user_prefs(uid)["model"], progress)
        finally:
            release_busy(uid)
        return

    if data == "join:check":
        return


def dispatch(uid, text, media=None):
    if SERVERLESS:
        try:
            work(uid, text, media)
        except Exception as e:
            log.warning("dispatch failed type=%s", type(e).__name__)
        return
    try:
        pool.submit(work, uid, text, media)
    except Exception:
        send(uid, "⚠️ تعذر بدء الطلب؛ حاول مرة أخرى.")


def handle_allowed(update):
    if "callback_query" in update:
        if SERVERLESS:
            callback(update["callback_query"])
        else:
            callback_pool.submit(callback, update["callback_query"])
        return

    m = update.get("message") or {}
    chat = m.get("chat") or {}
    uid = (m.get("from") or {}).get("id")
    if not uid or chat.get("type") != "private" or chat.get("id") != uid:
        return

    txt = (m.get("text") or "").strip()
    if txt.startswith("/start"):
        bits = txt.split(maxsplit=1)
        referral_start(uid, bits[1] if len(bits) > 1 else "")
        ensure_user(uid)
        show_menu(uid)
        return

    media = m.get("voice") or m.get("document") or m.get("audio") or m.get("photo")
    if media:
        dispatch(uid, (m.get("caption") or "")[:4000], media)
        return

    if not txt:
        send(uid, "ابعت رسالتك نصًا.")
        return

    cmd = txt.split()[0].split("@")[0].lower()

    if cmd == "/admin":
        if is_admin(uid):
            admin_panel(uid)
        else:
            send(uid, "غير مصرح.")
        return

    if is_admin(uid) and admin_text(uid, txt):
        return

    if cmd in ("/start", "/help"):
        show_menu(uid)
    elif cmd == "/stop":
        if SERVERLESS:
            stop(uid)
        else:
            threading.Thread(target=stop, args=(uid,), daemon=True).start()
    elif cmd == "/new":
        clear_history(uid)
        send(uid, "🆕 محادثة جديدة. اكتب طلبك.")
    elif cmd == "/slip":
        show_conversations(uid)
    elif cmd == "/model":
        parts = txt.split(maxsplit=1)
        if len(parts) > 1:
            model = parts[1].strip()
            if model:
                save_pref(uid, "model", model)
                send(uid, f"✅ تم تغيير الموديل إلى:\n<code>{model}</code>", parse_mode="HTML")
                return
        show_model_menu(uid)
    elif cmd == "/balance":
        show_balance(uid)
    elif cmd == "/invite":
        show_invite(uid)
    elif cmd == "/img":
        send(uid, "توليد الصور غير مفعّل في هذه النسخة. ركّزنا على بناء المشاريع.")
    elif txt.startswith("/"):
        send(uid, "أمر غير معروف. اكتب /help")
    elif is_greeting(txt):
        show_menu(uid)
    else:
        dispatch(uid, txt[:6000])


# ───────────────────────────── قناة الاشتراك ─────────────────────────────
member_guard = threading.Lock()
member_cache = {}
MEMBER_TTL = 30


def channel_config():
    with db() as c:
        rows = {
            r["k"]: r["v"]
            for r in c.execute("SELECT k,v FROM state WHERE k IN ('channel_id','channel_url')")
        }
    cid = (rows.get("channel_id") or "").strip()
    if not cid:
        return None
    url = (rows.get("channel_url") or "").strip()
    if not url and cid.startswith("@"):
        url = "https://t.me/" + cid[1:]
    return {"id": cid, "url": url}


def channel_member(uid, force=False, channel=None):
    channel = channel if channel is not None else channel_config()
    if not channel:
        return True
    now = time.monotonic()
    with member_guard:
        expires = member_cache.get(uid, 0)
        if not force and expires > now:
            return True
    try:
        info = tg("getChatMember", {"chat_id": channel["id"], "user_id": uid}, timeout=(5, 12))
        if not isinstance(info, dict):
            return None
        state = info.get("status")
        allowed = state in ("creator", "administrator", "member") or (
            state == "restricted" and info.get("is_member") is True
        )
        with member_guard:
            if allowed:
                if len(member_cache) > 5000:
                    for key, expiry in list(member_cache.items()):
                        if expiry <= now:
                            member_cache.pop(key, None)
                    if len(member_cache) > 5000:
                        member_cache.clear()
                member_cache[uid] = now + MEMBER_TTL
            else:
                member_cache.pop(uid, None)
        return allowed
    except Exception as e:
        log.warning("membership check failed type=%s", type(e).__name__)
        return None


def show_join(uid, unavailable=False, channel=None):
    channel = channel if channel is not None else channel_config()
    text = (
        "⚠️ تعذر التحقق من اشتراكك حاليًا. حاول مرة أخرى بعد قليل."
        if unavailable
        else "📢 لاستخدام البوت، اشترك أولًا في قناتنا، ثم اضغط «تحققت من الاشتراك»."
    )
    rows = []
    if channel and channel.get("url"):
        rows.append([{"text": "📣 اشترك في القناة", "url": channel["url"]}])
    rows.append([{"text": "✅ تحققت من الاشتراك", "callback_data": "join:check"}])
    send(uid, text, {"inline_keyboard": rows})


def gate_update(update):
    try:
        q = update.get("callback_query")
        if q is not None:
            msg = q.get("message") or {}
            chat = msg.get("chat") or {}
            uid = (q.get("from") or {}).get("id")
        else:
            msg = update.get("message") or {}
            chat = msg.get("chat") or {}
            uid = (msg.get("from") or {}).get("id")
        if not uid or chat.get("type") != "private" or chat.get("id") != uid:
            return

        if q is None and (msg.get("text") or "").strip().split(" ", 1)[0].split("@")[0] == "/stop":
            handle_allowed(update)
            return

        verify = bool(q and q.get("data") == "join:check")
        if verify:
            try:
                tg("answerCallbackQuery", {"callback_query_id": q["id"]}, timeout=(3, 8))
            except Exception:
                pass

        channel = channel_config()
        if not channel:
            if verify:
                show_menu(uid)
            else:
                handle_allowed(update)
            return

        allowed = channel_member(uid, force=verify, channel=channel)
        if allowed is True:
            if verify:
                send(uid, "✅ تم التحقق من اشتراكك. أهلًا بك!")
                show_menu(uid)
            else:
                handle_allowed(update)
        else:
            if q is not None and not verify:
                try:
                    tg("answerCallbackQuery", {"callback_query_id": q["id"]}, timeout=(3, 8))
                except Exception:
                    pass
            show_join(uid, unavailable=allowed is None, channel=channel)
    except Exception as e:
        log.warning("membership gate failed type=%s", type(e).__name__)


def handle(update):
    if SERVERLESS:
        gate_update(update)
        return
    access_pool.submit(gate_update, update)


# ───────────────────────────── Webhook (Vercel) ─────────────────────────────
_webhook_ready = False
_webhook_guard = threading.Lock()


def claim_update(update_id):
    try:
        from vercel.cache import get_cache
        cache = get_cache()
        key = "tg-update:" + str(update_id)
        if cache.get(key):
            return False
        cache.set(key, 1, {"ttl": 900})
        return True
    except Exception:
        return None


def process_webhook_update(update):
    global _webhook_ready
    with _webhook_guard:
        if not _webhook_ready:
            init()
            _webhook_ready = True
    update_id = update.get("update_id")
    if isinstance(update_id, int):
        if claim_update(update_id) is False:
            log.info("duplicate update %s skipped (cache)", update_id)
            return "duplicate"
        now = int(time.time())
        with db() as c:
            c.execute("DELETE FROM webhook_updates WHERE at<?", (now - 86400,))
            cur = c.execute(
                "INSERT OR IGNORE INTO webhook_updates(update_id, at) VALUES(?,?)",
                (update_id, now),
            )
            if cur.rowcount == 0:
                log.info("duplicate update %s skipped", update_id)
                return "duplicate"
        log.info("handling update %s", update_id)
    handle(update)
    return "handled"


def webhook_setup(url=None, secret=None):
    init()
    target = (
        url
        or os.environ.get("TELEGRAM_WEBHOOK_URL")
        or ((_SELF + "/api/telegram/webhook") if _SELF else "")
    ).strip()
    if not target:
        raise RuntimeError("TELEGRAM_WEBHOOK_URL غير محدد.")
    secret = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "") if secret is None else secret
    payload = {"url": target, "allowed_updates": ["message", "callback_query"]}
    if secret:
        payload["secret_token"] = secret
    return tg("setWebhook", payload)


def main():
    init()
    me = tg("getMe", {})
    log.info("Bot ready @%s", me.get("username", ""))
    wh = tg("getWebhookInfo", {})
    if wh.get("url"):
        raise RuntimeError("Webhook configured; refusing to remove it automatically")
    with db() as c:
        r = c.execute("SELECT v FROM state WHERE k='offset'").fetchone()
        offset = int(r["v"]) if r else 0
    while True:
        try:
            data = tg(
                "getUpdates",
                {"offset": offset, "timeout": 25, "allowed_updates": ["message", "callback_query"]},
                timeout=35,
            )
            try:
                boot_id = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
                pulse = Path(STATE, "poll.heartbeat.tmp")
                pulse.write_text(boot_id + " " + str(time.monotonic()))
                os.chmod(pulse, 0o600)
                os.replace(pulse, Path(STATE, "poll.heartbeat"))
            except OSError:
                pass
            for u in data:
                try:
                    handle(u)
                except Exception as e:
                    log.warning("update handling failed type=%s", type(e).__name__)
                offset = u["update_id"] + 1
                with db() as c:
                    c.execute("INSERT OR REPLACE INTO state VALUES('offset',?)", (str(offset),))
        except Exception as e:
            log.warning("poll failed type=%s", type(e).__name__)
            time.sleep(5)


if __name__ == "__main__":
    main()
