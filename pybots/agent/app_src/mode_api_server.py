#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mode_api_server.py — كل الـ 127 نقطة اتصال لتطبيق Mode (Sarvam)
==================================================================
بتشتغل بالتوكن بتاعك (JWT أو session) بدون أي مفتاح.

المصادقة: أحد هذين الهيدرين مع كل طلب:
  Authorization: Bearer <jwt>
  X-Session-Token: ory_st_...     ← بيتحوّل JWT أوتوماتيك

ثلاث طبقات:

1) عام — يغطي كل الـ 127 نقطة:
   POST /api/call          {service, method, path, params?, body?, headers?, stream?}
   POST /api/stream        {service, method, path, params?, body?}   → SSE proxy
   GET  /api/endpoints     جدول الـ 127 نقطة
   GET  /api/services      الخدمات المتاحة
   GET  /api/ws-urls       روابط WebSocket

2) مسمّى — أهم العمليات بعميل جاهز (chat + auth + kratos + gate + campaigns + indus)

3) استريم — بث المحادثة كامل:
   POST /api/chat/stream   بث SSE مباشر للرسالة
   POST /api/stream/proxy  بث عام لأي مسار SSE
"""
import os
import sys
import json
import time
import uuid
import csv
import traceback
from datetime import datetime, timezone
from typing import Any

import httpx
from flask import Flask, request, jsonify, Response, stream_with_context

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.environ.get("LOG_FILE", os.path.join(BASE_DIR, "activity.log"))
ENDPOINTS_CSV = os.environ.get("ENDPOINTS_CSV", os.path.join(BASE_DIR, "mode_api_endpoints.csv"))

# ----------------------------- خدمات Mode -----------------------------
SERVICES = {
    "auth": "https://auth.sarvam.ai",          # org service: me/orgs/workspaces/members
    "kratos": "https://login.sarvam.ai/identity",  # self-service/sessions/settings
    "gate": "https://gate.sarvam.ai",          # invite/devices/migration
    "campaigns": "https://campaigns.sarvam.ai",  # eligibility/redeem
    "indus": "https://indus.sarvam.ai",        # agents/collections/skills/crons/artifacts
    "chat": "https://chat.sarvamclaw.sarvam.ai",  # conversations/messages/stream/speech
    # idp = مزوّدو الهوية الخارجيون (Apple/Google) — URLs مباشرة، مش تابعة لسارفام
    "idp": "https://appleid.apple.com",            # apple authorize / google revoke (مسارات كاملة)
}

CHAT = SERVICES["chat"]
AUTH = SERVICES["auth"]
KRATOS = SERVICES["kratos"]
# سيرفر الحسابات بتاعنا (بورت 8801)
ACC = os.environ.get("MODE_ACCOUNTS_URL", "http://127.0.0.1:8801")


def _log(event: str, extra: dict | None = None):
    # Privacy: do not retain application request metadata on disk.
    return


def _client_ip():
    return (request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            or request.remote_addr or "")


@app.before_request
def _guard():
    if request.path not in ("/", "/health"):
        _log("request", {"ip": _client_ip(), "path": request.path,
                         "method": request.method})
    return None


def _err(status: int, msg, code=None):
    body = {"ok": False, "error": msg}
    if code:
        body["code"] = code
    return jsonify(body), status


def _body():
    return request.get_json(silent=True) or {}


# ----------------------------- التوكن -----------------------------
def _resolve_jwt(require=True):
    """يرجّع (jwt, session_or_None). يدعم Bearer أو session token."""
    auth = request.headers.get("Authorization", "")
    jwt = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
    session = (request.headers.get("X-Session-Token") or
               request.headers.get("X-Kratos-Session") or "").strip()
    b = {}
    try:
        b = _body()
    except Exception:
        pass
    if not jwt:
        jwt = (b.get("jwt") or "").strip() if isinstance(b, dict) else ""
    if not session:
        session = (b.get("session_token") or "").strip() if isinstance(b, dict) else ""
    if not jwt and session:
        try:
            jwt = _session_to_jwt(session)
        except Exception as e:
            raise RuntimeError("session token غير صالح أو منتهي: %s" % e)
    if require and not jwt:
        raise RuntimeError("محتاج Authorization: Bearer <jwt> أو X-Session-Token")
    return jwt, session


def _session_to_jwt(session_token: str) -> str:
    with _httpx(20) as c:
        r = c.post(AUTH + "/api/v2/auth/jwt",
                   headers={"X-Session-Token": session_token,
                            "Accept": "application/json",
                            "Content-Type": "application/json"},
                   json={})
    if r.status_code != 200:
        raise RuntimeError("HTTP %s" % r.status_code)
    d = r.json()
    tok = d.get("token")
    if not tok:
        raise RuntimeError("رد غير متوقع")
    return tok


# ملاحظة: الـ User-Agent القديم "ktor-client" كان سارڤام بيقطع الاتصال
# بيه أثناء بناء التطبيقات (write_file كبير). الـ UA بتاع المتصفح
# بيكمل من غير مشاكل — اتأكدنا من ده باتصال مباشر كامل (2354 حدث، DONE).
APP_DEFAULT_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"),
    "x-app-version": "1.1.7",
    "x-app-version-code": "10107000",
    "x-platform": "mobile",
    "x-os": "android",
    "Origin": "https://chat.sarvamclaw.sarvam.ai",
    "Referer": "https://chat.sarvamclaw.sarvam.ai/",
}


def _mode_headers(jwt: str | None, login_id: str | None = None,
                  sse: bool = False, extra: dict | None = None) -> dict:
    h = dict(APP_DEFAULT_HEADERS)
    h["Accept"] = "text/event-stream" if sse else "application/json"
    if jwt:
        h["Authorization"] = "Bearer " + jwt
    if login_id:
        h["X-Login-Id"] = login_id
    if extra:
        h.update({k: v for k, v in extra.items() if v is not None})
    return h


# ===== PERFORMANCE: shared keep-alive clients (connection pooling) =====
import threading as _threading
_pool_lock = _threading.Lock()
_pools = {}

def _httpx(timeout=30.0, read=None):
    """عميل مشترك مع connection pool — يمنع handshake TLS جديد كل طلب."""
    key = (float(timeout), float(read or timeout))
    with _pool_lock:
        cli = _pools.get(key)
        if cli is None or cli.is_closed:
            cli = httpx.Client(
                timeout=httpx.Timeout(key[0], read=key[1]),
                follow_redirects=True,
                limits=httpx.Limits(max_keepalive_connections=32,
                                    max_connections=64,
                                    keepalive_expiry=120.0),
                http2=False,
            )
            _pools[key] = cli
        return _SharedCtx(cli)


class _SharedCtx:
    """context manager بيرجع Client مشترك من غير ما يقفله عند الخروج."""
    __slots__ = ("_c",)
    def __init__(self, c): self._c = c
    def __enter__(self): return self._c
    def __exit__(self, *a): return False
    # delegation مباشر لو حد نادى الدالة بدون with
    def __getattr__(self, name): return getattr(self._c, name)

# ===== PERFORMANCE: TTL cache للطلبات الثابتة (me, orgs...) =====
_cache_lock = _threading.Lock()
_cache_store = {}

def _cache_get(key):
    with _cache_lock:
        item = _cache_store.get(key)
        if not item:
            return None
        val, exp = item
        if time.time() > exp:
            _cache_store.pop(key, None)
            return None
        return val

def _cache_set(key, val, ttl):
    with _cache_lock:
        if len(_cache_store) > 500:   # حد أقصى
            _cache_store.clear()
        _cache_store[key] = (val, time.time() + ttl)


# ============================================================
# مراقب الذاكرة — السيرفر 458MB، mode-api لازم يفضل تحت 150MB
# ============================================================
def log_note(msg):
    try:
        print("[mem] " + str(msg), flush=True)
    except Exception:
        pass

_MEM_SOFT_LIMIT_MB = int(os.environ.get("MODE_MEM_SOFT_MB", "150"))

def _rss_mb() -> float:
    """مستهلك الذاكرة الحالي (RSS) بالميجا."""
    try:
        with open("/proc/self/status", "r") as f:
            for ln in f:
                if ln.startswith("VmRSS:"):
                    return int(ln.split()[1]) / 1024.0
    except Exception:
        pass
    return 0.0

def _purge_caches():
    """يفرّغ كل الكاشات غير الحرجة."""
    freed = 0
    try:
        with _cache_lock:
            freed += len(_cache_store)
            _cache_store.clear()
    except Exception:
        pass
    try:
        with _OWN_LOCK:
            freed += len(_CONV_OWNER_CACHE)
            _CONV_OWNER_CACHE.clear()
    except Exception:
        pass
    try:
        import gc as _gc
        _gc.collect()
    except Exception:
        pass
    log_note("purged %d cached items (rss=%.0fMB)" % (freed, _rss_mb()))

def _mem_watchdog():
    """Thread خلفي: كل 30 ثانية يفحص الذاكرة ويفرّغ الكاشات لو زادت."""
    import time as _t
    while True:
        _t.sleep(30)
        try:
            rss = _rss_mb()
            if rss > _MEM_SOFT_LIMIT_MB:
                _purge_caches()
            # gc دوري كل دقيقتين حتى لو الذاكرة كويسة
            if int(_t.time()) % 120 < 30:
                import gc as _gc
                _gc.collect(0)
        except Exception:
            pass

def _start_watchdog():
    try:
        t = _threading.Thread(target=_mem_watchdog, daemon=True, name="mem-watchdog")
        t.start()
    except Exception:
        pass




def _jwt_payload(jwt: str) -> dict:
    import base64
    try:
        p = jwt.split(".")[1]
        p += "=" * (-len(p) % 4)
        return json.loads(base64.urlsafe_b64decode(p))
    except Exception:
        return {}


def _compact_messages(payload):
    """يقلّم رد الرسائل — يشيل الحقول الضخمة اللي التطبيق مش محتاجها.

    الرسائل بتحتوي reasoning + tool outputs + metadata ضخمة.
    التطبيق محتاج: role, parts[{type,text/toolName/output/filename}].
    """
    try:
        if not isinstance(payload, dict):
            return payload
        d = payload.get("data")
        if not isinstance(d, dict):
            return payload
        arr = d.get("data")
        if not isinstance(arr, list):
            return payload
        KEEP_PART = {"text", "reasoning", "dynamic-tool", "file"}
        out = []
        for m in arr:
            if not isinstance(m, dict):
                continue
            nm = {"role": m.get("role", ""), "parts": []}
            mid = m.get("id")
            if mid:
                nm["id"] = mid
            for p in (m.get("parts") or []):
                if not isinstance(p, dict):
                    continue
                ty = p.get("type")
                if ty not in KEEP_PART:
                    continue
                np = {"type": ty}
                if ty in ("text", "reasoning"):
                    txt = p.get("text") or ""
                    # حد أقصى 60KB للنص الواحد — يمنع استهلاك ذاكرة ضخم
                    if len(txt) > 60000:
                        txt = txt[:60000] + "…"
                    np["text"] = txt
                elif ty == "dynamic-tool":
                    np["toolName"] = p.get("toolName") or ""
                    outv = p.get("output")
                    sv = outv.get("stdout", "") if isinstance(outv, dict) else str(outv or "")
                    if len(sv) > 4000:
                        sv = sv[:4000] + "…"
                    np["output"] = {"stdout": sv}
                    if p.get("errorText"):
                        np["errorText"] = str(p["errorText"])[:500]
                elif ty == "file":
                    np["filename"] = p.get("filename") or ""
                    if p.get("artifactId"):
                        np["artifactId"] = p["artifactId"]
                nm["parts"].append(np)
            out.append(nm)
        d["data"] = out
        return payload
    except Exception:
        return payload


def _clean_error(r: httpx.Response) -> dict:
    try:
        d = r.json()
        if isinstance(d, dict) and "error" in d:
            e = d["error"]
            return e if isinstance(e, dict) else {"message": str(e)}
        if isinstance(d, dict):
            return d
        return {"message": str(d)[:300]}
    except Exception:
        ct = r.headers.get("content-type", "")
        if "text/html" in ct:
            return {"message": "رد HTML (Cloudflare/صفحة ويب) — الخدمة اترفضت من السيرفر"}
        return {"message": r.text[:300]}


# ============================================================
# 1) طبقة عامة — كل الـ 127 نقطة
# ============================================================
def _load_endpoints():
    rows = []
    try:
        with open(ENDPOINTS_CSV, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                rows.append({
                    "service": (row.get("service") or "").strip(),
                    "method": (row.get("method") or "").strip(),
                    "path": (row.get("path") or "").strip(),
                    "description": (row.get("description_ar") or "").strip(),
                    "auth": (row.get("auth_header") or "").strip(),
                    "response": (row.get("response_dto") or "").strip(),
                })
    except OSError:
        pass
    return rows


@app.get("/api/endpoints")
def list_endpoints():
    rows = _load_endpoints()
    svc = request.args.get("service")
    grep = (request.args.get("grep") or "").lower()
    if svc:
        rows = [r for r in rows if r["service"] == svc]
    if grep:
        rows = [r for r in rows if grep in (r["path"] + " " + r["description"]).lower()]
    return jsonify({"ok": True, "count": len(rows), "endpoints": rows})


@app.get("/api/services")
def list_services():
    return jsonify({"ok": True, "services": SERVICES,
                    "note": "استخدم /api/call مع service + method + path"})


@app.get("/api/ws-urls")
def ws_urls():
    base = CHAT.replace("https://", "wss://")
    return jsonify({
        "ok": True,
        "speech_stream": base + "/v2/speech/stream?sampleRate=16000&partials=true",
        "speech_stream_subprotocol": "panja-stt.v1",
        "chat_ws": base + "/",
        "note": "الـ WebSocket بيتفتح مباشرة من العميل — مش عبر السيرفر",
    })


def _do_proxy(method: str, service: str, path: str, params: dict | None,
              body: Any, raw_body: bytes | None, content_type: str | None,
              jwt: str, headers_extra: dict | None):
    """ينفذ الطلب الفعلي لأي خدمة."""
    if service not in SERVICES:
        raise RuntimeError("service غير معروف: %s (المتاح: %s)" % (service, ", ".join(SERVICES)))
    base = SERVICES[service]
    if path.startswith("http://") or path.startswith("https://"):
        url = path
    else:
        if not path.startswith("/"):
            path = "/" + path
        url = base + path

    is_kratos = service == "kratos"
    h = _mode_headers(None if is_kratos else jwt, sse=False, extra=headers_extra)
    if is_kratos:
        h["X-Session-Token"] = jwt if jwt.startswith("ory_st_") else ""
        # لو معانا session خام (مش JWT) — نستخدمه
    if content_type:
        h["Content-Type"] = content_type

    clean_params = {k: v for k, v in (params or {}).items() if v is not None} or None

    with _httpx(timeout=60, read=180) as c:
        kwargs = {"params": clean_params, "headers": h}
        if raw_body is not None:
            kwargs["content"] = raw_body
        elif body is not None:
            kwargs["json"] = body
        r = c.request(method.upper(), url, **kwargs)
    return r


@app.post("/api/call")
def api_call():
    """المنفّذ العام — أي نقطة من الـ 127.

    body:
      service: auth|kratos|gate|campaigns|indus|chat
      method:  GET|POST|PATCH|PUT|DELETE
      path:    المسار زي ما هو في الجدول (يدعم {id} هتستبدله بنفسك)
      params:  query params (اختياري)
      body:    جسم JSON (اختياري)
      headers: هيدرز إضافية (اختياري)
      stream:  true → يرجّع SSE
    """
    try:
        jwt, session = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))

    b = _body()
    service = (b.get("service") or "chat").strip().lower()
    method = (b.get("method") or "GET").strip().upper()
    path = (b.get("path") or "").strip()
    if not path:
        return _err(400, "path مطلوب")

    # ===== استفتاء الوكيل (clarify) — fire-and-forget =====
    # المسار /v1/conversations/{cid}/clarify بيقفل الخيط لحد ما الوكيل
    # يخلّص الشغل كله (بناء تطبيق = دقايق). فلو استنينا هنا السيرفر بيتخنق.
    # بنبعت في الخلفية ونرجّع فورًا؛ التطبيق يتابع بـ events/stream.
    if "clarify" in path and method == "POST":
        bd = b.get("body") or {}
        _payload = bd if isinstance(bd, dict) else {}
        _want_wait = str(b.get("wait", "")).lower() in ("1", "true", "yes")
        _jwt2 = jwt

        def _fire_clarify():
            try:
                cl = httpx.Client(timeout=httpx.Timeout(30.0, read=1800.0),
                                  follow_redirects=True,
                                  limits=httpx.Limits(max_keepalive_connections=0),
                                  http2=False)
                try:
                    cl.post(SERVICES["chat"] + path if not path.startswith("http") else path,
                            json=_payload, headers=_mode_headers(_jwt2))
                finally:
                    try: cl.close()
                    except Exception: pass
            except Exception:
                pass

        if _want_wait:
            with _httpx(60, read=600) as c:
                r = c.post(SERVICES["chat"] + path if not path.startswith("http") else path,
                           json=_payload, headers=_mode_headers(_jwt2))
            return _wrap(r) if isinstance(_wrap(r), tuple) else _wrap(r)
        try:
            import threading as _cth
            _cth.Thread(target=_fire_clarify, daemon=True).start()
        except Exception:
            _fire_clarify()
        return jsonify({"ok": True, "accepted": True, "resumed": True,
                        "note": "الإجابة اتسجلت — الوكيل بيكمل. تابع بـ events/stream"})

    # kratos بياخد session مش JWT
    token_for = session if (service == "kratos" and session) else jwt

    if b.get("stream"):
        # ===== استريم محصّن ضد الـ OOM =====
        # 1) Queue محدود (128 حدث) — لو المستهلك أبطأ من المنتج، المنتج يستنى
        #    عشان الذاكرة ما تتفجّرش لو الجهاز بطيء أو النت فصل.
        # 2) stop Event يوقّف الـ pump thread فورًا لو العميل قطع.
        # 3) finally يقفل الـ stream في كل الحالات (نجاح/خطأ/قطع).
        # 4) مفيش تخزين لكل الأحداث في الذاكرة — بيمررها أول بأول.
        def gen():
            import queue as _q
            import threading as _th

            q = _q.Queue(maxsize=128)
            stop = _th.Event()

            def put(item):
                """put بيحترم الإيقاف وميقفلش لو الـ queue مليان."""
                while not stop.is_set():
                    try:
                        q.put(item, timeout=1.0)
                        return True
                    except _q.Full:
                        continue
                return False

            def pump():
                base = SERVICES.get(service)
                if not base:
                    put("data: " + json.dumps({"error": "service غير معروف"}) + "\n\n")
                    q.put_nowait(None)
                    return
                url = path if path.startswith("http") else base + (path if path.startswith("/") else "/" + path)
                h = _mode_headers(token_for if service != "kratos" else None, sse=True,
                                  extra=b.get("headers"))
                if service == "kratos":
                    h["X-Session-Token"] = token_for or ""

                # ===== إعادة اتصال تلقائي =====
                # سارڤام بيقفل الاتصال أثناء بناء التطبيق (write_file كبير).
                # نرجع نفتح الاتصال تاني — السيرفر بيكرر الأحداث من الأول،
                # واحنا بنتجاهل المكرر (بالـ id) عشان ما يتكررش في الواجهة.
                seen_ids = set()
                dones = False
                last_err = ""
                last_event_id = ""
                for attempt in range(6):          # 6 محاولات كحد أقصى
                    if stop.is_set() or dones:
                        break
                    if attempt > 0:
                        wait_s = min(1.5 * attempt, 6.0)
                        # نبعت ملاحظة للمستخدم
                        put("data: " + json.dumps({
                            "type": "note",
                            "text": "🔄 إعادة اتصال تلقائي (%d/6)…" % attempt
                        }, ensure_ascii=False) + "\n\n")
                        import time as _t2
                        _t2.sleep(wait_s)
                        if stop.is_set():
                            break

                    resp = None
                    # عميل جديد لكل محاولة — الـ pool المشترك بيعيد استخدام
                    # اتصالات سارڤام اللي بتتعمل block بعد فترة.
                    # الاتصال المباشر النضيف نجح 2354 حدث متواصلة.
                    client = httpx.Client(
                        timeout=httpx.Timeout(30.0, read=1800.0),
                        follow_redirects=True,
                        limits=httpx.Limits(max_keepalive_connections=0,
                                            max_connections=10),
                        http2=False,
                    )
                    # في المحاولات التالية: نبعث آخر event id عشان السيرفر يكمل
                    # من حيث وقف (بدل ما يبدأ من الأول ويبعت نفس الأحداث).
                    if attempt > 0 and last_event_id:
                        h["Last-Event-ID"] = last_event_id
                    try:
                        resp = client.stream(method, url,
                                             params={k: v for k, v in (b.get("params") or {}).items() if v is not None} or None,
                                             json=b.get("body"), headers=h)
                        r = resp.__enter__()
                        if r.status_code >= 400:
                            body_txt = r.read().decode("utf-8", "replace")[:300]
                            put("data: " + json.dumps({"error": body_txt,
                                                       "status": r.status_code}) + "\n\n")
                            dones = True
                            break

                        cur_id = ""
                        for raw in r.iter_lines():
                            if stop.is_set():
                                break
                            if not raw:
                                continue
                            ln = raw
                            # تتبّع id الحدث — لو شفناه قبل كده نتجاهله
                            if ln.startswith("id:"):
                                cur_id = ln[3:].strip()
                                if cur_id:
                                    last_event_id = cur_id
                                continue
                            if ln == "data: [DONE]" or ln == "[DONE]":
                                dones = True
                                put(ln + "\n")
                                break
                            if ln.startswith("data:"):
                                # Identical text chunks are legitimate. Deduplicate only
                                # explicit event IDs across reconnects, never by payload.
                                event_id, cur_id = cur_id, ""
                                if event_id:
                                    if attempt > 0 and event_id in seen_ids:
                                        continue
                                    seen_ids.add(event_id)
                                    if len(seen_ids) > 20000:
                                        seen_ids.clear()
                            if not put(ln + "\n"):
                                break
                        last_err = ""
                    except Exception as e:
                        last_err = "%s: %s" % (type(e).__name__, str(e)[:180])
                        # لو ده آخر محاولة أو القطع مش مؤقت — نوقف
                        if attempt >= 5:
                            if not stop.is_set():
                                put("data: " + json.dumps({
                                    "error": last_err,
                                    "hint": "انقطع الاتصال بالسيرفر البعيد بعد 6 محاولات — الرد محفوظ على السيرفر، اضغط «استعراض من السيرفر»"
                                }, ensure_ascii=False) + "\n\n")
                            break
                    finally:
                        try:
                            if resp is not None:
                                resp.__exit__(None, None, None)
                        except Exception:
                            pass
                        try:
                            client.close()
                        except Exception:
                            pass

                    if dones:
                        break

                # علامة النهاية
                try:
                    q.put_nowait(None)
                except _q.Full:
                    pass

            th = _th.Thread(target=pump, daemon=True)
            th.start()

            try:
                while not stop.is_set():
                    try:
                        item = q.get(timeout=8)
                    except _q.Empty:
                        yield ": keepalive\n\n"
                        continue
                    if item is None:
                        break
                    yield item
            finally:
                # العميل قطع أو خلصنا — نوقف الـ pump فورًا ونفضّي الذاكرة
                stop.set()
                try:
                    while True:
                        q.get_nowait()
                except Exception:
                    pass
                th.join(timeout=2.0)

        return Response(gen(), mimetype="text/event-stream",
                        headers={"Cache-Control": "no-cache",
                                 "Connection": "keep-alive",
                                 "X-Accel-Buffering": "no"})

    try:
        r = _do_proxy(method, service, path, b.get("params"), b.get("body"),
                      None, None, token_for, b.get("headers"))
    except RuntimeError as e:
        return _err(400, str(e))
    except Exception as e:
        return _err(502, str(e))

    # ===== تقليص ردود الرسائل =====
    # محادثة واحدة ممكن ترجّع 187KB+ (reasoning + tool outputs).
    # التطبيق مش محتاج معظمها — بنقلّمها لتفادي استهلاك ذاكرة ضخم على
    # السيرفر (JSON parse) وعلى الموبايل (JSON + النص).
    if (r.status_code < 400
            and "/messages" in path
            and "compact=0" not in path):
        try:
            payload = r.json()
            payload = _compact_messages(payload)
            return jsonify({"ok": True, "data": payload})
        except Exception:
            pass

    if r.status_code >= 400:
        info = _clean_error(r)
        return jsonify({"ok": False, "status": r.status_code,
                        "error": info, "service": service,
                        "path": path, "method": method}), r.status_code
    ct = r.headers.get("content-type", "")
    if "application/json" in ct:
        try:
            return jsonify({"ok": True, "status": r.status_code, "data": r.json()})
        except Exception:
            pass
    # مش JSON (صوت/بايتس)
    return Response(r.content, status=r.status_code, content_type=ct)


@app.post("/api/stream")
def api_stream():
    """بث SSE عام لأي مسار استريم (نفس آلية /api/call مع stream=true)."""
    b = _body()
    b["stream"] = True
    return api_call()


# ============================================================
# 2) المسارات المسمّاة
# ============================================================

@app.get("/")
def root():
    rows = _load_endpoints()
    return jsonify({
        "service": "Mode API Server (full)",
        "version": "2.0",
        "auth": {"mode": "open", "token": "Authorization: Bearer <jwt> or X-Session-Token"},
        "coverage": {"endpoints_in_table": len(rows),
                     "services": list(SERVICES.keys())},
        "generic": {
            "POST /api/call": "أي نقطة: {service, method, path, params, body, stream}",
            "POST /api/stream": "بث SSE عام",
            "GET /api/endpoints": "جدول الـ endpoints",
            "GET /api/services": "الخدمات",
            "GET /api/ws-urls": "روابط WebSocket",
        },
        "named": [
            # auth
            "POST /api/me", "POST /api/me/profile", "POST /api/orgs",
            "POST /api/orgs/get", "POST /api/orgs/products", "POST /api/orgs/members",
            "POST /api/orgs/invite", "POST /api/orgs/workspaces", "POST /api/workspaces/grant",
            "POST /api/assets/upload",
            # kratos
            "POST /api/kratos/whoami", "POST /api/kratos/logout", "POST /api/kratos/settings",
            # gate / campaigns
            "POST /api/gate/invite", "POST /api/gate/device", "POST /api/gate/connect",
            "POST /api/gate/migration", "POST /api/campaigns/eligibility", "POST /api/campaigns/redeem",
            # indus
            "POST /api/agents", "POST /api/agents/get", "POST /api/agents/create",
            "POST /api/agents/update", "POST /api/agents/delete", "POST /api/agents/publish",
            "POST /api/apps", "POST /api/collections", "POST /api/skills", "POST /api/crons",
            "POST /api/base-agent",
            # chat
            "POST /api/conversations", "POST /api/conversations/new",
            "POST /api/conversations/get", "POST /api/conversations/rename",
            "POST /api/conversations/delete", "POST /api/conversations/pin",
            "POST /api/conversations/unpin", "POST /api/messages",
            "POST /api/messages/send", "POST /api/clarify", "POST /api/queue",
            "POST /api/queue/send-now", "POST /api/stop", "POST /api/feedback",
            "POST /api/artifacts/download-url", "POST /api/ui-surfaces/state",
            # chat — الاستريم والدردشة
            "POST /api/chat", "POST /api/chat/new", "POST /api/chat/stream",
            "POST /api/conversations/events/stream", "POST /api/responses/stream",
            "POST /api/speech/synthesize", "POST /api/speech/transcribe",
            # misc
            "POST /api/jwt/info", "POST /api/jwt/refresh",
        ],
    })


@app.get("/health")
def health():
    return jsonify({"ok": True, "time": datetime.now(timezone.utc).isoformat()})


@app.post("/api/jwt/info")
def jwt_info():
    b = _body()
    jwt = b.get("jwt") or request.headers.get("Authorization", "")[7:].strip()
    if not jwt:
        session = (request.headers.get("X-Session-Token") or b.get("session_token") or "").strip()
        if session:
            try:
                jwt = _session_to_jwt(session)
            except Exception as e:
                return _err(400, "session غير صالح: %s" % e)
    if not jwt:
        return _err(400, "محتاج jwt أو session_token")
    payload = _jwt_payload(jwt)
    left = None
    if payload.get("exp"):
        left = int(payload["exp"] - time.time())
    return jsonify({"ok": True, "payload": payload, "seconds_left": left})


@app.post("/api/jwt/refresh")
def jwt_refresh():
    b = _body()
    session = b.get("session_token") or request.headers.get("X-Session-Token", "")
    if not session:
        return _err(400, "session_token مطلوب")
    try:
        jwt = _session_to_jwt(session.strip())
        return jsonify({"ok": True, "jwt": jwt, "payload": _jwt_payload(jwt)})
    except Exception as e:
        return _err(400, str(e))


# ----------------------------- auth -----------------------------
def _auth_call(method, path, *, params=None, body=None):
    jwt, _ = _resolve_jwt()
    # كاش للـ GET الثابتة (me / orgs) — يوفّر 0.4-0.9s لكل نداء
    if method == "GET" and not body:
        ck = "auth:" + (jwt or "")[:40] + ":" + path + ":" + json.dumps(params or {}, sort_keys=True)
        hit = _cache_get(ck)
        if hit is not None:
            return hit
        r = _do_proxy(method, "auth", path, params, body, None, None, jwt, None)
        resp = _wrap(r)
        if r.status_code < 400:
            try:
                _cache_set(ck, resp, 45.0)   # 45 ثانية كاش
            except Exception:
                pass
        return resp
    r = _do_proxy(method, "auth", path, params, body, None, None, jwt, None)
    return _wrap(r)


def _wrap(r: httpx.Response):
    if r.status_code >= 400:
        return jsonify({"ok": False, "status": r.status_code,
                        "error": _clean_error(r)}), r.status_code
    try:
        return jsonify({"ok": True, "data": r.json()})
    except Exception:
        return jsonify({"ok": True, "data": r.text})


@app.post("/api/me")
def me():
    try:
        return _auth_call("GET", "/api/v2/me")
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/me/profile")
def me_profile():
    try:
        b = _body()
        return _auth_call("PATCH", "/api/v2/me/profile", body=b.get("payload") or {})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/orgs")
def orgs():
    try:
        return _auth_call("GET", "/api/v2/me/orgs-with-workspaces")
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/orgs/get")
def org_get():
    try:
        oid = _body().get("org_id")
        if not oid:
            return _err(400, "org_id مطلوب")
        return _auth_call("GET", f"/api/v2/orgs/{oid}")
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/orgs/products")
def org_products():
    try:
        oid = _body().get("org_id")
        if not oid:
            return _err(400, "org_id مطلوب")
        return _auth_call("GET", f"/api/v2/orgs/{oid}/products")
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/orgs/members")
def org_members():
    try:
        b = _body()
        oid = b.get("org_id")
        if not oid:
            return _err(400, "org_id مطلوب")
        params = {k: b.get(k) for k in ("page", "page_size", "q") if b.get(k)}
        return _auth_call("GET", f"/api/v2/orgs/{oid}/members", params=params)
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/orgs/invite")
def org_invite():
    try:
        b = _body()
        oid = b.get("org_id")
        if not oid or not b.get("payload"):
            return _err(400, "org_id و payload مطلوبين")
        return _auth_call("POST", f"/api/v2/orgs/{oid}/invitations", body=b["payload"])
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/orgs/workspaces")
def org_workspaces():
    try:
        b = _body()
        oid = b.get("org_id")
        if not oid:
            return _err(400, "org_id مطلوب")
        if b.get("payload"):
            return _auth_call("POST", f"/api/v2/orgs/{oid}/workspaces", body=b["payload"])
        params = {k: b.get(k) for k in ("page", "page_size") if b.get(k)}
        return _auth_call("GET", f"/api/v2/orgs/{oid}/workspaces", params=params)
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/workspaces/grant")
def workspace_grant():
    try:
        b = _body()
        wid = b.get("workspace_id")
        if not wid or not b.get("payload"):
            return _err(400, "workspace_id و payload مطلوبين")
        return _auth_call("POST", f"/api/v2/workspaces/{wid}/grants", body=b["payload"])
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/assets/upload")
def assets_upload():
    """رفع أصل (صورة/ملف). body: {content_base64, filename, content_type}."""
    import base64
    b = _body()
    content = b.get("content_base64")
    if not content:
        return _err(400, "content_base64 مطلوب")
    try:
        jwt, _ = _resolve_jwt()
        raw = base64.b64decode(content)
        ctype = b.get("content_type") or "image/jpeg"
        filename = b.get("filename") or "upload.jpg"
        headers = _mode_headers(jwt)
        headers["Content-Type"] = ctype
        headers["Content-Disposition"] = 'attachment; filename="%s"' % filename
        with _httpx(120) as c:
            r = c.post(AUTH + "/api/v2/assets/upload", content=raw, headers=headers)
        return _wrap(r)
    except RuntimeError as e:
        return _err(401, str(e))


# ----------------------------- kratos -----------------------------
@app.post("/api/kratos/whoami")
def kratos_whoami():
    """GET /sessions/whoami — التحقق من الجلسة."""
    try:
        jwt, session = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))
    ses = session or (jwt if jwt.startswith("ory_st_") else "")
    if not ses:
        # جرب بالـ jwt كـ session token
        ses = jwt
    r = _do_proxy("GET", "kratos", "/sessions/whoami", None, None, None, None, ses, None)
    if r.status_code >= 400:
        return jsonify({"ok": False, "status": r.status_code, "error": _clean_error(r)}), r.status_code
    return jsonify({"ok": True, "session": r.json()})


@app.post("/api/kratos/logout")
def kratos_logout():
    try:
        _, session = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))
    if not session:
        return _err(400, "محتاج X-Session-Token للخروج")
    r = _do_proxy("DELETE", "kratos", "/self-service/logout/api",
                  None, None, None, None, session, None)
    if r.status_code >= 400:
        return jsonify({"ok": False, "status": r.status_code, "error": _clean_error(r)}), r.status_code
    return jsonify({"ok": True})


@app.post("/api/kratos/settings")
def kratos_settings():
    """GET /self-service/settings/api — تدفّق إعدادات الحساب."""
    try:
        _, session = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))
    r = _do_proxy("GET", "kratos", "/self-service/settings/api", None, None, None, None,
                  session or "", {"X-Session-Token": session or ""})
    if r.status_code >= 400:
        return jsonify({"ok": False, "status": r.status_code, "error": _clean_error(r)}), r.status_code
    return jsonify({"ok": True, "settings": r.json()})


# ----------------------------- gate -----------------------------
@app.post("/api/gate/invite")
def gate_invite():
    try:
        return _simple("gate", "POST", "/v1/invite/redeem", body=_body().get("payload") or {})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/gate/device")
def gate_device():
    try:
        b = _body()
        hdrs = {"Idempotency-Key": b.get("idempotency_key") or str(uuid.uuid4())}
        return _simple("gate", "POST", "/v1/devices", body=b.get("payload") or {}, headers=hdrs)
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/gate/connect")
def gate_connect():
    try:
        b = _body()
        login_id = b.get("login_id") or request.headers.get("X-Login-Id")
        return _simple("gate", "POST", "/v1/devices/connect",
                       body=b.get("payload") or {}, extra_headers={"X-Login-Id": login_id} if login_id else None,
                       use_bearer=False, login_id=login_id)
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/gate/migration")
def gate_migration():
    try:
        return _simple("gate", "GET", "/v1/migration/status")
    except RuntimeError as e:
        return _err(401, str(e))


# ----------------------------- campaigns -----------------------------
@app.post("/api/campaigns/eligibility")
def campaigns_eligibility():
    try:
        b = _body()
        return _simple("campaigns", "POST", "/v1/eligibility", body=b.get("payload") or {},
                       extra_headers={"X-Product-Name": "indus-app-windows"})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/campaigns/redeem")
def campaigns_redeem():
    try:
        b = _body()
        return _simple("campaigns", "POST", "/v1/redeem", body=b.get("payload") or {},
                       extra_headers={"X-Product-Name": "indus-app-windows"})
    except RuntimeError as e:
        return _err(401, str(e))


def _simple(service: str, method: str, path: str, *, body=None, params=None,
            headers=None, extra_headers=None, use_bearer=True, login_id=None):
    """نداء مبسط لأي خدمة بولين."""
    jwt, session = _resolve_jwt()
    token = session if service == "kratos" else jwt
    hdrs = dict(extra_headers or {})
    if headers:
        hdrs.update(headers)
    r = _do_proxy(method, service, path, params, body, None, None, token, hdrs)
    return _wrap(r)


# ----------------------------- indus -----------------------------
@app.post("/api/agents")
def agents():
    try:
        b = _body()
        return _simple("indus", "GET", "/v2/agents",
                       params={"limit": b.get("limit", 20)})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/agents/get")
def agent_get():
    try:
        aid = _body().get("agent_id")
        if not aid:
            return _err(400, "agent_id مطلوب")
        return _simple("indus", "GET", f"/v2/agents/{aid}")
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/agents/create")
def agent_create():
    try:
        return _simple("indus", "POST", "/v2/agents", body=_body().get("payload") or {})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/agents/update")
def agent_update():
    try:
        b = _body()
        aid = b.get("agent_id")
        if not aid or not b.get("payload"):
            return _err(400, "agent_id و payload مطلوبين")
        return _simple("indus", "PATCH", f"/v2/agents/{aid}", body=b["payload"])
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/agents/delete")
def agent_delete():
    try:
        aid = _body().get("agent_id")
        if not aid:
            return _err(400, "agent_id مطلوب")
        return _simple("indus", "DELETE", f"/v2/agents/{aid}")
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/agents/publish")
def agent_publish():
    try:
        b = _body()
        aid = b.get("agent_id")
        if not aid:
            return _err(400, "agent_id مطلوب")
        return _simple("indus", "POST", f"/v2/agents/{aid}/publish",
                       body=b.get("payload") or {})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/apps")
def apps():
    try:
        b = _body()
        return _simple("indus", "GET", "/v2/apps", params={"limit": b.get("limit", 200)})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/collections")
def collections():
    try:
        b = _body()
        if b.get("payload"):
            return _simple("indus", "POST", "/v1/collections", body=b["payload"])
        return _simple("indus", "GET", "/v2/collections", params={"limit": b.get("limit", 200)})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/skills")
def skills():
    try:
        b = _body()
        if b.get("payload"):
            return _simple("indus", "POST", "/v2/skills", body=b["payload"])
        return _simple("indus", "GET", "/v2/skills", params={"limit": b.get("limit", 200)})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/crons")
def crons():
    try:
        b = _body()
        if b.get("payload"):
            return _simple("indus", "POST", "/v2/crons", body=b["payload"])
        return _simple("indus", "GET", "/v2/crons")
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/base-agent")
def base_agent():
    try:
        return _simple("indus", "GET", "/v1/base-agent")
    except RuntimeError as e:
        return _err(401, str(e))


# ----------------------------- chat: محادثات -----------------------------
@app.post("/api/conversations")
def list_conversations():
    try:
        b = _body()
        params = {"limit": b.get("limit", 20)}
        for k in ("cursor", "q"):
            if b.get(k):
                params[k] = b[k]
        return _simple("chat", "GET", "/v1/conversations", params=params)
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/conversations/new")
def new_conversation():
    try:
        jwt, sess = _resolve_jwt()
        r = _simple("chat", "POST", "/v1/conversations",
                    body=_body().get("payload") or {})
        # نسجل صاحب المحادثة عشان التحميل يشتغل من أي مكان
        try:
            body = r.get_json() if hasattr(r, "get_json") else None
            if isinstance(body, dict):
                data = body.get("data") or {}
                cid = (data.get("id") if isinstance(data, dict) else None) or \
                      body.get("conversation_id") or ""
                if cid:
                    _register_conv_owner(cid, jwt=jwt, session=sess or "")
        except Exception:
            pass
        return r
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/auto")
@app.get("/api/auto")
def auto_signup():
    """حساب تلقائي بدون باسورد — واحد لكل IP.

    بيستخدمه الكلاينت عشان مفيش باسورد خالص.
    """
    try:
        with _httpx(60, read=60) as c:
            r = c.post(ACC + "/api/auto",
                       headers={"Content-Type": "application/json",
                                "X-Forwarded-For": request.headers.get("X-Forwarded-For", ""),
                                "X-Real-IP": request.headers.get("X-Real-IP", "") or
                                            (request.remote_addr or "")},
                       json={})
        if r.status_code >= 400:
            return _err(r.status_code, _clean_error(r))
        return jsonify(r.json())
    except Exception as e:
        return _err(502, "فشل الحساب التلقائي: %s" % str(e)[:200])


@app.post("/api/conversations/get")
def get_conversation():
    try:
        cid = _body().get("conversation_id")
        if not cid:
            return _err(400, "conversation_id مطلوب")
        return _simple("chat", "GET", f"/v1/conversations/{cid}")
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/conversations/rename")
def rename_conversation():
    try:
        b = _body()
        cid, title = b.get("conversation_id"), b.get("title")
        if not cid or not title:
            return _err(400, "conversation_id و title مطلوبين")
        return _simple("chat", "PATCH", f"/v1/conversations/{cid}", body={"title": title})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/conversations/delete")
def delete_conversation():
    try:
        cid = _body().get("conversation_id")
        if not cid:
            return _err(400, "conversation_id مطلوب")
        return _simple("chat", "DELETE", f"/v1/conversations/{cid}")
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/conversations/pin")
def pin_conversation():
    try:
        cid = _body().get("conversation_id")
        if not cid:
            return _err(400, "conversation_id مطلوب")
        return _simple("chat", "POST", f"/v1/conversations/{cid}/pin", body={})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/conversations/unpin")
def unpin_conversation():
    try:
        cid = _body().get("conversation_id")
        if not cid:
            return _err(400, "conversation_id مطلوب")
        return _simple("chat", "POST", f"/v1/conversations/{cid}/unpin", body={})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/messages")
def messages():
    try:
        b = _body()
        cid = b.get("conversation_id")
        if not cid:
            return _err(400, "conversation_id مطلوب")
        params = {k: b.get(k) for k in ("limit", "cursor", "delegationId") if b.get(k)}
        return _simple("chat", "GET", f"/v1/conversations/{cid}/messages", params=params)
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/messages/send")
def messages_send():
    try:
        b = _body()
        cid = b.get("conversation_id")
        if not cid:
            return _err(400, "conversation_id مطلوب")
        payload = b.get("payload") or {
            "role": "user", "parts": [{"type": "text", "text": b.get("message", "")}]}
        return _simple("chat", "POST", f"/v1/conversations/{cid}/messages", body=payload)
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/queue")
def queue():
    try:
        b = _body()
        cid = b.get("conversation_id")
        if not cid:
            return _err(400, "conversation_id مطلوب")
        if b.get("queue_id"):
            return _simple("chat", "PATCH", f"/v1/conversations/{cid}/queue/{b['queue_id']}",
                           body=b.get("payload") or {})
        return _simple("chat", "POST", f"/v1/conversations/{cid}/queue",
                       body=b.get("payload") or {})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/queue/send-now")
def queue_send_now():
    try:
        b = _body()
        cid, qid = b.get("conversation_id"), b.get("queue_id")
        if not cid or not qid:
            return _err(400, "conversation_id و queue_id مطلوبين")
        return _simple("chat", "POST", f"/v1/conversations/{cid}/queue/{qid}/send-now", body={})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/stop")
def stop_response():
    try:
        cid = _body().get("conversation_id")
        if not cid:
            return _err(400, "conversation_id مطلوب")
        return _simple("chat", "POST", f"/v1/conversations/{cid}/stop", body={})
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/conversations/stop")
def stop_response_alias():
    return stop_response()


@app.post("/api/feedback")
def feedback():
    try:
        b = _body()
        cid, rid = b.get("conversation_id"), b.get("response_id")
        if not cid or not rid or not b.get("payload"):
            return _err(400, "conversation_id و response_id و payload مطلوبين")
        return _simple("chat", "PATCH",
                       f"/v1/conversations/{cid}/responses/{rid}/feedback",
                       body=b["payload"])
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/artifacts/download-url")
def artifact_download_url():
    try:
        b = _body()
        cid, aid = b.get("conversation_id"), b.get("artifact_id")
        if not cid or not aid:
            return _err(400, "conversation_id و artifact_id مطلوبين")
        params = {"disposition": b["disposition"]} if b.get("disposition") else None
        return _simple("chat", "GET",
                       f"/v1/conversations/{cid}/artifacts/{aid}/download-url", params=params)
    except RuntimeError as e:
        return _err(401, str(e))


@app.post("/api/ui-surfaces/state")
def ui_surfaces_state():
    try:
        b = _body()
        cid, sid = b.get("conversation_id"), b.get("surface_id")
        if not cid or not sid or not b.get("payload"):
            return _err(400, "conversation_id و surface_id و payload مطلوبين")
        return _simple("chat", "PUT",
                       f"/v1/conversations/{cid}/ui-surfaces/{sid}/state",
                       body=b["payload"])
    except RuntimeError as e:
        return _err(401, str(e))


# ----------------------------- chat: استريم -----------------------------
def _collect_stream(jwt: str, cid: str, msg_payload: dict, timeout_s: float = 180.0):
    """يرسل الرسالة ويجمع الرد كامل من SSE."""
    headers = _mode_headers(jwt, sse=True)
    text_parts, response_id, events = [], None, []
    msg = dict(msg_payload)
    if not msg.get("id"):
        msg["id"] = str(uuid.uuid4())

    with _httpx(30.0, read=timeout_s) as c:
        with c.stream("POST", CHAT + "/v1/responses",
                      json={"id": cid, "message": msg}, headers=headers) as r:
            if r.status_code >= 400:
                r.read()
                raise RuntimeError("HTTP %s: %s" % (r.status_code, r.text[:300]))
            for line in r.iter_lines():
                if not line or not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    break
                try:
                    ev = json.loads(payload)
                except json.JSONDecodeError:
                    continue
                events.append(ev)
                t = ev.get("type")
                if t == "text-delta" and ev.get("delta"):
                    text_parts.append(ev["delta"])
                elif t == "start" and ev.get("messageId"):
                    response_id = ev["messageId"]
                elif t == "finish":
                    break
    return "".join(text_parts), response_id, events


@app.post("/api/chat")
def chat():
    try:
        jwt, _ = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))
    b = _body()
    cid = (b.get("conversation_id") or "").strip()
    text = (b.get("message") or "").strip()
    if not text:
        return _err(400, "message مطلوب")
    if not cid:
        return _err(400, "conversation_id مطلوب (أو استخدم /api/chat/new)")
    try:
        reply, response_id, events = _collect_stream(
            jwt, cid, {"role": "user", "parts": [{"type": "text", "text": text}]})
    except RuntimeError as e:
        return _err(502, str(e))
    base = request.host_url.rstrip("/")
    files = _files_with_links(jwt, cid, _extract_shared_files(events), base)
    # لو الوكيل بعت ملفات في المحادثة لكن مش في الأحداث — نقرأ الرسائل
    if not files:
        files = _collect_files_from_conversation(jwt, cid, base)
    return jsonify({"ok": True, "conversation_id": cid, "response_id": response_id,
                    "reply": reply, "events_count": len(events),
                    "files": files, "files_count": len(files)})


@app.post("/api/chat/new")
def chat_new():
    try:
        jwt, _ = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))
    b = _body()
    text = (b.get("message") or "").strip()
    if not text:
        return _err(400, "message مطلوب")
    with _httpx(20) as c:
        r = c.post(CHAT + "/v1/conversations", json={}, headers=_mode_headers(jwt))
    if r.status_code not in (200, 201):
        return _err(r.status_code, _clean_error(r))
    conv = r.json()
    cid = conv.get("id")
    try:
        reply, response_id, events = _collect_stream(
            jwt, cid, {"role": "user", "parts": [{"type": "text", "text": text}]})
    except RuntimeError as e:
        base = request.host_url.rstrip("/")
        partial = _files_with_links(jwt, cid, [], base)
        return jsonify({"ok": False, "conversation_id": cid, "error": str(e),
                        "files": partial}), 502
    base = request.host_url.rstrip("/")
    files = _files_with_links(jwt, cid, _extract_shared_files(events), base)
    if not files:
        files = _collect_files_from_conversation(jwt, cid, base)
    return jsonify({"ok": True, "conversation_id": cid, "conversation": conv,
                    "response_id": response_id, "reply": reply,
                    "events_count": len(events),
                    "files": files, "files_count": len(files)})




# ============================================================
# الملفات المتبادلة (data-file-shared) — استخراج + روابط تحميل دائمة
# ============================================================
def _extract_shared_files(events_or_messages) -> list:
    """يستخرج كل {artifactId, filename, sizeBytes, mimeType} من أحداث SSE أو رسائل."""
    files = []

    def scan(node):
        if isinstance(node, dict):
            if node.get("type") == "data-file-shared" or "artifactId" in node:
                data = node.get("data") if isinstance(node.get("data"), dict) else node
                aid = data.get("artifactId")
                if aid and aid not in {f["artifactId"] for f in files}:
                    files.append({
                        "artifactId": aid,
                        "filename": data.get("filename") or (aid + ".bin"),
                        "mimeType": data.get("mimeType") or "application/octet-stream",
                        "sizeBytes": data.get("sizeBytes") or 0,
                    })
            for v in node.values():
                scan(v)
        elif isinstance(node, list):
            for v in node:
                scan(v)

    scan(events_or_messages)
    return files


def _files_with_links(jwt: str, cid: str, files: list, base: str) -> list:
    """يحوّل كل ملف لرابط تحميل دائم قصير عبر سيرفرنا (بدون انتهاء صلاحية).

    الشكل النهائي (بيعدّي من البوابة اللي على بورت 80):
      http://HOST/d/<cid>/<aid>              ← تحميل مباشر
      http://HOST/d/<cid>/<aid>?redirect=1   ← تحويل لسارفام
      http://HOST/mode/api/files/<cid>/<aid> ← المسار الكامل (احتياطي)
    """
    out = []
    for f in files:
        aid = f["artifactId"]
        short = "%s/d/%s/%s" % (base, cid, aid)
        full = "%s/mode/api/files/%s/%s" % (base, cid, aid)
        entry = dict(f)
        entry["download_url"] = short           # ✅ الرابط الأساسي القصير اللي بيشتغل
        entry["download_url_full"] = full       # احتياطي لو البوابة اتغيرت
        entry["direct_link"] = short + "?redirect=1"
        out.append(entry)
    return out


def _collect_files_from_conversation(jwt: str, cid: str, base: str) -> list:
    """يقرأ رسائل المحادثة ويستخرج الملفات مع روابط دائمة."""
    try:
        with _httpx(30) as c:
            r = c.get(CHAT + "/v1/conversations/%s/messages" % cid,
                      params={"limit": 200}, headers=_mode_headers(jwt))
        if r.status_code >= 400:
            return []
        msgs = r.json()
    except Exception:
        return []
    files = _extract_shared_files(msgs)
    return _files_with_links(jwt, cid, files, base)

def _sse_proxy_generator(jwt: str, method: str, url: str,
                         params: dict | None, body: Any, extra: dict | None):
    """مولّد SSE عام — يمرر كل حدث زي ما هو."""
    try:
        h = _mode_headers(jwt, sse=True, extra=extra)
        with _httpx(30.0, read=600.0) as c:
            with c.stream(method, url,
                          params={k: v for k, v in (params or {}).items() if v is not None} or None,
                          json=body, headers=h) as r:
                if r.status_code >= 400:
                    r.read()
                    yield "data: " + json.dumps({"error": r.text[:300],
                                                 "status": r.status_code}) + "\n\n"
                    return
                for line in r.iter_lines():
                    if line:
                        yield line + "\n"
    except Exception as e:
        yield "data: " + json.dumps({"error": str(e)}) + "\n\n"


@app.post("/api/chat/stream")
def chat_stream():
    """بث SSE مباشر — يرجّع أحداث text-delta وغيرها حيّة."""
    try:
        jwt, _ = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))
    b = _body()
    cid = (b.get("conversation_id") or "").strip()
    text = (b.get("message") or "").strip()
    if not cid or not text:
        return _err(400, "conversation_id و message مطلوبين")

    msg = {"id": str(uuid.uuid4()), "role": "user",
           "parts": [{"type": "text", "text": text}]}

    def gen():
        yield from _sse_proxy_generator(jwt, "POST", CHAT + "/v1/responses",
                                        None, {"id": cid, "message": msg}, None)

    return Response(stream_with_context(gen()), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/conversations/events/stream")
def conversations_events_stream():
    """GET /v1/conversations/{id}/events — بث أحداث المحادثة."""
    try:
        jwt, _ = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))
    b = _body()
    cid = (b.get("conversation_id") or "").strip()
    if not cid:
        return _err(400, "conversation_id مطلوب")
    extra = {"Last-Event-ID": b["last_event_id"]} if b.get("last_event_id") else None

    def gen():
        yield from _sse_proxy_generator(jwt, "GET",
                                        CHAT + f"/v1/conversations/{cid}/events",
                                        None, None, extra)

    return Response(stream_with_context(gen()), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/responses/stream")
def responses_stream():
    """POST /v1/responses — نمط Responses API مع بث (id + message)."""
    try:
        jwt, _ = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))
    b = _body()
    cid = b.get("conversation_id") or b.get("id")
    text = (b.get("message") or "").strip()
    if b.get("body"):
        payload = b["body"]
    else:
        if not cid or not text:
            return _err(400, "محتاج conversation_id و message أو body كامل")
        payload = {"id": cid, "message": {
            "id": str(uuid.uuid4()), "role": "user",
            "parts": [{"type": "text", "text": text}]}}

    def gen():
        yield from _sse_proxy_generator(jwt, "POST", CHAT + "/v1/responses",
                                        None, payload, None)

    return Response(stream_with_context(gen()), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/conversations/wait-idle")
def wait_idle():
    """ينتظر لحد ما الرد النشط يخلص (عشان تقدر تبعت رسالة جديدة)."""
    try:
        jwt, _ = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))
    b = _body()
    cid = b.get("conversation_id")
    if not cid:
        return _err(400, "conversation_id مطلوب")
    max_wait = float(b.get("max_wait", 120))
    deadline = time.time() + max_wait
    while time.time() < deadline:
        with _httpx(20) as c:
            r = c.get(CHAT + f"/v1/conversations/{cid}", headers=_mode_headers(jwt))
        if r.status_code == 200:
            j = r.json()
            if not j.get("activeResponseId"):
                return jsonify({"ok": True, "idle": True, "conversation": j})
        time.sleep(1.5)
    return jsonify({"ok": False, "idle": False, "error": "الرد لسه شغال بعد %ds" % max_wait}), 504


@app.post("/api/stream/proxy")
def stream_proxy():
    """بث عام لأي مسار SSE على أي خدمة (chat الأغلب)."""
    b = _body()
    service = (b.get("service") or "chat").strip().lower()
    path = (b.get("path") or "").strip()
    if not path:
        return _err(400, "path مطلوب")
    method = (b.get("method") or "GET").strip().upper()
    try:
        jwt, _ = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))
    base = SERVICES.get(service)
    if not base:
        return _err(400, "service غير معروف")
    url = path if path.startswith("http") else base + (path if path.startswith("/") else "/" + path)

    def gen():
        yield from _sse_proxy_generator(jwt, method, url,
                                        b.get("params"), b.get("body"), b.get("headers"))

    return Response(stream_with_context(gen()), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ----------------------------- الصوت -----------------------------
@app.post("/api/speech/synthesize")
def speech_synthesize():
    """POST /v1/speech/synthesize — نص→كلام. يرجّع الصوت كما هو (audio/*)."""
    try:
        jwt, _ = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))
    payload = _body().get("payload") or {}
    if not payload:
        return _err(400, "payload مطلوب (زي {input: '...'})")
    h = _mode_headers(jwt)
    h["Accept"] = "*/*"
    with _httpx(120) as c:
        r = c.post(CHAT + "/v1/speech/synthesize", json=payload, headers=h)
    if r.status_code >= 400:
        return jsonify({"ok": False, "status": r.status_code,
                        "error": _clean_error(r)}), r.status_code
    ctype = r.headers.get("content-type", "application/octet-stream")
    return Response(r.content, status=200, content_type=ctype,
                    headers={"X-Content-Type-Options": "nosniff"})


@app.post("/api/speech/transcribe")
def speech_transcribe():
    """POST /v1/speech/transcribe — كلام→نص. body: {content_base64, content_type}."""
    import base64
    b = _body()
    content = b.get("content_base64")
    if not content:
        return _err(400, "content_base64 مطلوب")
    try:
        jwt, _ = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))
    raw = base64.b64decode(content)
    h = _mode_headers(jwt)
    h["Content-Type"] = b.get("content_type") or "audio/wav"
    params = b.get("params") or None
    with _httpx(180) as c:
        r = c.post(CHAT + "/v1/speech/transcribe", content=raw, headers=h, params=params)
    if r.status_code >= 400:
        return jsonify({"ok": False, "status": r.status_code,
                        "error": _clean_error(r)}), r.status_code
    try:
        return jsonify({"ok": True, "data": r.json()})
    except Exception:
        return jsonify({"ok": True, "data": r.text[:1000]})


