"""
PLAY THE GAME — سرور (فقط پایتون استاندارد)

مسیرها:
  GET  /                      بازی
  GET  /healthz               سلامت
  POST /api/register          {first_name, last_name, username, student_id, major, phone, password}
  POST /api/login             {username, password} → {player_token, ...}
  POST /api/begin-round       {player_token, mode,lang,level,time,shields,bonus}
                                  → {round_token, round_id, shuffled_lines, output, seconds, ...}
  POST /api/finish-round      {round_token, seq, shields_used, seconds_left}
                                  → {ok, win, score, correct_lines, ...}   ← امتیاز سمت سرور
  GET  /api/scores            جدول
  POST /api/scores/reset      پاک‌سازی (X-Admin-Token)
  GET  /api/me (Bearer)  اطلاعات شرکت‌کننده

⛔ هیچ‌جای این فایل، خط‌های «درستِ» پازل قبل از پایان دور به کلاینت نمی‌رود.
"""
from __future__ import annotations

import json
import os
import re
import random
import sqlite3
import secrets
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import auth, state, antifraud, passwords, admin_api, quiz_games, network  # noqa: E402
from src.puzzles import MODE_NAMES  # noqa: E402
from src.admin_password import bootstrap_admin_password, verify_admin_password  # noqa: E402

def _listen_port() -> int:
    """پورت شنود — سازگار با میزبان‌های ابری (Altare / Railway / Render ...).

    ترتیب: PORT → SERVER_PORT → 8000. اگر مقدار «$PORT» یا خالی بود، پیش‌فرض.
    """
    for key in ("PORT", "SERVER_PORT"):
        raw = (os.environ.get(key) or "").strip()
        if raw.isdigit():
            return int(raw)
    return 8000


PORT = _listen_port()
ADMIN_TOKEN = ""  # منسوخ — رمز ادمین در دیتابیس است
ADMIN_CSS = (ROOT / "src" / "admin.css").read_text(encoding="utf-8")
ADMIN_JS = (ROOT / "src" / "admin.js").read_text(encoding="utf-8")


def _asset(name: str, default: str) -> bytes:
    """فایل استاتیک را تازه بخوان (تغییر بدون ری‌استارت دیده شود)."""
    try:
        return (ROOT / "src" / name).read_bytes()
    except Exception:
        return default.encode("utf-8")

GAME_FILE = ROOT / "public" / "play-the-game.html"
if not GAME_FILE.exists():
    GAME_FILE = ROOT / "public" / "index.html"

PLAYER_TOKEN_TTL = 12 * 3600      # اعتبار توکن شرکت‌کننده
ROUND_TOKEN_TTL = 15 * 60         # اعتبار توکن دور
RATE = {"per_min": 600, "per_player_min": 240}  # چندین بازیکن می‌توانند هم‌زمان پشت یک IP باشند
PROFILE_THEMES = frozenset({"brand", "violet", "ocean", "mint", "sunset"})

_lock = threading.Lock()
_rate: dict[str, list[float]] = {}


def rate_ok(ip: str, actor: str = "") -> bool:
    """محافظت عمومی IP با سهمیهٔ مستقل و بزرگ‌تر برای هر حساب."""
    now = time.time()
    with _lock:
        keys = [("ip:" + (ip or "?"), RATE["per_min"])]
        if actor:
            keys.append(("actor:" + actor, RATE["per_player_min"]))
        allowed = True
        for key, cap in keys:
            arr = [t for t in _rate.get(key, []) if now - t < 60]
            _rate[key] = arr
            if len(arr) >= cap:
                allowed = False
        if allowed:
            for key, _ in keys:
                _rate[key].append(now)
        return allowed


_feedback_rate: dict[str, list[float]] = {}


def feedback_rate_ok(ip: str, actor: str = "") -> bool:
    """A secondary quota protects the signed-in feedback route without punishing shared-IP testers."""
    now = time.time()
    window = 600
    keys = [("feedback-ip:" + (ip or "?"), 20 if actor else 8)]
    if actor:
        keys.append(("feedback-actor:" + actor, 4))
    with _lock:
        allowed = True
        for key, cap in keys:
            times = [stamp for stamp in _feedback_rate.get(key, []) if now - stamp < window]
            _feedback_rate[key] = times
            if len(times) >= cap:
                allowed = False
        if allowed:
            for key, _ in keys:
                _feedback_rate[key].append(now)
        return allowed


def _safe_print(*parts, **kw):
    """چاپ مقاوم — کنسول ویندوز با کدپیج قدیمی خطا می‌دهد ولی سرور نباید بمیرد."""
    text = " ".join(str(p) for p in parts)
    try:
        print(text, **kw)
    except Exception:
        try:
            sys.stdout.write(text.encode("ascii", "replace").decode("ascii") + "\n")
            sys.stdout.flush()
        except Exception:
            pass



def clean_digits(raw, max_len=12) -> str:
    """فقط رقم — شماره دانشجویی/تلفن. ارقام فارسی هم پذیرفته می‌شود."""
    s = str(raw or "")
    tr = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
    s = s.translate(tr)
    s = "".join(ch for ch in s if ch.isdigit())
    return s[:max_len]


USERNAME_RE = re.compile(r"^[A-Za-z0-9._]{3,20}$")


def valid_student_id(sid: str) -> bool:
    return sid.isdigit() and 6 <= len(sid) <= 12


