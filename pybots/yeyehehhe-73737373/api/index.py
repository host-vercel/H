"""Auto-generated SOL Python Hosting runtime bridge."""
import asyncio
import contextlib
import hmac
import importlib.util
import importlib.metadata as importlib_metadata
import io
import json
import os
import sys
import threading
import time
import traceback
from collections import deque
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse

APP_NAME = "yeyehehhe-73737373"
ENTRY_FILE = "ai.py"
FRAMEWORK = "telebot"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(BASE_DIR, "app_src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

_LOCK = threading.Lock()
_LOADED = False
_LOAD_ERROR = ""
_RUNTIME = {
    "module": None,
    "kind": FRAMEWORK,
    "telebot": None,
    "aiogram_dp": None,
    "aiogram_bot": None,
    "ptb_app": None,
    "wsgi_app": None,
    "asgi_app": None,
    "fn": None,
}
_LOGS = deque(maxlen=80)


def _log(level, message):
    ts = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
    _LOGS.append(f"[{ts}] [{level}] {str(message)[:1000]}")


def _neutralize_and_load():
    global _LOADED, _LOAD_ERROR
    with _LOCK:
        if _LOADED:
            return
        _LOADED = True
        captured = {"telebot": None, "aiogram_dp": None, "aiogram_bot": None, "ptb_app": None}
        try:
            import telebot  # type: ignore
            if hasattr(telebot, "TeleBot"):
                orig_tb_init = telebot.TeleBot.__init__
                def _wrap_tb_init(self, *a, **kw):
                    orig_tb_init(self, *a, **kw)
                    captured["telebot"] = self
                telebot.TeleBot.__init__ = _wrap_tb_init
                for mname in ("polling", "infinity_polling", "polling_none_stop"):
                    if hasattr(telebot.TeleBot, mname):
                        setattr(telebot.TeleBot, mname, lambda self, *a, **kw: None)
        except Exception:
            pass

        try:
            import aiogram  # type: ignore
            if hasattr(aiogram, "Bot"):
                orig_ab_init = aiogram.Bot.__init__
                def _wrap_ab_init(self, *a, **kw):
                    orig_ab_init(self, *a, **kw)
                    captured["aiogram_bot"] = self
                aiogram.Bot.__init__ = _wrap_ab_init
            if hasattr(aiogram, "Dispatcher"):
                orig_dp_init = aiogram.Dispatcher.__init__
                def _wrap_dp_init(self, *a, **kw):
                    orig_dp_init(self, *a, **kw)
                    captured["aiogram_dp"] = self
                aiogram.Dispatcher.__init__ = _wrap_dp_init
                for mname in ("start_polling", "run_polling"):
                    if hasattr(aiogram.Dispatcher, mname):
                        async def _noop_async(self, *a, **kw):
                            return None
                        setattr(aiogram.Dispatcher, mname, _noop_async)
        except Exception:
            pass

        try:
            from telegram.ext import Application, Updater  # type: ignore
            if hasattr(Application, "run_polling"):
                def _wrap_ptb_poll(self, *a, **kw):
                    captured["ptb_app"] = self
                    return None
                Application.run_polling = _wrap_ptb_poll
            if hasattr(Updater, "start_polling"):
                async def _noop_updater(self, *a, **kw):
                    return None
                Updater.start_polling = _noop_updater
        except Exception:
            pass

        entry_path = os.path.join(SRC_DIR, ENTRY_FILE)
        if not os.path.exists(entry_path):
            _LOAD_ERROR = f"Entry file not found: {ENTRY_FILE}"
            _log("ERROR", _LOAD_ERROR)
            return

        spec = importlib.util.spec_from_file_location("sol_user_app", entry_path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["sol_user_app"] = mod
        spec.loader.exec_module(mod)
        _RUNTIME["module"] = mod
        _RUNTIME["telebot"] = captured["telebot"]
        _RUNTIME["aiogram_dp"] = captured["aiogram_dp"]
        _RUNTIME["aiogram_bot"] = captured["aiogram_bot"]
        _RUNTIME["ptb_app"] = captured["ptb_app"]

        import inspect as _inspect
        def _scan_module(m):
            for val in list(vars(m).values()):
                cls_mod = type(val).__module__ or ""
                cls_name = type(val).__name__ or ""
                if _RUNTIME["telebot"] is None and cls_mod.startswith("telebot") and cls_name == "TeleBot":
                    _RUNTIME["telebot"] = val
                elif _RUNTIME["aiogram_dp"] is None and cls_mod.startswith("aiogram") and cls_name == "Dispatcher":
                    _RUNTIME["aiogram_dp"] = val
                elif _RUNTIME["aiogram_bot"] is None and cls_mod.startswith("aiogram") and cls_name == "Bot":
                    _RUNTIME["aiogram_bot"] = val
                elif _RUNTIME["ptb_app"] is None and cls_mod.startswith("telegram.ext") and cls_name == "Application":
                    _RUNTIME["ptb_app"] = val
                elif _RUNTIME["wsgi_app"] is None and hasattr(val, "wsgi_app") and callable(val):
                    _RUNTIME["wsgi_app"] = val
                elif _RUNTIME["asgi_app"] is None and cls_mod.startswith("fastapi") and cls_name == "FastAPI":
                    _RUNTIME["asgi_app"] = val

        # Fallback scan of module globals for app instances.
        _scan_module(mod)

        for fn_name in ("handle_update", "process_update"):
            cand = getattr(mod, fn_name, None)
            if callable(cand):
                _RUNTIME["fn"] = cand
                break

        has_any = any(_RUNTIME[k] is not None for k in ("telebot", "aiogram_dp", "ptb_app", "wsgi_app", "asgi_app", "fn"))
        if not has_any and callable(getattr(mod, "main", None)):
            try:
                _main_fn = getattr(mod, "main")
                if _inspect.iscoroutinefunction(_main_fn):
                    asyncio.run(_main_fn())
                else:
                    _main_fn()
            except SystemExit:
                pass
            if _RUNTIME["telebot"] is None:
                _RUNTIME["telebot"] = captured["telebot"]
            if _RUNTIME["aiogram_dp"] is None:
                _RUNTIME["aiogram_dp"] = captured["aiogram_dp"]
            if _RUNTIME["aiogram_bot"] is None:
                _RUNTIME["aiogram_bot"] = captured["aiogram_bot"]
            if _RUNTIME["ptb_app"] is None:
                _RUNTIME["ptb_app"] = captured["ptb_app"]
            _scan_module(mod)

        if _RUNTIME["telebot"] is not None:
            _RUNTIME["kind"] = "telebot"
        elif _RUNTIME["aiogram_dp"] is not None:
            _RUNTIME["kind"] = "aiogram"
        elif _RUNTIME["ptb_app"] is not None:
            _RUNTIME["kind"] = "ptb"
        elif _RUNTIME["wsgi_app"] is not None:
            _RUNTIME["kind"] = "flask"
        elif _RUNTIME["asgi_app"] is not None:
            _RUNTIME["kind"] = "fastapi"
        _log("INFO", f"Loaded {ENTRY_FILE} as {_RUNTIME['kind']}")


def _ensure_loaded():
    if not _LOADED:
        try:
            _neutralize_and_load()
        except Exception as exc:
            global _LOAD_ERROR
            _LOAD_ERROR = traceback.format_exc()[-2000:]
            _log("ERROR", f"Startup error: {exc}")


def _dispatch_update(update_obj):
    _ensure_loaded()
    if _LOAD_ERROR:
        raise RuntimeError(_LOAD_ERROR)
    if _RUNTIME["telebot"] is not None:
        from telebot import types as tb_types  # type: ignore
        upd = tb_types.Update.de_json(update_obj)
        _RUNTIME["telebot"].process_new_updates([upd])
        return True
    if _RUNTIME["aiogram_dp"] is not None and _RUNTIME["aiogram_bot"] is not None:
        from aiogram.types import Update as AiogramUpdate  # type: ignore
        upd = AiogramUpdate.model_validate(update_obj)
        asyncio.run(_RUNTIME["aiogram_dp"].feed_update(_RUNTIME["aiogram_bot"], upd))
        return True
    if _RUNTIME["ptb_app"] is not None:
        from telegram import Update as PtbUpdate  # type: ignore
        app = _RUNTIME["ptb_app"]
        async def _run_ptb():
            if not getattr(app, "running", False) and hasattr(app, "initialize"):
                await app.initialize()
            upd = PtbUpdate.de_json(update_obj, app.bot)
            await app.process_update(upd)
        asyncio.run(_run_ptb())
        return True
    if _RUNTIME["fn"] is not None:
        _RUNTIME["fn"](update_obj)
        return True
    raise RuntimeError("No Telegram bot handler detected in entrypoint.")


def _call_wsgi(wsgi_app, method, path, query, body_bytes, headers):
    status_box = {"status": "200 OK", "headers": []}
    environ = {
        "REQUEST_METHOD": method,
        "SCRIPT_NAME": "",
        "PATH_INFO": path or "/",
        "QUERY_STRING": query or "",
        "SERVER_NAME": headers.get("Host", "localhost").split(":")[0],
        "SERVER_PORT": "443",
        "SERVER_PROTOCOL": "HTTP/1.1",
        "wsgi.version": (1, 0),
        "wsgi.url_scheme": "https",
        "wsgi.input": io.BytesIO(body_bytes or b""),
        "wsgi.errors": sys.stderr,
        "wsgi.multithread": True,
        "wsgi.multiprocess": False,
        "wsgi.run_once": False,
        "CONTENT_LENGTH": str(len(body_bytes or b"")),
        "CONTENT_TYPE": headers.get("Content-Type", ""),
    }
    for k, v in headers.items():
        hk = "HTTP_" + k.upper().replace("-", "_")
        if hk not in ("HTTP_CONTENT_LENGTH", "HTTP_CONTENT_TYPE"):
            environ[hk] = v

    def start_response(status, resp_headers, exc_info=None):
        status_box["status"] = status
        status_box["headers"] = resp_headers

    chunks = wsgi_app(environ, start_response)
    try:
        out = b"".join(chunks)
    finally:
        if hasattr(chunks, "close"):
            chunks.close()
    code = int(str(status_box["status"]).split(" ", 1)[0])
    return code, status_box["headers"], out


def _cap(text, limit=12000):
    s = str(text or "")
    return s if len(s) <= limit else s[:limit] + "\n...[truncated]"


class handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def _send_json(self, code, payload):
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_body(self):
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            length = 0
        return self.rfile.read(min(length, 5 * 1024 * 1024)) if length > 0 else b""

    def _handle_run(self, body_bytes):
        expected = os.environ.get("SOL_EXEC_SECRET", "")
        got = self.headers.get("X-Sol-Secret", "")
        if not expected or not hmac.compare_digest(got, expected):
            return self._send_json(403, {"ok": False, "error": "forbidden"})
        try:
            payload = json.loads(body_bytes.decode("utf-8") or "{}")
        except Exception:
            return self._send_json(400, {"ok": False, "error": "invalid json"})
        mode = str(payload.get("mode") or "ping")
        if mode == "ping":
            _ensure_loaded()
            return self._send_json(200, {
                "ok": True,
                "app": APP_NAME,
                "framework": _RUNTIME["kind"],
                "entry_file": ENTRY_FILE,
                "python": sys.version.split()[0],
                "paused": os.environ.get("SOL_PAUSED") == "1",
                "loaded": _LOADED and not _LOAD_ERROR,
                "error": _LOAD_ERROR[:600],
                "logs_count": len(_LOGS),
            })
        if mode == "pip_list":
            pkgs = []
            for dist in importlib_metadata.distributions():
                name = dist.metadata.get("Name") or ""
                if name:
                    pkgs.append({"name": name, "version": dist.version})
            pkgs.sort(key=lambda x: x["name"].lower())
            return self._send_json(200, {
                "ok": True,
                "python": sys.version.split()[0],
                "packages": pkgs,
            })
        if mode == "logs":
            return self._send_json(200, {"ok": True, "logs": list(_LOGS)[-50:]})
        if mode == "exec":
            code = payload.get("code")
            rel_file = str(payload.get("file") or "").strip()
            t0 = time.time()
            out_buf = io.StringIO()
            err_buf = io.StringIO()
            exit_code = 0
            try:
                ns = {"__name__": "__main__"}
                if rel_file:
                    src_root = os.path.normpath(SRC_DIR)
                    target = os.path.normpath(os.path.join(src_root, rel_file))
                    if not target.startswith(src_root + os.sep):
                        return self._send_json(400, {"ok": False, "error": "invalid file path"})
                    if not os.path.exists(target):
                        return self._send_json(404, {"ok": False, "error": f"file not found: {rel_file}"})
                    ns["__file__"] = target
                    with open(target, "r", encoding="utf-8-sig") as fh:
                        src = fh.read()
                else:
                    ns["__file__"] = "<terminal>"
                    src = str(code or "")
                with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                    exec(compile(src, ns["__file__"], "exec"), ns)
            except SystemExit as se:
                exit_code = int(se.code) if isinstance(se.code, int) else 0
            except Exception:
                exit_code = 1
                err_buf.write(traceback.format_exc())
            dt = int((time.time() - t0) * 1000)
            return self._send_json(200, {
                "ok": exit_code == 0,
                "stdout": _cap(out_buf.getvalue()),
                "stderr": _cap(err_buf.getvalue()),
                "exit_code": exit_code,
                "duration_ms": dt,
            })
        return self._send_json(400, {"ok": False, "error": f"unknown mode: {mode}"})

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path or "/"
        if path in ("/", "/health", "/api/health"):
            _ensure_loaded()
            return self._send_json(200, {
                "ok": True,
                "app": APP_NAME,
                "framework": _RUNTIME["kind"],
                "entry_file": ENTRY_FILE,
                "python": sys.version.split()[0],
                "webhook_path": "/api/webhook",
                "paused": os.environ.get("SOL_PAUSED") == "1",
                "loaded": _LOADED and not _LOAD_ERROR,
                "error": _LOAD_ERROR[:600],
            })
        _ensure_loaded()
        if _RUNTIME["wsgi_app"] is not None:
            code, hdrs, out = _call_wsgi(_RUNTIME["wsgi_app"], "GET", path, parsed.query, b"", dict(self.headers))
            self.send_response(code)
            for k, v in hdrs:
                if k.lower() != "content-length":
                    self.send_header(k, v)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)
            return
        return self._send_json(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path or "/"
        body_bytes = self._read_body()
        if path == "/api/run":
            return self._handle_run(body_bytes)
        if path in ("/api/webhook", "/webhook"):
            wh_secret = os.environ.get("SOL_WEBHOOK_SECRET", "")
            if wh_secret:
                got = self.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
                if not hmac.compare_digest(got, wh_secret):
                    return self._send_json(403, {"ok": False, "error": "bad webhook secret"})
            if os.environ.get("SOL_PAUSED") == "1":
                return self._send_json(200, {"ok": True, "paused": True})
            try:
                upd = json.loads(body_bytes.decode("utf-8") or "{}")
            except Exception as exc:
                _log("ERROR", f"Bad webhook JSON: {exc}")
                return self._send_json(200, {"ok": False, "error": "bad json"})
            try:
                _dispatch_update(upd)
                _log("INFO", f"Handled update {upd.get('update_id', '-')}")
                return self._send_json(200, {"ok": True})
            except Exception as exc:
                tb = traceback.format_exc()[-1500:]
                _log("ERROR", tb)
                return self._send_json(200, {"ok": False, "error": str(exc)[:300]})
        _ensure_loaded()
        if _RUNTIME["wsgi_app"] is not None:
            code, hdrs, out = _call_wsgi(_RUNTIME["wsgi_app"], "POST", path, parsed.query, body_bytes, dict(self.headers))
            self.send_response(code)
            for k, v in hdrs:
                if k.lower() != "content-length":
                    self.send_header(k, v)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)
            return
        return self._send_json(404, {"ok": False, "error": "not found"})