# ============================================================
# رفع الملفات (binary) — الـ /api/call JSON-only مش بيمرر bin_data
# ============================================================
@app.post("/api/upload")
def upload_asset():
    """رفع ملف (صورة/PDF/أي حاجة) — forwards raw bytes لـ auth /api/v2/assets/upload.

    الاستخدام:
      POST /api/upload
      Headers: Authorization: Bearer <jwt>  (أو X-Session-Token)
               X-Filename: photo.jpg  (اختياري)
               Content-Type: image/jpeg (أو نوع الملف الفعلي)
      Body: raw bytes

    أو multipart: form field اسمه "file"
    """
    try:
        jwt, _ = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))

    # نقبل raw body أو multipart
    filename = (request.headers.get("X-Filename") or "upload.bin").strip()
    content_type = (request.headers.get("X-File-Type") or
                    request.content_type or "application/octet-stream")

    data = None
    if request.files and "file" in request.files:
        fobj = request.files["file"]
        data = fobj.read()
        filename = fobj.filename or filename
        content_type = fobj.mimetype or content_type
    else:
        data = request.get_data()

    if not data:
        return _err(400, "مفيش ملف — ابعته raw body أو multipart field اسمه 'file'")

    h = dict(APP_DEFAULT_HEADERS)
    h["Authorization"] = "Bearer " + jwt
    # السيرفر بيطلب multipart form field اسمه "file" — اتأكدنا عملياً
    files = {"file": (filename, data, content_type or "application/octet-stream")}
    try:
        with _httpx(60, read=180) as c:
            r = c.post(AUTH + "/api/v2/assets/upload", files=files, headers=h)
        return _wrap(r)
    except Exception as e:
        return _err(502, "فشل الرفع: %s" % str(e)[:200])


