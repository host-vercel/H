#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sarvam Account API — باسورد إجباري + حساب دائم مربوط بالباسورد فقط
====================================================================
الفكرة:
  • الباسورد هو هوية الحساب الوحيدة. مفيش ربط بالـ IP خالص.
  • نفس الباسورد على أي جهاز / أي شبكة / أي VPN → نفس الحساب بالظبط.
  • لو الجلسة ماتت أو التوكن خلص، بيستعيدها تلقائيًا:
    يفتح إيميل الحساب → يبعت كود دخول → يدخل → جلسة جديدة.

المسارات:
  POST /api/signup          {"password": "...", "device": "optional-id"}
      - الباسورد موجود       → يرجّع نفس الحساب (ويصلّح الجلسة لو مكسورة)
      - الباسورد جديد        → ينشئ حساب جديد (بحد أقصى N لكل IP)
  POST /api/restore         {"password": "..."}
      - استعادة قسرية: يجدّد الجلسة من الإيميل حتى لو الجلسة القديمة شغالة
  POST /api/heartbeat       {"password": "..."}
      - يرجّع الحساب لو الجلسة صالحة، ولا يصلّحها لو مكسورة
  GET  /health
"""
import os
import sys
import json
import random
import string
import hashlib
import traceback
import threading
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sarvam_signup as sv

from flask import Flask, request, jsonify

app = Flask(__name__)

STORAGE_FILE = os.environ.get(
    "STORAGE_FILE",
    os.path.join(
        "/tmp/mode-accounts" if os.environ.get("VERCEL") else os.path.dirname(os.path.abspath(__file__)),
        "accounts_store.json",
    ),
)

# لو ورا reverse proxy — نصدّق الهيدرز
TRUST_PROXY = os.environ.get("TRUST_PROXY", "1") == "1"

# حد أمان ضد السبام بس — الحساب نفسه مش مربوط بالـ IP
MAX_ACCOUNTS_PER_IP = int(os.environ.get("MAX_ACCOUNTS_PER_IP", "3"))

_STORE_LOCK = threading.RLock()


# ----------------------------- تخزين -----------------------------
def _load():
    try:
        with open(STORAGE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else [data]
    except Exception:
        return []


def _save_all(data):
    tmp = STORAGE_FILE + ".tmp"
    os.makedirs(os.path.dirname(STORAGE_FILE) or ".", exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STORAGE_FILE)


ENCRYPTION_KEY = os.environ.get(
    "MODE_ENCRYPTION_KEY",
    "mode-agent-default-key-change-me-2026",
).encode("utf-8")


def _enc_password(password):
    """تشفير الباسورد عشان نقدر نرجّعه في الاستعادة بالـ IP.

    بنستخدم AES-GCM لو cryptography متاح (آمن)، وإلا fallback لـ XOR+HMAC
    (مش مثالي بس أحسن من plaintext).
    """
    if not password:
        return ""
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        import base64 as _b64
        key = hashlib.sha256(ENCRYPTION_KEY).digest()
        nonce = os.urandom(12)
        ct = AESGCM(key).encrypt(nonce, password.encode("utf-8"), b"mode-pw")
        return "gcm:" + _b64.urlsafe_b64encode(nonce + ct).decode()
    except Exception:
        pass
    try:
        import base64 as _b64
        import hmac as _hmac
        key = hashlib.sha256(b"xor::" + ENCRYPTION_KEY).digest()
        data = password.encode("utf-8")
        ks = b"".join(key[i % len(key)].to_bytes(1, "big") for i in range(len(data)))
        xored = bytes(a ^ b for a, b in zip(data, ks))
        mac = _hmac.new(key, xored, hashlib.sha256).digest()[:8]
        return "xor:" + _b64.urlsafe_b64encode(xored + mac).decode()
    except Exception:
        return ""


def _dec_password(enc):
    """فك تشفير الباسورد المحفوظ."""
    if not enc:
        return ""
    try:
        import base64 as _b64
        if enc.startswith("gcm:"):
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            key = hashlib.sha256(ENCRYPTION_KEY).digest()
            raw = _b64.urlsafe_b64decode(enc[4:].encode())
            nonce, ct = raw[:12], raw[12:]
            return AESGCM(key).decrypt(nonce, ct, b"mode-pw").decode("utf-8")
        if enc.startswith("xor:"):
            import hmac as _hmac
            key = hashlib.sha256(b"xor::" + ENCRYPTION_KEY).digest()
            raw = _b64.urlsafe_b64decode(enc[4:].encode())
            xored, mac = raw[:-8], raw[-8:]
            if not _hmac.compare_digest(mac, _hmac.new(key, xored, hashlib.sha256).digest()[:8]):
                return ""
            ks = b"".join(key[i % len(key)].to_bytes(1, "big") for i in range(len(xored)))
            return bytes(a ^ b for a, b in zip(xored, ks)).decode("utf-8")
    except Exception:
        return ""
    return ""


def _pw_hash(password):
    return hashlib.sha256(("mode::" + password).encode("utf-8")).hexdigest()


def _find_by_password(store, password):
    """يدور بالباسورد — يدعم الصيغة الجديدة والقديمة (migration)."""
    h = _pw_hash(password)
    legacy = hashlib.sha256(password.encode("utf-8")).hexdigest()
    for rec in store:
        ph = rec.get("password_hash", "")
        if ph == h:
            # لو الباسورد مش محفوظ مشفّر، نحفظه — بقى معانا الخام دلوقتي
            if not rec.get("password_enc"):
                rec["password_enc"] = _enc_password(password)
            return rec
        if ph == legacy:
            # حساب قديم: نرقّي الـ hash للصيغة الجديدة ونحفظ
            rec["password_hash"] = h
            rec.pop("legacy_hash", None)
            rec["hash_migrated_at"] = datetime.now().isoformat()
            # نحفظ الباسورد مشفّر — بقى معانا الخام دلوقتي
            rec["password_enc"] = _enc_password(password)
            return rec
    return None


def _find_by_user(store, username):
    u = (username or "").strip().lower()
    for rec in store:
        if str(rec.get("user", "")).strip().lower() == u:
            return rec
    return None


def _find_by_device(store, device):
    """كل الحسابات المرتبطة ببصمة جهاز معينة."""
    if not device:
        return []
    return [r for r in store if device in (r.get("devices") or [])]


def _device_owner(store, device):
    """صاحب الجهاز — واحد فقط. لو فيه أكتر ناخد الأحدث ونفكّ ربط الباقي."""
    owners = _find_by_device(store, device)
    if not owners:
        return None
    owners = sorted(owners, key=lambda r: r.get("created_at", ""))
    owner = owners[-1]
    # جهاز واحد = حساب واحد: نفكّ ربط الأجهزة القديمة
    for r in owners[:-1]:
        if device in (r.get("devices") or []):
            r["devices"] = [d for d in r["devices"] if d != device]
            r.setdefault("device_unlinked_at", datetime.now().isoformat())
    return owner


def _accounts_by_ip(store, ip):
    if not ip:
        return []
    return [r for r in store if r.get("ip") == ip]


def _client_ip():
    if TRUST_PROXY:
        xff = request.headers.get("X-Forwarded-For", "")
        if xff:
            return xff.split(",")[0].strip()
    return request.remote_addr or ""


# ----------------------------- مساعدات -----------------------------
def err(status, msg, **extra):
    body = {"ok": False, "error": msg}
    body.update(extra)
    return jsonify(body), status


def _jwt_expired(rec):
    exp = rec.get("jwt_expires_at")
    if not exp:
        return True
    try:
        exp_dt = datetime.fromisoformat(exp.replace("Z", "+00:00"))
        if exp_dt.tzinfo is None:
            exp_dt = exp_dt.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) >= exp_dt
    except Exception:
        return True


def _refresh_from_session(rec):
    """يولّد JWT جديد من الجلسة المحفوظة (لو الجلسة نفسها لسه حيّة)."""
    st = rec.get("session_token") or ""
    if not st:
        return False
    info = sv.session_to_jwt(st)
    rec["jwt"] = info.get("token")
    rec["jwt_expires_at"] = info.get("expires_at")
    rec["jwt_refreshed_at"] = datetime.now().isoformat()
    rec.pop("session_expired", None)
    return bool(rec.get("jwt"))


def _restore_session(rec):
    """استعادة كاملة: نفتح إيميل الحساب، نطلب كود دخول، ندخل، نجيب جلسة جديدة.

    دي اللي بتخلّي الحساب يعيش للأبد طالما الباسورد مع المستخدم —
    بغض النظر عن الجهاز أو الشبكة أو الـ VPN.
    """
    email = rec.get("email")
    mpw = rec.get("mail_password")
    if not email or not mpw:
        raise RuntimeError("الحساب مش متسجل عليه إيميل — مش قادر أستعيده.")

    mail_base = rec.get("mail_provider") or sv.MAILTM_BASE
    if mail_base not in (sv.MAILTM_BASE, "https://api.duckmail.sbs"):
        raise RuntimeError("unsupported mailbox provider")
    tm = sv.TempMail(base=mail_base)
    tm.address = email
    tm.password = mpw
    st, tok = sv.http_json("POST", mail_base + "/token",
                           body={"address": email, "password": mpw})
    if st != 200 or not isinstance(tok, dict) or not tok.get("token"):
        raise RuntimeError("صندوق الإيميل مش متاح (status=%s)" % st)
    tm.token = tok["token"]

    flow = sv.login_send_code(email)
    code = tm.wait_for_code({}, None, timeout=240)
    session_token = sv.login_verify(flow, email, code)
    info = sv.session_to_jwt(session_token)

    rec["session_token"] = session_token
    rec["jwt"] = info.get("token")
    rec["jwt_expires_at"] = info.get("expires_at")
    rec["jwt_refreshed_at"] = datetime.now().isoformat()
    rec["restored_count"] = int(rec.get("restored_count", 0)) + 1
    rec.pop("session_expired", None)
    return True


def _ensure_alive(rec, store, force_restore=False, allow_restore=True):
    """يتأكد إن الحساب عنده JWT شغال، ويصلّحه بكل الطرق المتاحة."""
    if not force_restore:
        # 1) التوكن لسه صالح — مفيش حاجة نعملها
        if rec.get("jwt") and not _jwt_expired(rec):
            return rec
        # 2) التوكن خلص بس الجلسة لسه حيّة — تجديد سريع
        if rec.get("session_token"):
            try:
                _refresh_from_session(rec)
                _persist(rec, store)
                return rec
            except Exception:
                rec["session_expired"] = True

    # 3) استعادة من الإيميل (الأبطأ والأقوى)
    if allow_restore:
        try:
            _restore_session(rec)
            _persist(rec, store)
        except Exception as e:
            rec["restore_error"] = str(e)[:300]
    return rec


def _persist(rec, store):
    with _STORE_LOCK:
        for i, r in enumerate(store):
            if r.get("user") == rec.get("user"):
                store[i] = rec
                break
        else:
            store.append(rec)
        _save_all(store)


def _public(rec, reveal_password=False):
    out = {
        "user": rec.get("user"),
        "email": rec.get("email"),
        "session_token": rec.get("session_token"),
        "jwt": rec.get("jwt"),
        "jwt_expires_at": rec.get("jwt_expires_at"),
        "sub_id": rec.get("sub_id"),
        "org_id": rec.get("org_id"),
        "workspace_id": rec.get("workspace_id"),
        "created_at": rec.get("created_at"),
        "devices": rec.get("devices", []),
        **( {"session_expired": True} if rec.get("session_expired") else {} ),
        **( {"restore_error": rec.get("restore_error")} if rec.get("restore_error") else {} ),
    }
    if reveal_password:
        pw = _dec_password(rec.get("password_enc", ""))
        if pw:
            out["password"] = pw
        elif rec.get("password_plain_hint"):
            # حسابات قديمة — بنرجع الباسورد المشتق لو كان auto
            out["password"] = rec.get("password_plain_hint", "")
    return out


# ----------------------------- تسجيل حساب جديد -----------------------------
def _create_account(password, ip, device=""):
    username = "sv" + "".join(random.choices(string.ascii_lowercase + string.digits, k=8))

    doms = []
    mail_base = None
    provider_errors = []
    for candidate in ("https://api.duckmail.sbs", sv.MAILTM_BASE, "https://api.mail.gw"):
        host = candidate.split("//", 1)[-1]
        try:
            st, data = sv.http_json("GET", candidate + "/domains")
            found = data if isinstance(data, list) else (data.get("hydra:member") or data.get("member") or [])
            if st == 200 and found:
                doms, mail_base = found, candidate
                break
            provider_errors.append("%s status=%s" % (host, st))
        except sv.RateLimitError:
            raise
        except Exception as e:
            provider_errors.append("%s %s: %s" % (host, type(e).__name__, str(e)[:80]))
            continue
    if not doms or not mail_base:
        raise RuntimeError("temporary mailbox providers unavailable (%s)" % "; ".join(provider_errors)[:220])

    store_now = _load()
    used = {str(r.get("email", "")).lower() for r in store_now}
    clean = "".join(ch for ch in username.lower() if ch.isalnum())[:24] or "user"
    email = None
    mail_password = None
    for _ in range(8):
        domain = random.choice(doms).get("domain")
        if not domain:
            continue
        local = clean if random.random() < 0.7 else clean + "".join(random.choices(string.digits, k=4))
        address = "%s@%s" % (local, domain)
        if address.lower() in used:
            continue
        pw = "Pw" + "".join(random.choices(string.ascii_letters + string.digits, k=10)) + "!9"
        st2, _res = sv.http_json("POST", mail_base + "/accounts",
                                 body={"address": address, "password": pw, **({"expiresIn": 0} if mail_base.endswith("duckmail.sbs") else {})})
        if st2 in (200, 201):
            st3, tok = sv.http_json("POST", mail_base + "/token",
                                    body={"address": address, "password": pw})
            if st3 == 200 and isinstance(tok, dict) and tok.get("token"):
                email, mail_password = address, pw
                break
    if not email:
        raise RuntimeError("مش قادر أعمل إيميل مؤقت — جرّب تاني.")

    tm = sv.TempMail(base=mail_base)
    tm.address, tm.password, tm.token = email, mail_password, tok["token"]

    existing_ids = tm.list_ids()
    flow_id = sv.register_send_code(email, username)
    code = tm.wait_for_code(existing_ids, subject_hint="registration")

    session_token = None
    last_exc = None
    for _ in range(max(1, int(os.environ.get("SARVAM_OTP_RETRIES", "3")))):
        try:
            session_token = sv.register_verify(flow_id, email, username, code)
            break
        except RuntimeError as e:
            last_exc = e
            existing_ids = tm.list_ids()
            flow_id = sv.register_send_code(email, username)
            code = tm.wait_for_code(existing_ids)
    if not session_token:
        raise RuntimeError("Registration failed: %s" % last_exc)

    info = sv.session_to_jwt(session_token)
    rec = {
        "user": username,
        "password_hash": _pw_hash(password),
        "password_enc": _enc_password(password),
        "email": email,
        "mail_password": mail_password,
        "mail_provider": mail_base,
        "ip": ip,
        "ip_first": ip,
        "created_at": datetime.now().isoformat(),
        "session_token": session_token,
        "jwt": info.get("token"),
        "jwt_expires_at": info.get("expires_at"),
        "sub_id": info.get("sub_id"),
        "org_id": info.get("org_id"),
        "workspace_id": info.get("workspace_id"),
        "devices": [device] if device else [],
    }
    return rec


# ----------------------------- المسارات -----------------------------
@app.get("/")
def root():
    return jsonify({
        "service": "Sarvam Account API",
        "model": "password-only identity (no IP linking)",
        "usage": 'POST /api/signup  body: {"password": "your_password"}',
        "restore": 'POST /api/restore body: {"password": "your_password"}',
        "endpoints": ["POST /api/signup", "POST /api/restore", "POST /api/heartbeat",
                      "POST /api/accounts/list", "GET /api/user/<username>", "GET /health"],
    })


@app.get("/health")
def health():
    return jsonify({"ok": True, "time": datetime.now().isoformat()})


_BOT_PROVISION_LOCK = threading.Lock()
_BOT_COOLDOWN_PATH = os.path.join(os.path.dirname(STORAGE_FILE), 'bot-signup-cooldown')

def _bot_cooldown_remaining():
    try:
        with open(_BOT_COOLDOWN_PATH, encoding='ascii') as f:
            return max(0, int(float(f.read().strip()) - time.time()) + 1)
    except (OSError, ValueError):
        return 0

def _set_bot_cooldown(seconds):
    deadline = time.time() + max(1, int(seconds))
    temp = _BOT_COOLDOWN_PATH + '.tmp'
    os.makedirs(os.path.dirname(_BOT_COOLDOWN_PATH) or '.', exist_ok=True)
    with open(temp, 'w', encoding='ascii') as f:
        f.write(str(deadline))
    os.chmod(temp, 0o600)
    os.replace(temp, _BOT_COOLDOWN_PATH)

@app.post("/api/internal/bot-signup")
def api_bot_signup():
    # Only the local bot, holding a separately provisioned secret, can use this path.
    import hmac
    secret = os.environ.get("MODE_BOT_INTERNAL_SECRET", "")
    supplied = request.headers.get("X-Mode-Bot-Secret", "")
    # On Vercel the bot reaches this route over HTTPS, so the loopback check is dropped there.
    trusted_origin = request.remote_addr in ("127.0.0.1", "::1") or os.environ.get("VERCEL") == "1"
    if not trusted_origin or not secret or not hmac.compare_digest(secret.encode('utf-8'), supplied.encode('utf-8')):
        return err(403, "forbidden")
    body = request.get_json(silent=True) or {}
    password = str(body.get("password") or "")
    if not 32 <= len(password) <= 128:
        return err(400, "invalid password")
    # Do not tie up the shared account-store lock during mailbox/network polling.
    if not _BOT_PROVISION_LOCK.acquire(blocking=False):
        return err(503, "provisioning busy")
    try:
        with _STORE_LOCK:
            store = _load()
            rec = _find_by_password(store, password)
            if rec:
                _ensure_alive(rec, store, allow_restore=True)
                _persist(rec, store)
                return jsonify({"ok": True, "existing": True, "account": _public(rec)})
        remaining = _bot_cooldown_remaining()
        if remaining:
            return err(429, "provider rate limited", code="provider_rate_limited", retry_after=remaining)
        rec = _create_account(password, "bot-internal", "")
        with _STORE_LOCK:
            store = _load()
            existing = _find_by_password(store, password)
            if existing:
                return jsonify({"ok": True, "existing": True, "account": _public(existing)})
            store.append(rec)
            _save_all(store)
        return jsonify({"ok": True, "existing": False, "account": _public(rec)})
    except sv.RateLimitError as e:
        _set_bot_cooldown(e.retry_after)
        app.logger.warning("bot account provisioning paused due to upstream rate limit")
        return err(429, "provider rate limited", code="provider_rate_limited", retry_after=e.retry_after)
    except Exception as e:
        app.logger.warning("bot account provisioning failed type=%s detail=%s",
                           type(e).__name__, str(e)[:200])
        return jsonify({"ok": False, "error": "account provisioning failed",
                        "detail": (type(e).__name__ + ": " + str(e))[:200]}), 502
    finally:
        _BOT_PROVISION_LOCK.release()

@app.post("/api/signup")
def api_signup():
    try:
        body = request.get_json(silent=True) or {}
        password = (body.get("password") or "").strip()
        device = str(body.get("device") or "")[:64]
        if not password:
            return err(400, 'محتاج {"password":"كلمة_السر"}')
        if not (4 <= len(password) <= 128):
            return err(400, "الباسورد لازم يكون 4 حروف على الأقل", code="bad_password")

        ip = _client_ip()
        with _STORE_LOCK:
            store = _load()

            # 0) الجهاز مربوط بحساب؟ → ده حسابه الوحيد. مفيش حساب تاني من نفس الجهاز.
            if device:
                dev_owner = _device_owner(store, device)
                if dev_owner and _find_by_password(store, password) is not dev_owner:
                    # المستخدم بيرفع نفس الجهاز بباسورد مختلف → نفشل بوضوح
                    if not _find_by_password(store, password):
                        _save_all(store)  # نحفظ فكّ الربط
                        return err(
                            409,
                            "الجهاز ده عليه حساب بالفعل. استخدم «استعادة تلقائية من الجهاز» "
                            "أو اكتب الباسورد الصح.",
                            code="device_has_account",
                            account=_public(dev_owner, reveal_password=True),
                        )

            # 1) الباسورد موجود؟ → نفس الحساب، ونربط الجهاز بيه (لو جهاز جديد)
            existing = _find_by_password(store, password)
            if existing:
                if device:
                    # الجهاز يتنقل للحساب ده — ونفكّه من أي حساب تاني
                    for r in store:
                        if r is not existing and device in (r.get("devices") or []):
                            r["devices"] = [d for d in r["devices"] if d != device]
                    for dv in [device] + ([str(body.get("device_full"))[:80]] if body.get("device_full") else []):
                        if dv and dv not in existing.get("devices", []):
                            existing.setdefault("devices", []).append(dv)
                    # نحفظ تاريخ البصمات (لو ANDROID_ID اتغير بعد إعادة تثبيت)
                    hist = existing.setdefault("device_history", [])
                    if device not in hist:
                        hist.append(device)
                        existing["device_history"] = hist[-12:]
                _ensure_alive(existing, store, allow_restore=True)
                _persist(existing, store)
                return jsonify({"ok": True, "existing": True, "restored": True,
                                "account": _public(existing)})

            # 2) حد أمان لكل IP — ضد السبام فقط، مش هوية الحساب
            ip_accounts = _accounts_by_ip(store, ip)
            if ip and len(ip_accounts) >= MAX_ACCOUNTS_PER_IP:
                return err(
                    409,
                    "الحد الأقصى للحسابات الجديدة من الشبكة دي (%d). "
                    "لو عندك حساب، اكتب باسورده عشان يفتح." % MAX_ACCOUNTS_PER_IP,
                    code="ip_limit", max_accounts=MAX_ACCOUNTS_PER_IP,
                )

            # 3) حساب جديد
            rec = _create_account(password, ip, device)
            store.append(rec)
            _save_all(store)
            return jsonify({"ok": True, "existing": False, "account": _public(rec)})

    except RuntimeError as e:
        return err(502, str(e))
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return err(500, "internal: %s" % e)


@app.post("/api/restore-device")
@app.get("/api/restore-device")
def api_restore_device():
    """استعادة تلقائية ببصمة الجهاز — جهاز واحد = حساب واحد.

    POST /api/restore-device  body: {"device": "dev_xxxxxxxxxxxx"}
    GET  /api/restore-device?device=dev_xxxxxxxxxxxx

    بيرجّع الحساب المرتبط بالجهاز ده + الباسورد (عشان التطبيق يعرضه).
    لو الجهاز جديد تمامًا → 404 (التطبيق يعرض شاشة الباسورد).
    """
    try:
        body = request.get_json(silent=True) or {}
        device = (body.get("device") or request.args.get("device") or "").strip()
        if not device:
            return err(400, "محتاج بصمة الجهاز", code="no_device")
        device = device[:80]

        with _STORE_LOCK:
            store = _load()
            # مطابقة دقيقة فقط — ممنوع أي prefix matching
            # (prefix كان بيسمح لأي بصمة قصيرة بفتح حساب شخص تاني)
            if len(device) < 16:
                return err(400, "بصمة الجهاز غير صالحة — حدّث التطبيق",
                           code="bad_device")
            owner = _find_by_device(store, device)
            if not owner and body.get("device_full"):
                # التطبيقات القديمة (4.x) كانت بتبعت بصمة (عتاد + ANDROID_ID).
                # النوع ده بيتغير بعد إعادة التثبيت — فمبنستخدمهوش كمصدر وحيد،
                # لكن بنقبله لو التطبيق بعت الاتنين مع بعض.
                full = str(body["device_full"])[:80]
                if len(full) >= 16:
                    owner = _find_by_device(store, full)
            if not owner:
                return err(404, "الجهاز ده مش مربوط بأي حساب — اكتب باسوردك.",
                           code="no_device_account")

            # جهاز مربوط بحساب واحد فقط — لو فيه أكتر (بيانات قديمة) ناخد الأحدث
            owner = sorted(owner, key=lambda r: r.get("created_at", ""))[-1]

            # نتأكد إن البصمة دي مسجلة في تاريخ الجهاز
            if device not in (owner.get("devices") or []):
                owner.setdefault("devices", []).append(device)
            hist = owner.setdefault("device_history", [])
            if device not in hist:
                hist.append(device)
                owner["device_history"] = hist[-12:]

            _ensure_alive(owner, store, allow_restore=True)
            _persist(owner, store)

            acc = _public(owner, reveal_password=True)
            if not acc.get("password"):
                # حساب قديم بلا باسورد محفوظ — نولّد واحد ونربطه بالجهاز
                new_pw = "dev-" + "".join(
                    random.choices(string.ascii_letters + string.digits, k=12))
                owner["password_hash"] = _pw_hash(new_pw)
                owner["password_enc"] = _enc_password(new_pw)
                acc["password"] = new_pw
                acc["password_generated"] = True
                _persist(owner, store)

            acc["device"] = device
            return jsonify({
                "ok": True,
                "restored": True,
                "by": "device",
                "device": device,
                "account": acc,
            })
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return err(500, "internal: %s" % e)


@app.post("/api/restore")
def api_restore():
    """استعادة قسرية بالباسورد — تتخطى الجلسة المكسورة تمامًا."""
    try:
        body = request.get_json(silent=True) or {}
        password = (body.get("password") or "").strip()
        if not password:
            return err(400, 'محتاج {"password":"كلمة_السر"}')
        with _STORE_LOCK:
            store = _load()
            rec = _find_by_password(store, password)
            if not rec:
                return err(404, "مفيش حساب بالباسورد ده — جرّب باسورد تاني أو اعمل حساب.",
                           code="no_account")
            _ensure_alive(rec, store, force_restore=True, allow_restore=True)
            _persist(rec, store)
            if not rec.get("jwt"):
                return err(502, "الاستعادة فشلت: %s" % rec.get("restore_error", "مش معروف"))
            return jsonify({"ok": True, "restored": True, "account": _public(rec)})
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return err(500, "internal: %s" % e)


@app.post("/api/heartbeat")
def api_heartbeat():
    """فحص سريع: هل الحساب شغال؟ (ومن غير استعادة لو مش محتاج)."""
    try:
        body = request.get_json(silent=True) or {}
        password = (body.get("password") or "").strip()
        if not password:
            return err(400, 'محتاج {"password":"كلمة_السر"}')
        with _STORE_LOCK:
            store = _load()
            rec = _find_by_password(store, password)
            if not rec:
                return err(404, "مفيش حساب بالباسورد ده", code="no_account")
            _ensure_alive(rec, store, allow_restore=True)
            _persist(rec, store)
            return jsonify({"ok": True, "alive": bool(rec.get("jwt")),
                            "account": _public(rec)})
    except Exception as e:
        return err(500, "internal: %s" % e)


@app.post("/api/accounts/list")
def api_accounts_list():
    store = _load()
    return jsonify({"ok": True, "count": len(store),
                    "accounts": [_public(r) for r in store]})


@app.get("/api/user/<username>")
def api_user(username):
    store = _load()
    rec = _find_by_user(store, username)
    if not rec:
        return err(404, "اليوزر ده ملوش حساب.")
    return jsonify({"ok": True, "account": _public(rec)})



# Restrict privileged account enumeration to direct local service calls.
@app.before_request
def _mode_local_account_admin_guard():
    if request.endpoint in ('api_accounts_list', 'api_user'):
        if request.remote_addr not in ('127.0.0.1', '::1') or request.headers.get('X-Forwarded-For') or request.headers.get('X-Real-IP'):
            return jsonify({'ok': False, 'error': 'forbidden'}), 403



if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8801"))
    app.run(host="0.0.0.0", port=port, threaded=True, debug=False)
