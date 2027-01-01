#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""نقطة الدخول الوحيدة للمشروع على Vercel.

Vercel بيشغّل Flask كـ Framework Preset من ملف واحد، فكل الطلبات بتوصل هنا:

  /api/signup, /api/restore, /api/heartbeat ...  → sarvam_api.py (خدمة الحسابات)
  /api/call, /api/stream, /api/endpoints ...     → mode_api_server.py (واجهة Mode)
  /api/telegram/webhook                          → bot.py (بوت تيليجرام عبر Webhook)
  /, /health                                     → تعريف الخدمة وفحص الصحة

الملف ما بيغيّرش أي منطق: هو مجرد موجّه (Router) بين التطبيقات الثلاثة اللي كانت
شغّالة على بورتات مختلفة (8801 / 8802 / 8803).
"""
import hmac
import io
import json
import logging
import os
import queue
import sys
import threading
import time
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# Vercel: إنشاء الحساب كله (بريد مؤقت + كود + تسجيل + JWT) لازم يخلص جوه مدة الدالة،
# فالانتظار الافتراضي للكود بيبقى أقصر ومحدود. يمكن تغييره من متغيرات البيئة.
if os.environ.get("VERCEL") == "1":
    os.environ.setdefault("SARVAM_OTP_TIMEOUT", "100")
    os.environ.setdefault("SARVAM_OTP_RETRIES", "2")

from flask import Flask, jsonify, request
from requests.structures import CaseInsensitiveDict
from requests.utils import get_encoding_from_headers
from werkzeug.exceptions import MethodNotAllowed, NotFound
import requests

import mode_api_server as mode_api
import sarvam_api as accounts

log = logging.getLogger("mode-vercel")

# ------------------------------------------------------------------
# المسارات الخاصة بالمشروع (صفحة تعريف، صحة، Webhook البوت)
# ------------------------------------------------------------------
local_app = Flask("mode_vercel_local")

_bot_module = None


def _bot():
    """تحميل bot.py عند أول طلب تيليجرام فقط (باقي الطلبات ما بتحمّلوش)."""
    global _bot_module
    if _bot_module is None:
        import bot as bot_module

        bot_module.INPROCESS = inprocess_call
        _bot_module = bot_module
    return _bot_module


# ------------------------------------------------------------------
# نداء الخدمات الداخلية (Mode / Accounts) جوه نفس العملية بدون رحلة HTTPS
# ------------------------------------------------------------------
class _PipeRaw(io.RawIOBase):
    """ملف شبه حقيقي بيقرأ جسم الرد من تطبيق WSGI شغّال في thread تاني."""

    def __init__(self, chunks, timeout):
        self._chunks = chunks
        self._timeout = timeout
        self._eof = False

    def readable(self):
        return True

    def read(self, size=-1):
        if self._eof:
            return b""
        try:
            item = self._chunks.get(timeout=self._timeout)
        except queue.Empty:
            raise requests.exceptions.ReadTimeout("in-process call timed out")
        if item is None:
            self._eof = True
            return b""
        if isinstance(item, BaseException):
            self._eof = True
            raise item
        return item


def inprocess_call(method, url, **kwargs):
    """ينفّذ طلب على تطبيق المشروع نفسه جوه نفس الدالة ويرجّع requests.Response."""
    timeout = kwargs.get("timeout") or (10, 120)
    if isinstance(timeout, (int, float)):
        read_timeout = float(timeout)
    else:
        read_timeout = float(timeout[1] or timeout[0] or 120)
    parts = urlsplit(url)
    headers = dict(kwargs.get("headers") or {})
    body = kwargs.get("data")
    if kwargs.get("json") is not None:
        body = json.dumps(kwargs["json"]).encode("utf-8")
        headers.setdefault("Content-Type", "application/json")
    if isinstance(body, str):
        body = body.encode("utf-8")
    body = body or b""
    environ = {
        "REQUEST_METHOD": method.upper(),
        "PATH_INFO": parts.path or "/",
        "QUERY_STRING": parts.query,
        "SERVER_NAME": parts.hostname or "localhost",
        "SERVER_PORT": "443",
        "SERVER_PROTOCOL": "HTTP/1.1",
        "wsgi.version": (1, 0),
        "wsgi.url_scheme": "https",
        "wsgi.input": io.BytesIO(body),
        "wsgi.errors": sys.stderr,
        "wsgi.multithread": True,
        "wsgi.multiprocess": False,
        "wsgi.run_once": False,
        "CONTENT_LENGTH": str(len(body)),
        "HTTP_HOST": parts.netloc,
        "REMOTE_ADDR": "127.0.0.1",
    }
    for key, value in headers.items():
        if key.lower() == "content-type":
            environ["CONTENT_TYPE"] = str(value)
            continue
        if key.lower() == "content-length":
            continue
        environ["HTTP_" + key.upper().replace("-", "_")] = str(value)

    chunks = queue.Queue(maxsize=256)
    started = threading.Event()
    state = {}

    def start_response(status, response_headers, exc_info=None):
        state["status"] = status
        state["headers"] = response_headers
        started.set()

    def run():
        try:
            result = app(environ, start_response)
            try:
                for chunk in result:
                    if chunk:
                        chunks.put(chunk)
            finally:
                close = getattr(result, "close", None)
                if close:
                    close()
        except BaseException as e:  # noqa: BLE001 - passed to the caller below
            if not started.is_set():
                state["error"] = e
            chunks.put(e if isinstance(e, Exception) else None)
        finally:
            chunks.put(None)

    threading.Thread(target=run, name="inprocess-wsgi", daemon=True).start()
    if not started.wait(read_timeout):
        if "error" in state:
            raise state["error"]
        raise requests.exceptions.ReadTimeout("in-process call timed out")

    response = requests.Response()
    response.status_code = int(state["status"].split()[0])
    response.reason = state["status"].split(" ", 1)[1] if " " in state["status"] else ""
    response.headers = CaseInsensitiveDict(dict(state["headers"]))
    response.encoding = get_encoding_from_headers(response.headers)
    response.url = url
    response.request = requests.Request(method, url).prepare()
    response.raw = _PipeRaw(chunks, read_timeout)
    return response


@local_app.get("/")
def index():
    return jsonify({
        "service": "Mode Agent Bot (Vercel)",
        "services": {
            "mode_api": "mode_api_server.py — /api/call, /api/stream, /api/endpoints",
            "accounts": "sarvam_api.py — /api/signup, /api/restore, /api/heartbeat",
            "telegram": "bot.py — POST /api/telegram/webhook",
        },
        "health": "/health",
        "setup": "GET /api/telegram/setup (بعد ضبط متغيرات البيئة)",
    })


@local_app.get("/health")
def health():
    from datetime import datetime, timezone

    required = ["TELEGRAM_BOT_TOKEN", "MODE_BOT_INTERNAL_SECRET", "MODE_SHARED_PASSWORD",
                "MODE_ENCRYPTION_KEY", "TELEGRAM_WEBHOOK_SECRET"]
    missing = [name for name in required if not os.environ.get(name)]
    return jsonify({
        "ok": True,
        "service": "Mode Agent Bot (Vercel)",
        "apps": {"mode_api": True, "accounts": True, "telegram": _bot_module is not None},
        "missing_env": missing,
        "time": datetime.now(timezone.utc).isoformat(),
    })


@local_app.post("/api/telegram/webhook")
def telegram_webhook():
    """تيليجرام بيبعت التحديثات هنا. الرد لازم يكون سريع والحالة 200."""
    secret = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "")
    if secret:
        supplied = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not hmac.compare_digest(secret.encode("utf-8"), supplied.encode("utf-8")):
            return jsonify({"ok": False, "error": "forbidden"}), 403
    update = request.get_json(silent=True)
    if not isinstance(update, dict) or not update:
        return jsonify({"ok": True})
    # نرد على تيليجرام فورًا ونسلّم الشغل لنسخة تانية من الدالة، عشان تيليجرام ما يعيدش
    # إرسال نفس التحديث (وده اللي كان بيخلي الرد يوصل أكتر من مرة).
    if _hand_off(update):
        return jsonify({"ok": True})
    try:
        _bot().process_webhook_update(update)
    except Exception as e:
        log.warning("telegram webhook failed type=%s", type(e).__name__)
    return jsonify({"ok": True})


def _self_base():
    host = (os.environ.get("VERCEL_PROJECT_PRODUCTION_URL") or os.environ.get("VERCEL_URL") or "").strip("/")
    return ("https://" + host) if host else ""


def _hand_off(update):
    """يشغّل التحديث في استدعاء منفصل ويَرجع True لو التسليم نجح."""
    base = _self_base()
    if not base:
        return False
    secret = os.environ.get("MODE_BOT_INTERNAL_SECRET", "")
    try:
        response = requests.post(
            base + "/api/telegram/process",
            json=update,
            headers={"X-Mode-Bot-Secret": secret},
            timeout=(3, 3),
        )
        return response.status_code == 200
    except requests.exceptions.ReadTimeout:
        # النسخة التانية بدأت شغل وبقت شغّالة — الرد اتأخر بس الشغل ماشي.
        return True
    except Exception:
        return False


@local_app.post("/api/telegram/process")
def telegram_process():
    """معالجة تحديث واحد (بتتنادى من webhook أو من عندنا مباشرة)."""
    expected = os.environ.get("MODE_BOT_INTERNAL_SECRET", "")
    supplied = request.headers.get("X-Mode-Bot-Secret", "")
    if not expected or not hmac.compare_digest(expected.encode("utf-8"), supplied.encode("utf-8")):
        return jsonify({"ok": False, "error": "forbidden"}), 403
    update = request.get_json(silent=True)
    if not isinstance(update, dict) or not update:
        return jsonify({"ok": True})
    try:
        _bot().process_webhook_update(update)
    except Exception as e:
        log.warning("telegram process failed type=%s", type(e).__name__)
    return jsonify({"ok": True})


def _setup_allowed():
    expected = os.environ.get("MODE_BOT_INTERNAL_SECRET", "")
    supplied = request.headers.get("X-Mode-Bot-Secret") or request.args.get("secret", "")
    return bool(expected) and hmac.compare_digest(expected.encode("utf-8"), supplied.encode("utf-8"))


@local_app.route("/api/telegram/setup", methods=["GET", "POST"])
def telegram_setup():
    """تسجيل رابط الـ Webhook عند تيليجرام (مرة واحدة بعد كل نشر)."""
    if not _setup_allowed():
        return jsonify({"ok": False, "error": "forbidden"}), 403
    try:
        result = _bot().webhook_setup()
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)[:300]}), 500
    return jsonify({"ok": True, "webhook": result})


@local_app.route("/api/telegram/status", methods=["GET", "POST"])
def telegram_status():
    """معلومات الـ Webhook الحالي من تيليجرام."""
    if not _setup_allowed():
        return jsonify({"ok": False, "error": "forbidden"}), 403
    try:
        return jsonify({"ok": True, "webhook": _bot().tg("getWebhookInfo", {})})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)[:300]}), 500


@local_app.route("/api/telegram/selftest", methods=["GET", "POST"])
def telegram_selftest():
    """فحص اتصال إنشاء الحسابات من داخل الدالة (بدون إنشاء أي حساب)."""
    if not _setup_allowed():
        return jsonify({"ok": False, "error": "forbidden"}), 403
    import sarvam_signup as sv

    checks = {}
    targets = (
        ("duckmail", "https://api.duckmail.sbs/domains"),
        ("mail.tm", "https://api.mail.tm/domains"),
        ("mail.gw", "https://api.mail.gw/domains"),
        ("sarvam_registration", sv.KRATOS_BASE + "/identity/self-service/registration/api"),
    )
    for name, url in targets:
        started = time.time()
        try:
            status, data = sv.http_json("GET", url, timeout=20)
            checks[name] = {"status": status, "seconds": round(time.time() - started, 1)}
        except Exception as e:
            checks[name] = {"error": (type(e).__name__ + ": " + str(e))[:160],
                            "seconds": round(time.time() - started, 1)}
    try:
        import certifi
        ca_bundle = certifi.where()
    except Exception:
        ca_bundle = ""
    return jsonify({"ok": True, "checks": checks, "ca_bundle": ca_bundle,
                    "otp_timeout": sv.OTP_TIMEOUT})


# ------------------------------------------------------------------
# الموجّه: كل تطبيق بياخد المسارات اللي هو مسجّلها بنفسه
# ------------------------------------------------------------------
def _match(app, path, method):
    try:
        app.url_map.bind("").match(path, method=method)
        return "ok"
    except MethodNotAllowed:
        return "method"
    except NotFound:
        return "none"


class _Router:
    """WSGI middleware بيوزّع الطلب على التطبيق الصح من غير ما يغيّر مساره."""

    def __call__(self, environ, start_response):
        path = environ.get("PATH_INFO") or "/"
        method = environ.get("REQUEST_METHOD", "GET")
        if path in ("/", "/health") or path.startswith("/api/telegram/"):
            return local_app.wsgi_app(environ, start_response)
        if _match(accounts.app, path, method) != "none":
            return accounts.app.wsgi_app(environ, start_response)
        return mode_api.app.wsgi_app(environ, start_response)


app = Flask(__name__)
app.wsgi_app = _Router()