# ============================================================
# الاستفتاء (clarify) — answers لازم تكون dictionary مش list
# ============================================================
@app.post("/api/clarify")
def clarify_answer():
    """الإجابة على استفتاء الوكيل — الصيغة الصحيحة المكتشفة عملياً:
      {"conversation_id": "...", "request_id": "...",
       "action": "answer|decline|cancel",
       "answers": {"questionId": {...}, ...}}   ← dictionary!

    أو للاختيار الواحد:
      {"conversation_id": "...", "request_id": "...",
       "question_id": "q1", "choice_id": "c1"}

    أو للاختيار المتعدد:
      {"conversation_id": "...", "request_id": "...",
       "question_id": "q1", "choice_ids": ["c1","c2"]}
    """
    try:
        jwt, _ = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))

    b = _body()
    cid = b.get("conversation_id")
    rid = b.get("request_id")
    if not cid:
        return _err(400, "conversation_id مطلوب")
    if not rid:
        return _err(400, "request_id مطلوب (من حدث SSE)")

    action = b.get("action") or "answer"
    answers = b.get("answers")

    # نجمع من الصيغة المبسطة لو answers مش موجودة
    if answers is None:
        qid = b.get("question_id")
        if qid:
            if "choice_ids" in b:
                answers = {qid: {"choiceIds": list(b["choice_ids"])}}
            elif "choice_id" in b:
                answers = {qid: {"choiceId": b["choice_id"]}}
            elif "text" in b:
                answers = {qid: {"text": b["text"]}}
            else:
                answers = {qid: {}}
        else:
            answers = {}

    # لازم dictionary
    if not isinstance(answers, dict):
        return _err(400, "answers لازم تكون dictionary {questionId: {...}} — مش list")

    payload = {"requestId": rid, "action": action, "answers": answers}
    base = request.host_url.rstrip("/")

    def _attach_files_to_response(resp, status):
        """يلحق الملفات الجاهزة بالرد (لو فيه أي ملف في المحادثة)."""
        try:
            files = _collect_files_from_conversation(jwt, cid, base)
            if files:
                try:
                    body = resp.get_json()
                except Exception:
                    body = None
                if isinstance(body, dict):
                    body["files"] = files
                    body["files_count"] = len(files)
                    return jsonify(body), status
        except Exception:
            pass
        return resp, status

    # بعد الإجابة الوكيل بيكمّل شغله — ممكن ياخد دقايق (بناء تطبيق مثلاً)
    #
    # ⚠️ مهم: مانستناش الرد هنا. لو استنينا، الخيط بيتقفل لحد 600 ثانية
    # وبيتخنق السيرفر كله (1 worker × 6 threads). فبنبعت في الخلفية فورًا
    # وبنرجّع accepted. التطبيق بيسمع النتيجة من /api/conversations/events/stream
    # أو /api/wait_reply.
    def _fire():
        try:
            with _httpx(30, read=1800) as c:
                c.post(CHAT + "/v1/conversations/%s/clarify" % cid,
                       json=payload, headers=_mode_headers(jwt))
        except Exception:
            pass

    # لو الطلب بيطلب صراحة الانتظار (wait=1) نستنى — وإلا fire-and-forget
    if str(b.get("wait", "")).lower() in ("1", "true", "yes"):
        try:
            with _httpx(60, read=600) as c:
                r = c.post(CHAT + "/v1/conversations/%s/clarify" % cid,
                           json=payload, headers=_mode_headers(jwt))
            _res = _wrap(r)
            if isinstance(_res, tuple):
                resp, status = _res
            else:
                resp, status = _res, 200
            return _attach_files_to_response(resp, status)
        except httpx.TimeoutException:
            pass
        except Exception as e:
            return _err(502, "فشل الاستفتاء: %s" % str(e)[:200])

    _fire()
    return jsonify({
        "ok": True,
        "accepted": True,
        "resumed": True,
        "conversation_id": cid,
        "request_id": rid,
        "note": "الإجابة اتسجلت — الوكيل بيكمل شغل. تابع عبر /api/conversations/events/stream",
    })


