#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""نقطة الدخول الوحيدة للمشروع على Vercel.

Vercel بيشغّل Flask كـ Framework Preset من ملف واحد، فكل الطلبات بتوصل هنا:

  POST /api/telegram/webhook   → تيليجرام (بيرد 200 فورًا وبيسلّم الشغل لـ process)
  POST /api/telegram/process   → تنفيذ التحديث فعليًا (محمي بسر داخلي)
  GET  /api/telegram/setup     → تسجيل رابط الـ Webhook عند تيليجرام
  GET  /api/telegram/status    → معلومات الـ Webhook الحالية
  GET  /, /health              → تعريف الخدمة وفحص الصحة
"""
import hashlib
import hmac
import logging
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from flask import Flask, jsonify, request
import requests

log = logging.getLogger("mode-vercel")

# بصمة النسخة: تظهر في /health عشان نتأكد إن النشر الجديد هو اللي شغّال.
BUILD = "2027-01-02-v2.1-nokeep-fix"

app = Flask(__name__)

_bot_module = None


def _bot():
    """تحميل bot.py عند أول طلب تيليجرام فقط (باقي الطلبات ما بتحمّلوش)."""
    global _bot_module
    if _bot_module is None:
        import bot as bot_module

        _bot_module = bot_module
    return _bot_module


def _internal_secret():
    """سر النداء الداخلي: من البيئة، أو مشتق من توكن البوت لو المتغير مش موجود."""
    secret = os.environ.get("MODE_BOT_INTERNAL_SECRET", "")
    if secret:
        return secret
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        return ""
    return hmac.new(token.encode("utf-8"), b"mode-bot-internal", hashlib.sha256).hexdigest()


def _same(value, expected):
    if not expected:
        return False
    return hmac.compare_digest(expected.encode("utf-8"), str(value).encode("utf-8"))


def _setup_allowed():
    expected = os.environ.get("MODE_BOT_INTERNAL_SECRET", "")
    supplied = request.headers.get("X-Mode-Bot-Secret") or request.args.get("secret", "")
    return _same(supplied, expected)


def _self_bases():
    hosts = [os.environ.get("VERCEL_PROJECT_PRODUCTION_URL", ""), os.environ.get("VERCEL_URL", "")]
    bases = []
    for host in hosts:
        host = (host or "").strip("/")
        if host and ("https://" + host) not in bases:
            bases.append("https://" + host)
    return bases


def _wait_until():
    """دالة waitUntil بتاعة Vercel (لو متاحة) عشان نكمّل الشغل بعد الرد على تيليجرام."""
    try:
        from vercel.cache.context import get_context
        return get_context().wait_until
    except Exception:
        return None


async def _run_update(update):
    import asyncio
    await asyncio.to_thread(_bot().process_webhook_update, update)


@app.get("/")
def index():
    return jsonify({
        "build": BUILD,
        "service": "Mode Agent Bot (Vercel)",
        "telegram": "POST /api/telegram/webhook",
        "health": "/health",
        "setup": "GET /api/telegram/setup?secret=<MODE_BOT_INTERNAL_SECRET>",
    })


@app.get("/health")
def health():
    from datetime import datetime, timezone

    required = ["TELEGRAM_BOT_TOKEN", "TELEGRAM_WEBHOOK_SECRET", "MODE_BOT_INTERNAL_SECRET"]
    missing = [name for name in required if not os.environ.get(name)]
    return jsonify({
        "ok": True,
        "build": BUILD,
        "service": "Mode Agent Bot (Vercel)",
        "bot_loaded": _bot_module is not None,
        "wait_until": _wait_until() is not None,
        "missing_env": missing,
        "time": datetime.now(timezone.utc).isoformat(),
    })


def _hand_off(update):
    """يشغّل التحديث في استدعاء منفصل ويَرجع True لو التسليم نجح."""
    headers = {"X-Mode-Bot-Secret": _internal_secret()}
    bypass = os.environ.get("VERCEL_AUTOMATION_BYPASS_SECRET", "")
    if bypass:
        headers["x-vercel-protection-bypass"] = bypass
        headers["x-vercel-set-bypass-cookie"] = "true"
    for base in _self_bases():
        try:
            response = requests.post(
                base + "/api/telegram/process",
                json=update,
                headers=headers,
                timeout=(3, 3),
            )
            if response.status_code == 200:
                return True
            log.warning("hand-off to %s answered %s", base, response.status_code)
        except requests.exceptions.ReadTimeout:
            # النسخة التانية بدأت شغل وبقت شغّالة — الرد اتأخر بس الشغل ماشي.
            return True
        except Exception as e:
            log.warning("hand-off to %s failed type=%s", base, type(e).__name__)
    return False


@app.post("/api/telegram/webhook")
def telegram_webhook():
    """تيليجرام بيبعت التحديثات هنا. الرد لازم يكون سريع والحالة 200."""
    secret = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "")
    if secret:
        supplied = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not _same(supplied, secret):
            return jsonify({"ok": False, "error": "forbidden"}), 403
    update = request.get_json(silent=True)
    if not isinstance(update, dict) or not update:
        return jsonify({"ok": True})
    # نرد على تيليجرام فورًا (200) والشغل يكمّل بعده:
    # 1) عن طريق waitUntil بتاعة Vercel — الشغل يكمّل في نفس الاستدعاء بعد الرد.
    # 2) وإلا نسلّمه لاستدعاء تاني /api/telegram/process.
    # 3) وإلا نعالجه هنا (وده اللي بيخلي تيليجرام يعيد الإرسال لو اتأخر → ردود متكررة).
    wait_until = _wait_until()
    if wait_until is not None:
        coroutine = _run_update(update)
        try:
            wait_until(coroutine)
            return jsonify({"ok": True})
        except Exception as e:
            coroutine.close()
            log.warning("waitUntil failed type=%s", type(e).__name__)
    if _hand_off(update):
        return jsonify({"ok": True})
    try:
        _bot().process_webhook_update(update)
    except Exception as e:
        log.warning("telegram webhook failed type=%s", type(e).__name__)
    return jsonify({"ok": True})


@app.post("/api/telegram/process")
def telegram_process():
    """معالجة تحديث واحد (بتتنادى من الـ webhook أو من عندنا مباشرة)."""
    supplied = request.headers.get("X-Mode-Bot-Secret", "")
    if not _same(supplied, _internal_secret()):
        return jsonify({"ok": False, "error": "forbidden"}), 403
    update = request.get_json(silent=True)
    if not isinstance(update, dict) or not update:
        return jsonify({"ok": True})
    try:
        _bot().process_webhook_update(update)
    except Exception as e:
        log.warning("telegram process failed type=%s", type(e).__name__)
    return jsonify({"ok": True})


@app.route("/api/telegram/setup", methods=["GET", "POST"])
def telegram_setup():
    """تسجيل رابط الـ Webhook عند تيليجرام (مرة واحدة بعد كل نشر)."""
    if not _setup_allowed():
        return jsonify({"ok": False, "error": "forbidden"}), 403
    try:
        result = _bot().webhook_setup()
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)[:300]}), 500
    return jsonify({"ok": True, "webhook": result})


@app.route("/api/telegram/status", methods=["GET", "POST"])
def telegram_status():
    """معلومات الـ Webhook الحالي من تيليجرام."""
    if not _setup_allowed():
        return jsonify({"ok": False, "error": "forbidden"}), 403
    try:
        return jsonify({"ok": True, "webhook": _bot().tg("getWebhookInfo", {})})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)[:300]}), 500
