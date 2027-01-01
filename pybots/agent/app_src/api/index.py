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
import logging
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from flask import Flask, jsonify, request
from werkzeug.exceptions import MethodNotAllowed, NotFound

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

        _bot_module = bot_module
    return _bot_module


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

    return jsonify({
        "ok": True,
        "service": "Mode Agent Bot (Vercel)",
        "apps": {"mode_api": True, "accounts": True, "telegram": _bot_module is not None},
        "time": datetime.now(timezone.utc).isoformat(),
    })


@local_app.post("/api/telegram/webhook")
def telegram_webhook():
    """تيليجرام بيبعت التحديثات هنا. الرد لازم يكون سريع والحالة 200."""
    secret = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "")
    if secret:
        supplied = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not hmac.compare_digest(secret, supplied):
            return jsonify({"ok": False, "error": "forbidden"}), 403
    update = request.get_json(silent=True)
    if not isinstance(update, dict) or not update:
        return jsonify({"ok": True})
    try:
        _bot().process_webhook_update(update)
    except Exception as e:
        log.warning("telegram webhook failed type=%s", type(e).__name__)
    return jsonify({"ok": True})


def _setup_allowed():
    expected = os.environ.get("MODE_BOT_INTERNAL_SECRET", "")
    supplied = request.headers.get("X-Mode-Bot-Secret") or request.args.get("secret", "")
    return bool(expected) and hmac.compare_digest(expected, supplied)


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