# ============================================================
# تحميل الملفات — رابط دائم عبر سيرفرنا (مش بيتأثر بانتهاء صلاحية سارفام)
# ============================================================
# ============================================================
# ربط المحادثات بأصحابها — عشان التحميل يشتغل مع أي حساب
# ============================================================
import threading as _own_threading
_CONV_OWNERS = {}                  # {conversation_id: {"jwt":..., "session":..., "created": ts}}
_CONV_OWNERS_FILE = "/opt/mode-api/conv_owners.json"
_OWN_LOCK = _own_threading.Lock()

def _load_conv_owners():
    # No persistent or cross-request conversation ownership mapping.
    return

def _save_conv_owners():
    return

def _register_conv_owner(cid, jwt="", session=""):
    return

def _get_conv_owner_jwt(cid):
    return None


# ============================================================
# البحث عن صاحب محادثة غير مربوطة — نجرب كل الحسابات
# ============================================================
_CONV_OWNER_CACHE = {}    # {cid: jwt} — كاش نتايج البحث
_CONV_OWNER_CAP = 300     # حد أقصى — منعًا لتسريب الذاكرة


def _trim_owner_cache_locked():
    """يقلّم الكاش لو زاد عن الحد. لازم يُستدعى والـ _OWN_LOCK متقفل."""
    global _CONV_OWNER_CACHE
    if len(_CONV_OWNER_CACHE) <= _CONV_OWNER_CAP:
        return
    # نشيل الأقدم (dict بيحافظ على ترتيب الإدخال)
    drop = len(_CONV_OWNER_CACHE) - _CONV_OWNER_CAP
    for k in list(_CONV_OWNER_CACHE.keys())[:drop]:
        _CONV_OWNER_CACHE.pop(k, None)

