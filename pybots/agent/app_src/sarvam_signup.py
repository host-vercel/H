#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sarvam AI — Auto Signup with Temp Email + Token Printer
========================================================
يعمل على Pydroid 3 مباشرة (مكتبات ستاندرد فقط — مفيش pip install).

الوظائف:
  1) يعمل إيميل مؤقت تلقائي (mail.tm)
  2) يسجّل حساب Sarvam AI جديد بالإيميل ده (كود OTP بيوصل ويترصد أوتوماتيك)
  3) يطبع التوكن (JWT) ويحفظ كل البيانات في ملف

الفلو مبني على نفس طلبات تطبيق الأندرويد (Ory Kratos API flows):
  GET  login.sarvam.ai/identity/self-service/registration/api
  POST login.sarvam.ai/identity/self-service/registration?flow=...
  POST auth.sarvam.ai/api/v2/auth/jwt   (هيدر X-Session-Token)

الاستخدام في Pydroid:
  python sarvam_signup.py           # منيو تفاعلي
  python sarvam_signup.py -auto     # حساب واحد تلقائي بإيميل مؤقت
  python sarvam_signup.py -n EMAIL  # تسجيل بإيميلك (هتدخل الكود بنفسك)
  python sarvam_signup.py -l EMAIL  # دخول لحساب موجود
  python sarvam_signup.py -j TOKEN  # تحويل session token لـ JWT