def valid_phone(ph: str) -> bool:
    # 09xxxxxxxxx یا +989...  — بعد از نرمال‌سازی
    return ph.isdigit() and (len(ph) == 11 and ph.startswith("09")) or (len(ph) == 12 and ph.startswith("989"))


def clean_name(raw, max_len=24) -> str:
    s = (raw or "بی‌نام")
    s = str(s).replace("<", "").replace(">", "").strip()
    return (s or "بی‌نام")[:max_len]


def configured_majors() -> list[str]:
    try:
        raw = json.loads(state.get_setting("majors") or "[]")
        if isinstance(raw, list):
            values = [str(value).strip()[:40] for value in raw if str(value).strip()][:20]
            if values:
                return values
    except (TypeError, ValueError):
        pass
    return list(state.MAJORS_DEFAULT)


def admin_ok(headers) -> bool:
    """Accept only a signed admin session issued for the current password hash."""
    a = headers.get("Authorization", "")
    tok = a[7:].strip() if a.startswith("Bearer ") else headers.get("X-Admin-Token", "")
    p = auth.verify(tok) if tok else None
    return bool(
        p and p.get("kind") == "admin"
        and p.get("pv") == admin_api.admin_auth_version()
    )


class H(BaseHTTPRequestHandler):
    server_version = "PTG/2.0"
    protocol_version = "HTTP/1.1"

    # ---------- plumbing ----------
    def _send(self, code, body: bytes, ctype="application/json; charset=utf-8", cacheable=False):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "public, max-age=120" if cacheable else "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode())

    def _fail(self, msg, code=400):
        self._json({"ok": False, "error": msg}, code)

    def _ip(self):
        trusted = (os.environ.get("TRUSTED_PROXY_CIDRS") or "").split(",")
        return network.client_ip(
            self.client_address[0] if self.client_address else "",
            self.headers.get("X-Forwarded-For", ""),
            (cidr.strip() for cidr in trusted if cidr.strip()),
        )

    def log_message(self, fmt, *args):
        try:
            _safe_print("[ptg]", self._ip(), fmt % args, flush=True)
        except Exception:
            pass

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        # Profile pictures are resized in the browser before base64 encoding.
        if n <= 0 or n > 256_000:
            return {}
        try:
            v = json.loads(self.rfile.read(n).decode("utf-8"))
            return v if isinstance(v, dict) else {}
        except Exception:
            return {}

    # ---------- routes ----------
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        try:
            state.ensure_ready()
            u = urlparse(self.path)
            p, q = u.path, parse_qs(u.query)
            if p == "/healthz":
                return self._json({"ok": True, "time": int(time.time()), "flags": state.flag_count(),
                                   "version": os.getenv("PTG_REVISION", "local")})
            if p in {"/api/scores", "/api/active", "/api/me", "/api/profile", "/api/my-stage",
                     "/api/topics", "/api/majors"}:
                row = self._player()
                if not row:
                    return self._fail("اول وارد حساب کاربری شو", 401)
            if p == "/api/scores":
                return self._json(state.stage_scores())
            if p == "/api/me":
                return self._json({"ok": bool(row),
                                   "name": row["name"] if row else None,
                                   "username": row["username"] if row else None,
                                   "student_id": row["student_id"] if row else None,
                                   "major": row["major"] if row else None})
            if p == "/api/profile":
                prof = state.player_profile(row["id"])
                if not prof:
                    return self._json({"ok": False, "error": "حساب پیدا نشد"}, 404)
                from src.puzzles import MODE_NAMES as _mode_names
                prof["badge_names"] = {mode: _mode_names[mode] for mode in prof["badges"] if mode in _mode_names}
                return self._json({"ok": True, **prof})
            if p == "/api/active":
                return self._json({"ok": True, **admin_api.stage_public()})
            if p == "/api/my-stage":
                cfg = state.get_active()
                key = f"{int(cfg.get('stage') or 0)}:{int(cfg.get('start_at') or 0)}"
                games = admin_api.configured_games(cfg)
                progress = state.stage_progress(row["id"], key, games)
                done = [item for item in progress if item["played"]]
                next_index = next((i for i, item in enumerate(progress) if not item["played"]), None)
                complete = next_index is None
                return self._json({
                    "ok": True, "played": complete, "partial": bool(done) and not complete,
                    "score": sum(item["score"] for item in done),
                    "win": complete and all(item["win"] for item in progress),
                    "games_total": len(progress), "games_played": len(done),
                    "next_mode": games[next_index] if next_index is not None else None,
                    "next_index": next_index + 1 if next_index is not None else None,
                    "progress": progress,
                })
            if p == "/api/topics":
                # Never disclose the full catalogue of locked/future games to players.
                prof = state.player_profile(row["id"])
                from src.puzzles import MODE_NAMES as _mode_names
                earned = prof["badges"] if prof else {}
                topics = {mode: _mode_names[mode] for mode in earned if mode in _mode_names}
                return self._json({"ok": True, "topics": topics})
            if p == "/api/site":
                settings = state.get_settings()
                try:
                    majors = json.loads(settings.get("majors", "[]"))
                    if not isinstance(majors, list):
                        majors = []
                except (TypeError, ValueError):
                    majors = []
                return self._json({
                    "ok": True,
                    "site_title": settings.get("site_title", "PLAY THE GAME"),
                    "site_subtitle": settings.get("site_subtitle", ""),
                    "registration_open": settings.get("registration_open", "1") != "0",
                    "majors": majors,
                    "now": int(time.time()),
                })
            if p == "/api/majors":
                return self._json(state.major_stats())
            if p == "/api/admin/panel":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.panel(self)
            if p == "/api/admin/overview":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.overview(self)
            if p == "/api/admin/active":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return self._json({"ok": True, "stage": admin_api.stage_effective()})
            if p == "/api/admin/players":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.players_list(self, q)
            if p == "/api/admin/player-rewards":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.player_rewards(self, q)
            if p == "/api/admin/feedback":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.feedback_list(self, q)
            if p == "/api/admin/results":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.results(self, q)
            if p == "/api/admin/settings":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.settings_get(self)
            if p == "/api/admin/export.csv":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.results_csv(self)
            if p == "/api/admin/backup.sqlite3":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                data = state.backup_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "application/x-sqlite3")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Content-Disposition", 'attachment; filename="ptg-backup.sqlite3"')
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(data)
                return
            if p == "/assets/lobby.webp":
                return self._send(200, (ROOT / "assets/lobby.webp").read_bytes(), "image/webp")
            if p.startswith("/fonts/") and p.endswith(".woff2"):
                f = ROOT / "assets" / "fonts" / p.split("/")[-1]
                if not f.exists():
                    return self._fail("font not found", 404)
                return self._send(200, f.read_bytes(), "font/woff2", cacheable=True)
            if p == "/admin.css":
                return self._send(200, _asset("admin.css", ADMIN_CSS), "text/css; charset=utf-8")
            if p == "/admin.js":
                return self._send(200, _asset("admin.js", ADMIN_JS), "application/javascript; charset=utf-8")
            if p in ("/", "/index.html", "/play-the-game.html", "/admin", "/admin/", "/admin.html"):
                try:
                    data = GAME_FILE.read_bytes()
                except FileNotFoundError:
                    return self._fail("public/play-the-game.html ساخته نشده — npm run build", 503)
                return self._send(200, data, "text/html; charset=utf-8")
            return self._fail("not found", 404)
        except Exception as e:
            _safe_print("[ptg] GET error:", e, flush=True)
            return self._fail("internal error", 500)

    def do_POST(self):
        try:
            state.ensure_ready()
            p = urlparse(self.path).path
            auth_header = self.headers.get("Authorization", "")
            bearer = auth_header[7:].strip() if auth_header.startswith("Bearer ") else ""
            identity = auth.verify(bearer) if bearer else None
            actor = f"{identity.get('kind')}:{identity.get('pid', '')}" if identity else ""
            if not rate_ok(self._ip(), actor):
                return self._fail("درخواست زیاد است؛ کمی صبر کن", 429)
            if p == "/api/feedback":
                if not feedback_rate_ok(self._ip(), actor):
                    return self._fail("برای جلوگیری از پیام‌های تکراری کمی بعد دوباره تلاش کن", 429)
                return self.submit_feedback()
            if p == "/api/register":
                return self.register()
            if p == "/api/login":
                return self.login()
            if p == "/api/profile":
                return self.save_profile()
            if p == "/api/password":
                return self.change_my_password()
            if p == "/api/begin-round":
                return self.begin_round()
            if p == "/api/round-start":
                return self.start_round()
            if p == "/api/round-progress":
                return self.round_progress()
            if p == "/api/click":
                return self.click()
            if p == "/api/finish-round":
                return self.finish_round()
            if p == "/api/admin/login":
                return admin_api.admin_login(self, verify_admin_password)
            if p == "/api/admin/active":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.stage_save(self)
            if p == "/api/admin/stage":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.stage_save(self)
            if p == "/api/admin/open":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.stage_action(self, "open")
            if p == "/api/admin/close":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.stage_action(self, "close")
            if p == "/api/admin/player":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.player_action(self)
            if p == "/api/admin/player-reward":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.player_reward_action(self)
            if p == "/api/admin/feedback":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.feedback_action(self)
            if p == "/api/admin/result":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.result_action(self)
            if p == "/api/admin/results/reset":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.results_reset(self)
            if p == "/api/admin/participants/reset":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.participants_reset(self)
            if p == "/api/admin/settings":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.settings_save(self)
            if p == "/api/admin/password":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.password_change(self)
            if p == "/api/scores/reset":
                return self.reset_scores()
            return self._fail("not found", 404)
        except Exception as e:
            _safe_print("[ptg] POST error:", e, flush=True)
            return self._fail("internal error", 500)

    # ---------- handlers ----------
    def submit_feedback(self):
        player = self._player()
        if not player:
            return self._fail("برای ارسال بازخورد ابتدا وارد حساب کاربری شو", 401)
        body = self._body()
        raw_kind = body.get("kind")
        raw_message = body.get("message")
        if not isinstance(raw_kind, str) or not isinstance(raw_message, str):
            return self._fail("نوع یا متن پیام نامعتبر است", 400)
        kind = raw_kind.strip().lower()
        if kind not in ("bug", "idea", "other"):
            return self._fail("نوع پیام را از فهرست انتخاب کن", 400)
        message = raw_message.replace("\r\n", "\n").replace("\r", "\n").strip()
        message = "".join(ch for ch in message if ch in "\n\t" or ord(ch) >= 32)
        if len(message) < 8:
            return self._fail("لطفاً پیام را کمی کامل‌تر بنویس (حداقل ۸ نویسه)", 400)
        if len(message) > 2000:
            return self._fail("متن پیام حداکثر ۲۰۰۰ نویسه باشد", 400)

        sender_name = clean_name(player.get("name"), 48)
        feedback_id = state.add_feedback(
            player_id=int(player["id"]), sender_name=sender_name, kind=kind, message=message,
        )
        state.audit("player", "feedback_submit", f"id={feedback_id}; kind={kind}; pid={player['id']}")
        return self._json({"ok": True, "id": feedback_id, "message": "پیامت به پنل مدیریت فرستاده شد."})

    def register(self):
        """ثبت‌نام: نام، نام خانوادگی، نام کاربری، شماره دانشجویی، رشته، تلفن، رمز عبور."""
        if state.get_setting("registration_open") == "0":
            return self._fail("ثبت‌نام فعلاً بسته است", 403)
        body = self._body()
        first = clean_name(body.get("first_name"), 24)
        last = clean_name(body.get("last_name"), 32)
        username = str(body.get("username") or "").strip()
        sid = clean_digits(body.get("student_id"), 13)
        raw_major = str(body.get("major") or "").strip()
        major = clean_name(raw_major, 40) if raw_major else ""
        phone = clean_digits(body.get("phone"), 12)
        password = str(body.get("password") or "")

        name = f"{first} {last}".strip()

        if len(first) < 2:
            return self._fail("نام را کامل بنویس", 400)
        if len(last) < 2:
            return self._fail("نام خانوادگی را کامل بنویس", 400)
        if username.lower() == "admin":
            return self._fail("این نام کاربری برای مدیریت رزرو شده است", 409)
        if not USERNAME_RE.match(username):
            return self._fail("نام کاربری: ۳ تا ۲۰ کاراکتر، فقط حروف/عدد/نقطه/زیرخط", 400)
        if not valid_student_id(sid):
            return self._fail("شماره دانشجویی باید ۶ تا ۱۲ رقم باشد", 400)
        if not raw_major or raw_major in ("نامشخص",):
            return self._fail("رشتهٔ تحصیلی را انتخاب کن", 400)
        if major not in configured_majors():
            return self._fail("رشتهٔ انتخاب‌شده در فهرست فعلی سایت نیست", 400)
        if not valid_phone(phone):
            return self._fail("شماره تلفن باید با ۰۹ شروع شود (۱۱ رقم)", 400)
        pw_err = passwords.password_problem(password)
        if pw_err:
            return self._fail(pw_err, 400)

        if state.find_player_by_username(username):
            return self._fail("این نام کاربری قبلاً ثبت شده — وارد شو یا نام دیگری بگذار", 409)
        if state.find_player_by_sid(sid):
            return self._fail("این شماره دانشجویی قبلاً ثبت‌نام کرده — از «ورود» استفاده کن", 409)

        pw_hash = passwords.hash_password(password)
        tmp = auth.sign({"kind": "player", "n": name}, ttl_seconds=PLAYER_TOKEN_TTL)
        pid = state.create_player(
            name, tmp, self._ip(),
            student_id=sid, phone=phone, first_name=first, last_name=last,
            username=username, password_hash=pw_hash, major=major,
        )
        final = auth.sign({"kind": "player", "pid": pid, "n": name, "ver": 0}, ttl_seconds=PLAYER_TOKEN_TTL)
        with state.connect() as con:
            con.execute("UPDATE players SET recover_token=? WHERE id=?", (final, pid))
        return self._json({
            "ok": True, "player_token": final, "name": name, "first_name": first,
            "last_name": last, "username": username, "student_id": sid, "major": major,
            "player_id": pid, "returning": False,
        })

    def login(self):
        """ورود با نام کاربری + رمز عبور."""
        body = self._body()
        username = str(body.get("username") or "").strip()
        password = str(body.get("password") or "")
        row = state.find_player_by_username(username) if username else None
        if username.lower() == "admin":
            # Older databases may have a player with this username. Only the
            # administrator password may ever issue an administrator session.
            if not row or not row.get("password_hash") or not passwords.verify_password(password, row["password_hash"]):
                return admin_api.admin_login(self, verify_admin_password, body)
        if not row or not row.get("password_hash"):
            return self._json({"ok": False, "error": "نام کاربری یا رمز عبور اشتباه است"}, 401)
        if int(row.get("blocked") or 0):
            return self._json({"ok": False, "error": "این حساب مسدود شده است — با برگزارکننده تماس بگیر"}, 403)
        if not passwords.verify_password(password, row["password_hash"]):
            # تأخیر کوچک برای کند کردن حدس رمز
            time.sleep(0.35)
            return self._json({"ok": False, "error": "نام کاربری یا رمز عبور اشتباه است"}, 401)

        pid = int(row["id"])
        tok = auth.sign({
            "kind": "player", "pid": pid, "n": row["name"],
            "ver": int(row.get("auth_version") or 0),
        }, ttl_seconds=PLAYER_TOKEN_TTL)
        state.update_player(pid, row["name"], row["phone"], tok)   # توکن بازیابی تازه
        return self._json({
            "ok": True, "player_token": tok, "name": row["name"],
            "first_name": row.get("first_name", ""), "last_name": row.get("last_name", ""),
            "username": row.get("username", ""), "student_id": row.get("student_id", ""),
            "major": row.get("major", ""), "player_id": pid, "returning": True,
        })

    # ---------- پروفایل کاربر ----------
    def _player(self, token=None):
        if not token:
            header = self.headers.get("Authorization", "")
            token = header[7:] if header.startswith("Bearer ") else ""
        payload = auth.verify(token) if token else None
        if not payload or payload.get("kind") != "player" or not payload.get("pid"):
            return None
        row = state.get_player_by_token(token)
        if not row or row["blocked"] or row["id"] != payload["pid"]:
            return None
        try:
            token_version = int(payload.get("ver", 0))
            current_version = int(row.get("auth_version") or 0)
        except (TypeError, ValueError):
            return None
        if token_version != current_version:
            return None
        return row

    def save_profile(self):
        body = self._body()
        row = self._player(body.get("player_token"))
        if not row:
            return self._json({"ok": False, "error": "اول وارد شو"}, 401)
        pid = row["id"]

        first = clean_name(body.get("first_name"), 24) if "first_name" in body else None
        last = clean_name(body.get("last_name"), 32) if "last_name" in body else None
        if first is not None and len(first) < 2:
            return self._fail("نام را کامل بنویس", 400)
        if last is not None and len(last) < 2:
            return self._fail("نام خانوادگی را کامل بنویس", 400)

        phone = None
        if "phone" in body:
            phone = clean_digits(body.get("phone"), 12)
            if not valid_phone(phone):
                return self._fail("شماره تلفن باید با ۰۹ شروع شود (۱۱ رقم)", 400)

        student_id = None
        if "student_id" in body:
            student_id = clean_digits(body.get("student_id"), 13)
            if not valid_student_id(student_id):
                return self._fail("شماره دانشجویی باید ۶ تا ۱۲ رقم باشد", 400)
            duplicate = state.find_player_by_sid(student_id)
            if duplicate and int(duplicate["id"]) != int(pid):
                return self._fail("این شماره دانشجویی قبلاً به حساب دیگری اختصاص داده شده است", 409)

        major = None
        if "major" in body:
            raw_major = str(body.get("major") or "").strip()
            major = clean_name(raw_major, 40) if raw_major else ""
            if not major or major == "نامشخص":
                return self._fail("رشتهٔ تحصیلی را انتخاب کن", 400)
            if major not in configured_majors():
                return self._fail("رشتهٔ انتخاب‌شده در فهرست فعلی سایت نیست", 400)

        avatar = None
        if "avatar" in body:
            avatar = str(body.get("avatar") or "").strip()
            # یا ایموجی/حروف اول (حداکثر ۱۶ نویسه، بدون تگ)، یا تصویر data:image
            if len(avatar) > 200000:
                return self._fail("تصویر پروفایل خیلی بزرگ است", 400)
            if avatar and not avatar.startswith("data:image/"):
                if len(avatar) > 16 or any(c in avatar for c in "<>\n\r\t"):
                    return self._fail("تصویر پروفایل نامعتبر است", 400)

        bio = None
        if "bio" in body:
            bio = " ".join(str(body.get("bio") or "").split())[:160]
            if any(c in bio for c in "<>"):
                return self._fail("متن دربارهٔ من نامعتبر است", 400)

        theme = None
        if "theme" in body:
            theme = str(body.get("theme") or "").strip()
            if theme not in PROFILE_THEMES:
                return self._fail("تم انتخاب‌شده معتبر نیست", 400)

        try:
            state.update_profile(pid, first_name=first, last_name=last,
                                 phone=phone, student_id=student_id, major=major,
                                 avatar=avatar, bio=bio, theme=theme)
        except sqlite3.IntegrityError:
            return self._fail("این شماره دانشجویی قبلاً به حساب دیگری اختصاص داده شده است", 409)
        prof = state.player_profile(pid)
        return self._json({"ok": True, **prof})

    def change_my_password(self):
        body = self._body()
        row = self._player(body.get("player_token"))
        if not row:
            return self._json({"ok": False, "error": "اول وارد شو"}, 401)
        pid = row["id"]
        if not row.get("password_hash"):
            return self._json({"ok": False, "error": "حساب پیدا نشد"}, 404)
        current = str(body.get("current") or "")
        new = str(body.get("new") or "")
        if not passwords.verify_password(current, row["password_hash"]):
            time.sleep(0.3)
            return self._json({"ok": False, "error": "رمز فعلی درست نیست"}, 400)
        pw_err = passwords.password_problem(new)
        if pw_err:
            return self._json({"ok": False, "error": pw_err}, 400)
        if passwords.verify_password(new, row["password_hash"]):
            return self._json({"ok": False, "error": "رمز جدید با رمز فعلی یکی است"}, 400)
        auth_version = state.set_password(pid, passwords.hash_password(new))
        if auth_version is None:
            return self._json({"ok": False, "error": "حساب پیدا نشد"}, 404)
        refreshed = auth.sign({
            "kind": "player", "pid": pid, "n": row["name"], "ver": auth_version,
        }, ttl_seconds=PLAYER_TOKEN_TTL)
        state.update_player(pid, row["name"], row["phone"], refreshed)
        state.audit("player", "password_change", f"pid={pid}")
        return self._json({"ok": True, "player_token": refreshed})

    def begin_round(self):
        body = self._body()
        player = self._player(str(body.get("player_token") or ""))
        if not player:
            return self._json({"ok": False, "error": "شرکت‌کننده نامعتبر"}, 401)
        if not player.get("student_id") or not player.get("phone") or not player.get("password_hash"):
            return self._json({"ok": False, "error": "ثبت‌نام کامل نیست — نام، شماره دانشجویی و تلفن لازم است"}, 403)

        player_id = int(player["id"])
        effective = admin_api.stage_effective()
        if effective["state"] != "open":
            message = "این مرحله هنوز باز نشده — منتظر اعلام برگزارکننده باش" if effective["state"] == "soon" else "این مرحله بسته است"
            return self._json({"ok": False, "error": message}, 403)
        config = state.get_active()
        stage = int(config.get("stage") or 1)
        stage_key = f"{stage}:{int(config.get('start_at') or 0)}"
        games = admin_api.configured_games(config)
        progress = state.stage_progress(player_id, stage_key, games)
        game_index = next((i for i, item in enumerate(progress) if not item["played"]), None)
        if game_index is None:
            return self._json({
                "ok": False, "already_played": True,
                "score": sum(item["score"] for item in progress),
                "games_total": len(games), "games_played": len(progress),
                "progress": progress,
                "error": "همهٔ بازی‌های این مسابقه انجام شده‌اند و نتیجه‌ها ثبت شده‌اند",
            }, 403)

        mode = games[game_index]
        state.release_open_rounds(player_id, stage_key, mode)
        lang = str(config.get("lang") or "js")
        try:
            level = int(config.get("level") or 2)
            seconds = max(10, min(120, int(config.get("time") or 30)))
            shields = max(0, min(3, int(config.get("shields", 1))))
            bonus = max(0, min(6, int(config.get("bonus", 2))))
            public_game, private_answer = quiz_games.build(mode, lang, level)
        except (TypeError, ValueError) as exc:
            return self._fail(str(exc) or "تنظیمات مسابقه نامعتبر است", 400)

        total_units = max(1, int(private_answer.get("units") or 1))
        legacy_order = private_answer.get("order", [])
        if not isinstance(legacy_order, list):
            legacy_order = []
        private_blob = json.dumps({"public": public_game, "private": private_answer}, ensure_ascii=False)
        round_key = secrets.token_hex(24)
        round_id = state.create_round(
            player_id, round_key, str(public_game.get("title") or MODE_NAMES.get(mode, mode)),
            mode, lang, level, total_units, json.dumps(legacy_order),
            seconds, bonus, game_data=private_blob,
        )
        with state.connect() as con:
            con.execute("UPDATE rounds SET stage=?, stage_key=? WHERE id=?", (stage, stage_key, round_id))

        token = auth.sign({
            "kind": "round", "rid": round_id, "pid": player_id,
            "pk": round_key[:16], "mode": mode, "game_index": game_index + 1,
            "games_total": len(games), "lang": lang, "level": level,
        }, ttl_seconds=ROUND_TOKEN_TTL)
        payload = {
            "ok": True, "round_id": round_id, "round_token": token,
            "mode": mode, "mode_name": MODE_NAMES.get(mode, mode),
            "game_index": game_index + 1, "games_total": len(games),
            "lang": lang, "level": level, "seconds": seconds,
            "shields": shields, "bonus": bonus, "line_count": total_units,
            "game": public_game,
        }
        # Backward-compatible display fields; they contain public prompts only.
        data = public_game.get("data", {})
        if isinstance(data, dict) and isinstance(data.get("choices"), list):
            payload["choices"] = [str(choice.get("text", "")) for choice in data["choices"] if isinstance(choice, dict)]
        if isinstance(data, dict) and isinstance(data.get("items"), list):
            payload["lines"] = [str(item.get("text", "")) for item in data["items"] if isinstance(item, dict)]
        return self._json(payload)

    def _round_for_request(self, body):
        token = auth.verify(str(body.get("round_token") or ""))
        if not token or token.get("kind") != "round":
            self._json({"ok": False, "error": "توکن دور نامعتبر/منقضی"}, 401)
            return None, None
        player = self._player()
        if not player or int(player["id"]) != int(token.get("pid") or 0):
            self._fail("ورود مجدد لازم است", 401)
            return None, None
        row = state.get_round(int(token.get("rid") or 0))
        if not row:
            self._json({"ok": False, "error": "دور پیدا نشد"}, 404)
            return None, None
        if int(row["player_id"]) != int(player["id"]):
            self._fail("این دور متعلق به حساب دیگری است", 403)
            return None, None
        return token, row

    @staticmethod
    def _game_payload(round_row):
        try:
            blob = json.loads(round_row.get("game_data") or "{}")
        except (TypeError, ValueError):
            blob = {}
        if isinstance(blob, dict) and isinstance(blob.get("private"), dict):
            return blob.get("public", {}), blob["private"]
        return None, None

    def start_round(self):
        body = self._body()
        token, row = self._round_for_request(body)
        if row is None:
            return
        if row["status"] not in ("issued", "playing"):
            return self._fail("این دور دیگر فعال نیست", 409)
        started = state.start_round(int(row["id"]))
        if not started or started["status"] not in ("playing", "issued") or not started.get("seen_at"):
            return self._fail("شروع دور ممکن نشد", 409)
        now = int(time.time())
        elapsed = max(0, now - int(started["seen_at"]))
        duration = max(0, int(started.get("seconds") or 0)) + max(0, int(started.get("bonus") or 0)) * max(0, int(started.get("bonus_awarded") or 0))
        remaining = max(0, duration - elapsed)
        return self._json({"ok": True, "server_now": now, "started_at": int(started["seen_at"]),
                           "seconds_left": remaining, "bonus_awarded": int(started.get("bonus_awarded") or 0),
                           "expired": elapsed > duration + antifraud.MAX_DURATION_GRACE_S})

    def round_progress(self):
        body = self._body()
        token, row = self._round_for_request(body)
        if row is None:
            return
        if row["status"] not in ("issued", "playing"):
            return self._fail("این دور دیگر فعال نیست", 409)
        public, private = self._game_payload(row)
        if not isinstance(private, dict):
            return self._fail("دادهٔ بازی معتبر نیست", 409)
        if not row.get("seen_at"):
            row = state.start_round(int(row["id"])) or row
        result = quiz_games.grade(row["mode"], private, body.get("response"))
        progress = state.record_round_progress(
            int(row["id"]), int(result["correct_units"]),
            add_mistake=1 if body.get("mistake") else 0,
            grace_seconds=antifraud.MAX_DURATION_GRACE_S,
        )
        if not progress:
            return self._fail("این دور دیگر فعال نیست", 409)
        if progress.get("expired"):
            return self._fail("مهلت این دور تمام شده است", 409)
        return self._json({
            "ok": True, "correct_units": int(progress["fixed"]),
            "response_units": int(result["correct_units"]),
            "total_units": int(result["total_units"]), "full": bool(result["full"]),
            "remaining": int(progress["remaining"]),
            "bonus_added": int(progress.get("bonus_added") or 0),
            "bonus_awarded": int(progress.get("bonus_awarded") or 0),
            "mistakes": int(progress["mistakes"]),
        })

    def click(self):
        """تأیید هر کلیک — کلاینت هرگز نمی‌داند خطِ بعدی کدام است."""
        b = self._body()
        tok = auth.verify(str(b.get("round_token") or ""))
        if not tok or tok.get("kind") != "round":
            return self._json({"ok": False, "error": "توکن دور نامعتبر"}, 401)
        player = self._player()
        if not player or player["id"] != tok["pid"]:
            return self._fail("ورود مجدد لازم است", 401)
        rid = int(tok["rid"])
        row = state.get_round(rid)
        if not row:
            return self._json({"ok": False, "error": "دور پیدا نشد"}, 404)
        if row["status"] not in ("issued", "playing") or row["mode"] == "predict" or row.get("game_data") not in (None, "", "{}"):
            return self._json({"ok": False, "error": "این دور از رابط بازی جدید استفاده می‌کند یا تمام شده است"}, 409)

        try:
            idx = int(b.get("index"))
            correct_order = json.loads(row["correct_order"] or "[]")
            n = len(correct_order)
        except Exception:
            return self._fail("درخواست نامعتبر")

        if not (0 <= idx < n):
            return self._fail("جای خط نامعتبر")

        fixed = int(row["fixed"])
        if fixed >= n:
            return self._fail("این دور تکمیل شده است", 409)
        # در «فضای نمایش»، خطِ درست بعدی = جای نمایشِ خط شمارهٔ fixed
        inv = [0] * n
        for show_i, orig_i in enumerate(correct_order):
            inv[orig_i] = show_i
        expected = inv[fixed]
        is_correct = (idx == expected)

        if is_correct:
            st_new = state.bump_round_state(rid, add_fixed=1, click=idx,
                                            status="playing" if row["status"] == "issued" else None)
            return self._json({"ok": True, "correct": True, "fixed": st_new["fixed"], "total": n,
                               "done": st_new["fixed"] == n})
        else:
            st_new = state.bump_round_state(rid, add_mistake=1, click=idx,
                                            status="playing" if row["status"] == "issued" else None)
            return self._json({"ok": True, "correct": False, "fixed": st_new["fixed"], "total": n,
                               "mistakes": st_new["mistakes"]})

    def finish_round(self):
        body = self._body()
        token, round_row = self._round_for_request(body)
        if round_row is None:
            return
        if round_row["status"] not in ("issued", "playing"):
            return self._fail("این دور قبلاً ثبت شده یا منقضی است", 409)

        if not round_row.get("seen_at"):
            round_row = state.start_round(int(round_row["id"])) or round_row
        started_at = int(round_row.get("seen_at") or round_row["issued_at"])
        started_at_ms = int(round_row.get("seen_at_ms") or started_at * 1000)
        now = int(time.time())
        elapsed_ms = max(0, time.time_ns() // 1_000_000 - started_at_ms)
        elapsed = elapsed_ms // 1000
        game_public, private = self._game_payload(round_row)
        forfeit = body.get("forfeit") is True or body.get("forfeit") == 1
        requested_reason = body.get("reason")
        finish_reason = requested_reason if requested_reason in ("time", "mistake", "quit", "finish") else ""
        client_score = body.get("client_score")

        player = state.get_player(int(token["pid"]))
        score_sid = (player or {}).get("student_id", "")
        score_major = (player or {}).get("major", "")
        score_name = clean_name(player["name"]) if player else "بی‌نام"
        mode = str(round_row["mode"])
        lang = str(round_row["lang"])
        level = int(round_row["level"])

        if isinstance(private, dict):
            total = max(1, int(private.get("units") or round_row.get("lines") or 1))
            issued_bonus = max(0, int(round_row.get("bonus_awarded") or 0))
            duration = max(0, int(round_row.get("seconds") or 0)) + max(0, int(round_row.get("bonus") or 0)) * issued_bonus
            timed_out = elapsed_ms > (duration + antifraud.MAX_DURATION_GRACE_S) * 1000
            response = body.get("response")
            # Compatibility for the previous multiple-choice payload shape.
            if not isinstance(response, dict):
                response = {}
            if "choice" not in response and "choice" in body and isinstance(game_public, dict):
                options = game_public.get("data", {}).get("choices", [])
                choice = body.get("choice")
                try:
                    index = int(choice)
                    if 0 <= index < len(options) and isinstance(options[index], dict):
                        response["choice"] = options[index].get("id", "")
                except (TypeError, ValueError):
                    response["choice"] = choice
            graded = quiz_games.grade(mode, private, response)
            saved = max(0, min(total, int(round_row.get("fixed") or 0)))
            fixed = saved if forfeit or timed_out else max(saved, int(graded["correct_units"]))
            win = bool(not forfeit and not timed_out and (saved >= total or graded["full"]) and fixed >= total)
            time_left = max(0, duration - elapsed)
            explanation = str(graded.get("explanation") or "")[:500]
        else:
            # Legacy rounds remain finishable after an upgrade; their clock is
            # still server-owned and client-supplied seconds are ignored.
            try:
                seq = [int(x) for x in (body.get("seq") or [])]
            except (TypeError, ValueError):
                return self._fail("seq نامعتبر")
            correct_order = json.loads(round_row.get("correct_order") or "[]")
            total = max(1, len(correct_order))
            duration = max(0, int(round_row.get("seconds") or 0)) + max(0, int(round_row.get("bonus") or 0)) * max(0, int(round_row.get("fixed") or 0))
            timed_out = elapsed_ms > (duration + antifraud.MAX_DURATION_GRACE_S) * 1000
            if mode == "predict":
                fixed = int(not forfeit and not timed_out and body.get("choice") == correct_order[0])
            elif forfeit or timed_out:
                fixed = min(max(0, int(round_row.get("fixed") or 0)), total - 1)
            elif len(seq) == total and sorted(seq) == list(range(total)):
                fixed = 0
                for index in seq:
                    if correct_order[index] != fixed:
                        break
                    fixed += 1
            else:
                return self._fail("ترتیب نامعتبر است")
            win = fixed == total and not forfeit and not timed_out
            time_left = max(0, duration - elapsed)
            explanation = ""

        if win:
            outcome = "win"
        elif timed_out or finish_reason == "time":
            outcome = "timeout"
        elif finish_reason == "mistake":
            outcome = "loss"
        elif finish_reason == "quit" or forfeit:
            outcome = "quit"
        else:
            outcome = "partial"

        score = antifraud.final_score(fixed, win, time_left, total)
        score_id = state.add_score(
            player_id=int(token["pid"]), name=score_name,
            stage=round_row["stage"], student_id=score_sid, major=score_major,
            mode=mode, lang=lang, level=level, lines=f"{fixed}/{total}",
            score=score, client_score=client_score, win=int(win), outcome=outcome, time_left=time_left,
            duration_ms=elapsed_ms, created_at=now, ip=self._ip(), round_id=int(round_row["id"]),
        )
        if not score_id:
            return self._fail("این نتیجه قبلاً ثبت شده است", 409)
        return self._json({
            "ok": True, "win": bool(win), "outcome": outcome, "score": score,
            "correct_lines": fixed, "total_lines": total,
            "mistakes": int(round_row.get("mistakes") or 0),
            "time_left": time_left, "timed_out": bool(timed_out),
            "explanation": explanation, "server_trusted": True,
        })

    def admin_active(self):
        """منسوخ — به admin_api منتقل شد."""
        return admin_api.stage_save(self)

    def reset_scores(self):
        if not admin_ok(self.headers):
            return self._fail("دسترسی ادمین لازم است", 403)
        return self._json({"ok": True, "deleted": state.delete_all_scores()})


state.init()
with state.connect() as _con:
    _source, _warn = bootstrap_admin_password(_con, passwords.hash_password, state.DATA_DIR)
    _con.commit()
    if _warn:
        _safe_print("[ptg] " + _warn)

def local_ip() -> str:
    """آی‌پی LAN برای این‌که گوشی‌ها هم بتوانند وصل شوند."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    try:
        srv = ThreadingHTTPServer(("0.0.0.0", PORT), H)
    except OSError as e:
        _safe_print(f"[ptg] خطا: پورت {PORT} آزاد نیست ({e.strerror}). PORT=8010 را امتحان کن.", flush=True)
        sys.exit(2)
    _safe_print(f"[ptg] ready → http://localhost:{PORT}  |  http://{local_ip()}:{PORT}", flush=True)
    _safe_print(f"[ptg] db={state.DB_PATH}", flush=True)
    srv.serve_forever()