def _discover_conv_owner(cid):
    # Do not probe other users’ accounts to find file owners.
    return None


_DEFAULT_JWT_CACHE = {"jwt": "", "exp": 0}
# كلمة سر الحساب الافتراضي اللي بيتعمل/بيتحدث تلقائياً (نفس حساب الاختبار)
DEFAULT_SERVICE_PASSWORD = os.environ.get("MODE_DEFAULT_PASSWORD", "123456789")

def _default_service_jwt():
    # Do not use a shared fallback account for unauthenticated files.
    raise RuntimeError("account authentication required")


def _parse_bearer():
    """يجيب التوكن من الهيدر أو من query param token (للمتصفح/التحميل المباشر)."""
    auth = request.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    sess = (request.headers.get("X-Session-Token") or "").strip()
    if sess:
        try:
            return _session_to_jwt(sess)
        except Exception:
            pass
    tok = (request.args.get("token") or "").strip()
    if tok:
        if tok.startswith("ory_st_"):
            try:
                return _session_to_jwt(tok)
            except Exception:
                return ""
        return tok
    return ""


def _get_download_url(jwt: str, cid: str, aid: str, disposition: str = "attachment"):
    """يجيب رابط التحميل المؤقت من سارفام."""
    with _httpx(30) as c:
        r = c.get(CHAT + "/v1/conversations/%s/artifacts/%s/download-url" % (cid, aid),
                  params={"disposition": disposition},
                  headers=_mode_headers(jwt))
    if r.status_code >= 400:
        return None, (_clean_error(r) if r.content else "HTTP %s" % r.status_code)
    d = r.json() if r.content else {}
    url = (d.get("url") or (d.get("data") or {}).get("url") or "").strip()
    return (url or None), None