ملحوظة: استخدمها لحساب واحد ليك شخصياً والتزم بشروط استخدام Sarvam.
"""

import json
import os
import re
import ssl
import sys
import time
import random
import string
import uuid
import urllib.request
import urllib.error
from datetime import datetime, timezone

# ----------------------------- الإعدادات -----------------------------
KRATOS_BASE = "https://login.sarvam.ai"
AUTH_BASE = "https://auth.sarvam.ai"
MAILTM_BASE = "https://api.mail.tm"

TOKEN_FILE = os.environ.get(
    "SARVAM_TOKEN_FILE",
    "/tmp/sarvam_tokens.json" if os.environ.get("VERCEL") else "sarvam_tokens.json",
)     # بيتحفظ جنب السكريبت

OTP_TIMEOUT = int(os.environ.get("SARVAM_OTP_TIMEOUT", "180"))   # ثواني انتظار الكود
OTP_POLL_INTERVAL = 4

BASE_HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/json",
    "User-Agent": "ktor-client",
    "x-app-version": "1.1.7",
    "x-app-version-code": "10107000",
    "x-platform": "mobile",
    "x-os": "android",
    # مهم: ممنوع نبعت Origin/Referer — Kratos بيرفضهم في API flows (CSRF guard)
}


# ----------------------------- أدوات مساعدة -----------------------------
def _ssl_ctx():
    """سياق TLS بحزمة شهادات موثوقة.

    urllib بيستخدم شهادات النظام، وفي بيئات زي Vercel مش موجودة أو فاضية، فالطلبات كلها
    بتفشل بـ CERTIFICATE_VERIFY_FAILED. certifi (المثبتة مع requests) فيها الشهادات
    كاملة، فبنستخدمها الأول ونرجع لشهادات النظام لو مش متاحة.
    """
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


class RateLimitError(RuntimeError):
    """An upstream provider requested that we slow down."""
    def __init__(self, retry_after=900):
        self.retry_after = max(1, int(retry_after))
        super().__init__('upstream rate limit')

def http_json(method, url, body=None, headers=None, timeout=30, retry_unverified=True):
    """طلب HTTP يرجّع (status, dict_or_text)."""
    h = dict(BASE_HEADERS)
    if headers:
        h.update(headers)
    h.setdefault("x-request-id", str(uuid.uuid4()))

    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_ssl_ctx()) as r:
            raw = r.read().decode("utf-8", "replace")
            status = r.status
    except urllib.error.HTTPError as e:
        if e.code == 429:
            import email.utils, time
            value = e.headers.get('Retry-After', '').strip() if e.headers else ''
            delay = 900
            if value.isdigit():
                delay = int(value)
            elif value:
                try:
                    delay = max(1, int(email.utils.parsedate_to_datetime(value).timestamp() - time.time()) + 1)
                except (TypeError, ValueError, OverflowError):
                    pass
            raise RateLimitError(delay) from None
        raw = e.read().decode("utf-8", "replace")
        status = e.code
    except ssl.SSLError:
        raise
    except Exception as e:
        raise RuntimeError("مشكلة شبكة: %s\nتأكد إن النت شغال." % e

        )

    try:
        return status, (json.loads(raw) if raw else {})
    except json.JSONDecodeError:
        return status, raw


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def kratos_error_text(resp):
    if not isinstance(resp, dict):
        return str(resp)[:300]
    ui = resp.get("ui", {}) or {}
    for m in (ui.get("messages") or []):
        if m.get("type") == "error":
            return m.get("text", "")
    for n in (ui.get("nodes") or []):
        for m in (n.get("messages") or []):
            if m.get("type") == "error":
                return m.get("text", "")
    for m in (ui.get("messages") or []):
        if m.get("type") == "info":
            return m.get("text", "")
    return json.dumps(resp, ensure_ascii=False)[:300]


# ----------------------------- إيميل مؤقت (mail.tm) -----------------------------
class TempMail:
    """صندوق بريد مؤقت من mail.tm — إنشاء، استلام، قراءة."""

    def __init__(self, base=MAILTM_BASE):
        if base not in (MAILTM_BASE, "https://api.duckmail.sbs", "https://api.mail.gw"):
            raise ValueError("Unsupported mail provider")
        self.base = base
        self.address = None
        self.password = None
        self.token = None

    def _list_of(self, data):
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return data.get("hydra:member") or data.get("member") or []
        return []

    def create(self):
        st, doms = http_json("GET", self.base + "/domains",
                             headers={"Content-Type": "application/json"})
        doms = self._list_of(doms)
        if st != 200 or not doms:
            raise RuntimeError("فشل جلب دومينات mail.tm (status=%s)" % st)

        # نجرّب دومينات لحد ما واحد ينجح
        random.shuffle(doms)
        last_err = None
        for d in doms:
            domain = d.get("domain")
            if not domain:
                continue
            user = "sv" + "".join(random.choices(string.ascii_lowercase + string.digits, k=10))
            address = "%s@%s" % (user, domain)
            password = "Pw" + "".join(random.choices(string.ascii_letters + string.digits, k=10)) + "!9"
            st, res = http_json("POST", self.base + "/accounts",
                                body={"address": address, "password": password})
            if st in (200, 201):
                self.address, self.password = address, password
                st2, tok = http_json("POST", self.base + "/token",
                                     body={"address": address, "password": password})
                if st2 == 200 and isinstance(tok, dict) and tok.get("token"):
                    self.token = tok["token"]
                    return self.address
                last_err = "فشل جلب توكن الصندوق (status=%s)" % st2
            else:
                last_err = "فشل إنشاء الصندوق (status=%s): %s" % (st, str(res)[:150])
        raise RuntimeError("مش قادر أعمل إيميل مؤقت.\n%s" % (last_err or ""))

    def _auth_headers(self):
        return {"Accept": "application/json", "Authorization": "Bearer " + (self.token or "")}

    def list_ids(self):
        st, msgs = http_json("GET", self.base + "/messages", headers=self._auth_headers())
        msgs = self._list_of(msgs)
        return {m.get("id"): m for m in msgs if m.get("id")}

    def get_message(self, msg_id):
        st, m = http_json("GET", self.base + "/messages/" + msg_id,
                          headers=self._auth_headers())
        return m if isinstance(m, dict) else {}

    def wait_for_code(self, existing_ids, subject_hint=None, timeout=OTP_TIMEOUT):
        """يستنى رسالة جديدة ويستخرج منها كود 6 أرقام."""
        deadline = time.time() + timeout
        seen = set(existing_ids or [])
        while time.time() < deadline:
            time.sleep(OTP_POLL_INTERVAL)
            try:
                current = self.list_ids()
            except Exception:
                continue
            new_ids = [mid for mid in current if mid not in seen]
            for mid in new_ids:
                meta = current[mid]
                subj = (meta.get("subject") or "")
                if subject_hint and subject_hint.lower() not in subj.lower():
                    continue
                full = self.get_message(mid)
                code = extract_otp(full)
                if code:
                    return code
            for mid in new_ids:
                seen.add(mid)
        raise RuntimeError("الكود موصلش خلال %d ثانية. جرّب تاني." % timeout)


def extract_otp(meta):
    """استخراج كود 6 أرقام من رسالة."""
    text = meta.get("text") or ""
    html = meta.get("html") or ""
    if isinstance(html, list):
        html = " ".join(html)
    for src in (text, html):
        if not src:
            continue
        # نشيل وسوم HTML لو موجودة
        plain = re.sub(r"<[^>]+>", " ", src)
        m = re.search(r"(?<!\d)(\d{6})(?!\d)", plain)
        if m:
            return m.group(1)
    return None


# ----------------------------- Sarvam / Kratos -----------------------------
def start_registration_flow():
    st, j = http_json("GET", KRATOS_BASE + "/identity/self-service/registration/api")
    if st != 200 or not isinstance(j, dict) or "id" not in j:
        raise RuntimeError("فشل بدء فلو التسجيل (status=%s): %s" % (st, str(j)[:300]))
    return j["id"]


def registration_submit(flow_id, payload):
    url = "%s/identity/self-service/registration?flow=%s" % (KRATOS_BASE, flow_id)
    return http_json("POST", url, body=payload)


def _sent_ok(resp):
    """نجاح إرسال الكود = 200 أو state sent_email (سارفام بترجع 400 معاها)."""
    return isinstance(resp, dict) and (
        resp.get("state") == "sent_email" or resp.get("active") == "code")


def register_send_code(email, name):
    flow_id = start_registration_flow()
    st, j = registration_submit(flow_id, {
        "method": "code",
        "traits": {"email": email, "name": name},
    })
    if st == 200 or _sent_ok(j):
        return flow_id
    if st == 422:
        raise RuntimeError("الإيميل مرفوض من سارفام:\n%s" % kratos_error_text(j))
    raise RuntimeError("فشل إرسال كود التسجيل (status=%s): %s" % (st, kratos_error_text(j)))


def register_verify(flow_id, email, name, code):
    st, j = registration_submit(flow_id, {
        "method": "code",
        "traits": {"email": email, "name": name},
        "code": code,
    })
    if st != 200:
        raise RuntimeError("التأكيد فشل (status=%s): %s" % (st, kratos_error_text(j)))
    tok = j.get("session_token") if isinstance(j, dict) else None
    if not tok:
        raise RuntimeError("التسجيل رجع من غير session_token: %s" % str(j)[:300])
    return tok


def start_login_flow():
    st, j = http_json("GET", KRATOS_BASE + "/identity/self-service/login/api")
    if st != 200 or not isinstance(j, dict) or "id" not in j:
        raise RuntimeError("فشل بدء فلو الدخول (status=%s): %s" % (st, str(j)[:300]))
    return j["id"]


def login_send_code(identifier):
    flow_id = start_login_flow()
    url = "%s/identity/self-service/login?flow=%s" % (KRATOS_BASE, flow_id)
    st, j = http_json("POST", url, body={"method": "code", "identifier": identifier})
    if st == 200 or _sent_ok(j):
        return flow_id
    if st == 422:
        raise RuntimeError("الحساب مش موجود أو الإيميل غير صالح:\n%s" % kratos_error_text(j))
    raise RuntimeError("فشل إرسال كود الدخول (status=%s): %s" % (st, kratos_error_text(j)))


def login_verify(flow_id, identifier, code):
    url = "%s/identity/self-service/login?flow=%s" % (KRATOS_BASE, flow_id)
    st, j = http_json("POST", url, body={
        "method": "code", "identifier": identifier, "code": code})
    if st != 200:
        raise RuntimeError("كود الدخول غلط/منتهي (status=%s): %s" % (st, kratos_error_text(j)))
    tok = j.get("session_token") if isinstance(j, dict) else None
    if not tok:
        raise RuntimeError("الدخول رجع من غير session_token: %s" % str(j)[:300])
    return tok


def session_to_jwt(session_token):
    st, j = http_json("POST", AUTH_BASE + "/api/v2/auth/jwt", body={},
                      headers={"X-Session-Token": session_token})
    if st != 200 or not isinstance(j, dict) or not j.get("token"):
        raise RuntimeError("فشل توليد JWT (status=%s): %s" % (st, str(j)[:300]))
    return j


# ----------------------------- حفظ وطباعة -----------------------------
def save_result(record):
    try:
        with open(TOKEN_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data, list):
                data = [data]
    except Exception:
        data = []
    data.append(record)
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def print_result(email, mail_password, jwt_info, session_token):
    print()
    print("+" + "-" * 60 + "+")
    print("|            تم بنجاح — Account + Token Ready             |")
    print("+" + "-" * 60 + "+")
    print("Email        : %s" % email)
    if mail_password:
        print("Mail pass    : %s   (للرجوع للصندوق)" % mail_password)
    print("Session      : %s" % session_token)
    print()
    print("JWT TOKEN    :")
    print(jwt_info.get("token"))
    print()
    print("JWT expires  : %s" % jwt_info.get("expires_at"))
    print("sub_id       : %s" % jwt_info.get("sub_id"))
    print("org_id       : %s" % jwt_info.get("org_id"))
    print("workspace_id : %s" % jwt_info.get("workspace_id"))
    print("+" + "-" * 60 + "+")
    print("اتحفظ في: %s" % TOKEN_FILE)


# ----------------------------- السيناريوهات -----------------------------
def ask(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def do_auto_signup():
    """السيناريو المطلوب: إيميل مؤقت تلقائي -> حساب واحد -> طباعة التوكن."""
    print("[1/4] بنعمل إيميل مؤقت...")
    tm = TempMail()
    email = tm.create()
    print("[i] الإيميل المؤقت: %s" % email)

    print("[2/4] بنسجّل الحساب على Sarvam...")
    existing = tm.list_ids()
    name = "sv" + "".join(random.choices(string.ascii_lowercase, k=5))
    flow_id = register_send_code(email, name)

    print("[3/4] بنستنى الكود ونأكّده...")
    code = tm.wait_for_code(existing, subject_hint="registration")
    # لو الكود قديم/مخرفش، رسالة الخطأ هتقول — ملف في verify
    for attempt in range(3):
        try:
            session_token = register_verify(flow_id, email, name, code)
            break
        except RuntimeError as e:
            if attempt == 2:
                raise
            print("[x] %s — بنحاول نجيب كود أحدث..." % e)
            existing = tm.list_ids()
            flow_id = register_send_code(email, name)
            code = tm.wait_for_code(existing)

    print("[4/4] بنولّد الـ JWT...")
    jwt_info = session_to_jwt(session_token)

    record = {
        "email": email,
        "mail_password": tm.password if tm.password else None,
        "name": name,
        "created_at": now_str(),
        "session_token": session_token,
        "jwt": jwt_info.get("token"),
        "jwt_expires_at": jwt_info.get("expires_at"),
        "sub_id": jwt_info.get("sub_id"),
        "org_id": jwt_info.get("org_id"),
        "workspace_id": jwt_info.get("workspace_id"),
    }
    save_result(record)
    print_result(email, tm.password, jwt_info, session_token)
    return record


def do_manual_signup(email=None, name=None):
    email = email or ask("اكتب الإيميل: ")
    name = name or ask("اكتب الاسم: ") or "user"
    if not email:
        print("[!] لازم إيميل.")
        return
    flow_id = register_send_code(email, name)
    while True:
        code = ask("اكتب الكود اللي وصلك (Enter للخروج): ")
        if not code:
            return
        try:
            session_token = register_verify(flow_id, email, name, code)
            break
        except RuntimeError as e:
            print("[x] %s" % e)
    jwt_info = session_to_jwt(session_token)
    rec = {"email": email, "name": name, "created_at": now_str(),
           "session_token": session_token, "jwt": jwt_info.get("token"),
           "jwt_expires_at": jwt_info.get("expires_at"),
           "sub_id": jwt_info.get("sub_id"), "org_id": jwt_info.get("org_id"),
           "workspace_id": jwt_info.get("workspace_id")}
    save_result(rec)
    print_result(email, None, jwt_info, session_token)


def do_login(email=None):
    email = email or ask("اكتب إيميل الحساب: ")
    if not email:
        print("[!] لازم إيميل.")
        return
    flow_id = login_send_code(email)
    while True:
        code = ask("اكتب كود الدخول (Enter للخروج): ")
        if not code:
            return
        try:
            session_token = login_verify(flow_id, email, code)
            break
        except RuntimeError as e:
            print("[x] %s" % e)
    jwt_info = session_to_jwt(session_token)
    rec = {"email": email, "created_at": now_str(), "session_token": session_token,
           "jwt": jwt_info.get("token"), "jwt_expires_at": jwt_info.get("expires_at"),
           "sub_id": jwt_info.get("sub_id"), "org_id": jwt_info.get("org_id"),
           "workspace_id": jwt_info.get("workspace_id")}
    save_result(rec)
    print_result(email, None, jwt_info, session_token)


def main():
    print("=" * 62)
    print("  Sarvam AI — Auto Signup (Temp Mail) + JWT  | Pydroid 3")
    print("=" * 62)

    args = sys.argv[1:]
    if args and args[0] in ("-auto", "--auto"):
        do_auto_signup()
        return
    if args and args[0] in ("-n", "--new"):
        do_manual_signup(args[1] if len(args) > 1 else None)
        return
    if args and args[0] in ("-l", "--login"):
        do_login(args[1] if len(args) > 1 else None)
        return
    if args and args[0] in ("-j", "--jwt") and len(args) > 1:
        info = session_to_jwt(args[1])
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return

    print("1) حساب جديد بإيميل مؤقت تلقائي  (الأسهل — حساب واحد)")
    print("2) تسجيل بإيميلك الشخصي (OTP على إيميلك)")
    print("3) دخول لحساب موجود")
    print("4) تحويل session token لـ JWT")
    print("5) خروج")
    choice = ask("اختر [1-5]: ")

    if choice == "1":
        do_auto_signup()
    elif choice == "2":
        do_manual_signup()
    elif choice == "3":
        do_login()
    elif choice == "4":
        st = ask("الصق الـ session token (ory_st_...): ")
        if st:
            print(json.dumps(session_to_jwt(st), ensure_ascii=False, indent=2))
    else:
        print("سلام")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as e:
        print("\n[!] حصل خطأ: %s" % e)
    except KeyboardInterrupt:
        print("\n[!] اتلغى.")