@app.get("/api/call-stream")
def call_stream():
    """GET بث SSE من أي مسار سارفام — بيحافظ على Last-Event-ID.

    /api/call-stream?path=/v1/conversations/<cid>/stream&qs=reconnectFlag=true
    """
    try:
        jwt, _ = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))

    path = (request.args.get("path") or "").strip()
    qs = (request.args.get("qs") or "").strip()
    if not path:
        return _err(400, "محتاج path")

    url = CHAT + path
    if qs:
        url += ("?" + qs)

    extra = {}
    lei = request.headers.get("Last-Event-ID")
    if lei:
        extra["Last-Event-ID"] = lei

    def gen():
        yield from _sse_proxy_generator(jwt, "GET", url, None, None, extra or None)

    return Response(stream_with_context(gen()), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache",
                             "X-Accel-Buffering": "no",
                             "Connection": "keep-alive"})


@app.get("/api/files/<cid>/_list")
def files_by_cid(cid):
    """قائمة ملفات محادثة بالـ cid فقط — بدون token.

    بيستخدم جدول ربط المحادثات عشان يلاقي صاحبها، فشغال مع أي حساب.
    """
    # 1) صاحب المحادثة من الجدول
    jwt = _get_conv_owner_jwt(cid)
    # 2) لو مش مربوط → بحث
    if not jwt:
        jwt = _discover_conv_owner(cid)
    # 3) خطة أخيرة — الحساب الافتراضي
    if not jwt:
        try:
            jwt, _ = _default_service_jwt()
        except Exception:
            pass
    if not jwt:
        return _err(404, "مش قادر ألاقي حساب للمحادثة دي")

    base = request.host_url.rstrip("/")
    files = _collect_files_from_conversation(jwt, cid, base)
    return jsonify({"ok": True, "count": len(files), "files": files})


@app.get("/api/files/<cid>/<aid>")
def file_download(cid, aid):
    """تحميل ملف — رابط دائم من عندنا.

    في المتصفح:
      http://SERVER/api/files/<cid>/<aid>?token=<jwt_or_session>
    redirect مباشر:
      http://SERVER/api/files/<cid>/<aid>?redirect=1&token=...
    أو بالهيدر:
      Authorization: Bearer <jwt>
    """
    jwt = _parse_bearer()
    disposition = request.args.get("disposition") or "attachment"

    if not jwt:
        jwt = (request.headers.get("X-Default-JWT") or "").strip()

    # ✅ الأهم: نستخدم حساب صاحب المحادثة (مش الحساب الافتراضي)
    owner_jwt = _get_conv_owner_jwt(cid)
    if not owner_jwt:
        # المحادثة مش مربوطة (اتعملت قبل نظام الربط) → ندوّر عليها
        owner_jwt = _discover_conv_owner(cid)
    if owner_jwt:
        jwt = owner_jwt

    # لو المحادثة مش مربوطة ولا فيه token → نجرب الحساب الافتراضي
    tried_default = False
    if not jwt:
        try:
            jwt, _ = _default_service_jwt()
            tried_default = True
        except Exception as e:
            return _err(401, "محتاج token في query (?token=) أو Authorization: Bearer — %s" % str(e)[:100])

    url, err = _get_download_url(jwt, cid, aid, disposition)

    # لو فشل بحساب صاحب المحادثة → نجرب الحساب الافتراضي كخطة بديلة
    if not url and owner_jwt and not tried_default:
        try:
            fallback_jwt, _ = _default_service_jwt()
            url2, err2 = _get_download_url(fallback_jwt, cid, aid, disposition)
            if url2:
                url = url2
                err = None
        except Exception:
            pass
    if not url:
        return _err(502, "فشل جلب رابط التحميل: %s" % err)

    if (request.args.get("redirect") or "") in ("1", "true", "yes"):
        from flask import redirect
        return redirect(url, code=302)

    # ===== ستريمنج بدل تحميل الملف كله في الرام =====
    # كان: r = c.get(url) → Response(r.content) — ملف 55MB = 55MB رام لكل طلب.
    # 3 عملاء بيحمّلوا باستمرار = RSS 188MB+ → السيرفر يتخنق (OOM/swap).
    # دلوقتي: نمرر الاستريم حتة حتة (64KB) — استهلاك الرام ثابت مهما كان الحجم.
    try:
        cli = httpx.Client(timeout=httpx.Timeout(60.0, read=300.0),
                           follow_redirects=True,
                           limits=httpx.Limits(max_keepalive_connections=0))
        r = cli.send(cli.build_request("GET", url), stream=True)
        if r.status_code >= 400:
            code = r.status_code
            r.close(); cli.close()
            return _err(code, "فشل تحميل الملف من التخزين")

        headers_out = {"Content-Type": r.headers.get("content-type", "application/octet-stream")}
        cd = r.headers.get("content-disposition")
        if cd:
            headers_out["Content-Disposition"] = cd
        cl = r.headers.get("content-length")
        if cl:
            headers_out["Content-Length"] = cl

        def _gen():
            try:
                for chunk in r.iter_bytes(65536):
                    yield chunk
            except Exception:
                pass
            finally:
                try: r.close()
                except Exception: pass
                try: cli.close()
                except Exception: pass

        return Response(stream_with_context(_gen()), status=200, headers=headers_out)
    except Exception as e:
        return _err(502, "فشل Proxy التحميل: %s" % str(e)[:200])


@app.post("/api/files/list")
def files_list():
    """قائمة ملفات المحادثة مع روابط تحميل دائمة."""
    try:
        jwt, _ = _resolve_jwt()
    except RuntimeError as e:
        return _err(401, str(e))
    b = _body()
    cid = (b.get("conversation_id") or "").strip()
    if not cid:
        return _err(400, "conversation_id مطلوب")
    base = request.host_url.rstrip("/")
    files = _collect_files_from_conversation(jwt, cid, base)
    return jsonify({"ok": True, "count": len(files), "files": files})


@app.get("/api/coverage")
def coverage():
    """تقرير تغطية كامل — بيعدّ الـ endpoints لكل خدمة ويأكد الـ 127."""
    from collections import Counter
    eps = _load_endpoints()
    per_service = Counter(e.get("service") or "?" for e in eps)
    total = len(eps)
    expected = 127
    return jsonify({
        "ok": True,
        "total": total,
        "expected_from_zip": expected,
        "match": total == expected,
        "per_service": dict(sorted(per_service.items())),
        "services_callable": sorted(SERVICES.keys()),
        "note_ar": ("كل الـ 127 نقطة موجودة" if total == expected
                    else "تحذير: العدد لا يساوي 127"),
    })


_start_watchdog()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8802"))
    # threaded=True مع حد أقصى للـ threads — منعًا لاستهلاك الذاكرة بلا حدود
    app.run(host="0.0.0.0", port=port, threaded=True)
