"""
PLAY THE GAME — سرور (فقط پایتون استاندارد)

مسیرها:
  GET  /                      بازی
  GET  /healthz               سلامت
  POST /api/register          {first_name, last_name, username, student_id, education_level, major, phone, password}
  POST /api/login             {username, password} → {player_token, ...}
  POST /api/begin-round       {player_token, mode,lang,level,time,shields,bonus}
                                  → {round_token, round_id, shuffled_lines, output, seconds, ...}
  POST /api/finish-round      {round_token, seq, shields_used, seconds_left}
                                  → {ok, win, score, correct_lines, ...}   ← امتیاز سمت سرور
  GET  /api/round-result      بازیابی نتیجهٔ ثبت‌شده برای مالک دور
  GET  /api/scores            جدول
  POST /api/scores/reset      پاک‌سازی تأییدشدهٔ نتایج (ادمین)
  GET  /api/me (Bearer)  اطلاعات شرکت‌کننده

هیچ‌جای این فایل، خط‌های «درستِ» پازل قبل از پایان دور به کلاینت نمی‌رود.
"""
from __future__ import annotations

import base64
import binascii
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

from src import auth, state, antifraud, passwords, admin_api, quiz_games, practice_games, network  # noqa: E402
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
PROFILE_THEMES = frozenset({
    "brand", "violet", "ocean", "mint", "sunset",
    "candy-robot", "mint-playground", "lavender-dream", "sky-quest",
    "peach-soda", "forest-buddy", "midnight-mascot", "royal-game",
    "galaxy-violet", "night-emerald", "charcoal-rose",
})
AVATAR_PRESET_IDS = frozenset(
    path.stem for path in (ROOT / "assets" / "avatars").glob("*.webp")
    if re.fullmatch(r"[a-z0-9-]+", path.stem)
)

_lock = threading.Lock()
_free_play_lock = threading.Lock()
_FREE_PLAY_TTL_SECONDS = 12 * 60 * 60
_FREE_PLAY_DESCRIPTIONS = {
    "sort": "خط‌های برنامه را در ترتیب منطقی کنار هم بچین.",
    "predict": "کد را بخوان و خروجی واقعی را از میان گزینه‌ها پیدا کن.",
    "flash": "کد را به خاطر بسپار و پس از ناپدیدشدن خروجی را انتخاب کن.",
    "graph": "گره‌ها و وزن یال‌ها را دنبال کن تا مسیر کم‌هزینه را بسازی.",
    "tree": "گره‌های درخت را بر اساس نوع پیمایش خواسته‌شده لمس کن.",
    "stack": "عملیات پشته را اجرا کن و خروجی‌های آخرین‌ورودی را دنبال کن.",
    "paging": "ارجاع‌های حافظه را شبیه‌سازی و صفحهٔ قربانی را انتخاب کن.",
    "huffman": "رشتهٔ بیت را با جدول کد هافمن به متن برگردان.",
    "dfa": "ماشین حالت را برای هر ورودی به حالت درست هدایت کن.",
    "sortlive": "عددها را با جابه‌جایی خانه‌های مجاور صعودی مرتب کن.",
    "knapsack": "ارزش وسایل را بیشینه کن و از ظرفیت کوله عبور نکن.",
    "konigsberg": "درجهٔ گره‌ها را بررسی و امکان مسیر اویلری را تعیین کن.",
    "schedule": "کارهای بدون هم‌پوشانی را برای بیشترین ارزش انتخاب کن.",
    "math": "یک پرسش ریاضی و محاسباتی را با انتخاب پاسخ حل کن.",
    "trivia": "یک پرسش علمی یا رایانشی کوتاه را پاسخ بده.",
}


def _build_free_play_game(mode: str, lang: str, level: int):
    if mode in practice_games.GAMES:
        return practice_games.build(mode, level)
    return quiz_games.build(mode, lang, level)


def _grade_free_play_game(mode: str, private: dict, response):
    if mode in practice_games.GAMES:
        return practice_games.grade(mode, private, response)
    return quiz_games.grade(mode, private, response)


_FREE_PLAY_MULTIPLE_CHOICE_MODES = frozenset({"predict", "flash", "math", "trivia"} | set(practice_games.GAMES))
_FREE_PLAY_CHOICE_PENALTY_PER_MISTAKE = 25
_FREE_PLAY_CHOICE_MAX_WRONG_CHOICES = 3


def _free_play_mistake_penalty(mode: str, level: int) -> int:
    level = max(1, min(3, int(level)))
    return _FREE_PLAY_CHOICE_PENALTY_PER_MISTAKE * level if mode in _FREE_PLAY_MULTIPLE_CHOICE_MODES else 5


def _free_play_points(fixed: int, total: int, level: int, win: bool, mistakes: int, mode: str = "") -> int:
    """A server-calculated practice score, isolated from contest points."""
    total = max(1, int(total))
    fixed = max(0, min(total, int(fixed)))
    level = max(1, min(3, int(level)))
    base = (100 * level * fixed + total // 2) // total
    completion = 25 * level if win else 0
    mistake_count = max(0, int(mistakes))
    if mode in _FREE_PLAY_MULTIPLE_CHOICE_MODES:
        penalty_per_mistake = _FREE_PLAY_CHOICE_PENALTY_PER_MISTAKE * level
        penalty = min(_FREE_PLAY_CHOICE_MAX_WRONG_CHOICES * penalty_per_mistake,
                      mistake_count * penalty_per_mistake)
    else:
        penalty = min(25 * level, mistake_count * 5)
    return max(0, base + completion - penalty)


_rate: dict[str, list[float]] = {}
_feedback_rate: dict[str, list[float]] = {}
_login_rate: dict[str, list[float]] = {}
_rate_cleaned_at = 0.0
_feedback_cleaned_at = 0.0
_login_cleaned_at = 0.0
_RATE_KEY_LIMIT = 8192


def _prune_rate_store(store: dict[str, list[float]], now: float, window: int) -> None:
    """Remove stale identities and cap memory use under a stream of unique IPs."""
    for key, stamps in list(store.items()):
        fresh = [stamp for stamp in stamps if now - stamp < window]
        if fresh:
            store[key] = fresh
        else:
            store.pop(key, None)
    if len(store) > _RATE_KEY_LIMIT:
        oldest = sorted(store, key=lambda key: store[key][-1])[:len(store) - _RATE_KEY_LIMIT]
        for key in oldest:
            store.pop(key, None)


def _check_rate(store: dict[str, list[float]], checks: list[tuple[str, int]], now: float,
                window: int, cleanup_name: str) -> bool:
    global _rate_cleaned_at, _feedback_cleaned_at, _login_cleaned_at
    last_cleaned = globals()[cleanup_name]
    with _lock:
        if now - last_cleaned >= 60 or len(store) > _RATE_KEY_LIMIT:
            _prune_rate_store(store, now, window)
            if cleanup_name == "_rate_cleaned_at":
                _rate_cleaned_at = now
            elif cleanup_name == "_feedback_cleaned_at":
                _feedback_cleaned_at = now
            else:
                _login_cleaned_at = now
        allowed = True
        for key, cap in checks:
            stamps = [stamp for stamp in store.get(key, []) if now - stamp < window]
            store[key] = stamps
            if len(stamps) >= max(1, int(cap)):
                allowed = False
        if allowed:
            for key, _ in checks:
                store[key].append(now)
        return allowed


def rate_ok(ip: str, actor: str = "") -> bool:
    """IP quota plus a separate signed-in player/admin quota."""
    now = time.time()
    checks = [("ip:" + (ip or "?"), RATE["per_min"])]
    if actor:
        checks.append(("actor:" + actor, RATE["per_player_min"]))
    return _check_rate(_rate, checks, now, 60, "_rate_cleaned_at")


def login_rate_ok(ip: str, username: str = "") -> bool:
    """Short rolling login throttle; no account-wide lockout that enables easy DoS."""
    normalized = str(username or "").strip().casefold()[:80] or "?"
    checks = [("login-ip:" + (ip or "?"), 12),
              ("login-name:" + (ip or "?") + ":" + normalized, 8)]
    return _check_rate(_login_rate, checks, time.time(), 60, "_login_cleaned_at")


def feedback_rate_ok(ip: str, actor: str = "") -> bool:
    """A secondary quota protects feedback without punishing shared-IP testers."""
    now = time.time()
    checks = [("feedback-ip:" + (ip or "?"), 20 if actor else 8)]
    if actor:
        checks.append(("feedback-actor:" + actor, 4))
    return _check_rate(_feedback_rate, checks, now, 600, "_feedback_cleaned_at")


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



_DIGIT_TRANSLATION = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def clean_digits(raw, max_len=15) -> str:
    """Translate Persian/Arabic digits without silently deleting other characters."""
    value = str(raw or "").translate(_DIGIT_TRANSLATION).strip()
    if len(value) > max_len or not re.fullmatch(r"[0-9]*", value):
        return ""
    return value


def normalize_phone(raw) -> str:
    """Accept 09xxxxxxxxx with optional whitespace and Persian/Arabic digits."""
    value = str(raw or "").translate(_DIGIT_TRANSLATION)
    compact = re.sub(r"\s+", "", value)
    return compact if re.fullmatch(r"09[0-9]{9}", compact) else ""


USERNAME_RE = re.compile(r"^[A-Za-z0-9._]{3,20}$")
RESERVED_USERNAMES = frozenset({
    "admin", "administrator", "organizer", "support", "system", "playthegame", "مدیر", "ادمین",
})


def normalized_username(value) -> str:
    return str(value or "").strip().casefold()


def valid_student_id(sid: str) -> bool:
    return bool(re.fullmatch(r"[0-9]{6,15}", sid))


def valid_phone(ph: str) -> bool:
    return bool(normalize_phone(ph))


def valid_avatar_data_url(value: str) -> bool:
    match = re.fullmatch(r"data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/]*={0,2})", value, re.IGNORECASE)
    if not match:
        return False
    try:
        image = base64.b64decode(match.group(2), validate=True)
    except (ValueError, binascii.Error):
        return False
    if not image or len(image) > 150_000:
        return False
    kind = match.group(1).lower()
    if kind == "png":
        return image.startswith(b"\x89PNG\r\n\x1a\n")
    if kind == "jpeg":
        return image.startswith(b"\xff\xd8\xff")
    return len(image) >= 12 and image.startswith(b"RIFF") and image[8:12] == b"WEBP"


def clean_name(raw, max_len=24) -> str:
    s = (raw or "بی‌نام")
    s = str(s).replace("<", "").replace(">", "").strip()
    return (s or "بی‌نام")[:max_len]


NON_STUDENT_EDUCATION_LEVEL = "دانشجو نیستم"
EDUCATION_LEVELS = ("کارشناسی", "کارشناسی ارشد", "دکتری", NON_STUDENT_EDUCATION_LEVEL)
EDUCATION_LEVEL_SET = frozenset(EDUCATION_LEVELS)
MAX_MAJOR_LENGTH = 80


def normalize_education_level(raw) -> str:
    return raw.strip() if isinstance(raw, str) else ""


def normalize_major(raw) -> str:
    """Trim and collapse whitespace in a user's free-text major."""
    if not isinstance(raw, str):
        return ""
    return " ".join(raw.split())


def admin_ok(headers) -> bool:
    """Accept only a signed admin session issued for the current password hash."""
    a = headers.get("Authorization", "")
    tok = a[7:].strip() if a.startswith("Bearer ") else headers.get("X-Admin-Token", "")
    p = auth.verify(tok) if tok else None
    return bool(
        p and p.get("kind") == "admin"
        and p.get("pv") == admin_api.admin_auth_version()
    )


def _rate_actor(identity) -> str:
    if not isinstance(identity, dict):
        return ""
    kind = identity.get("kind")
    if kind in ("player", "round"):
        try:
            return f"player:{int(identity.get('pid') or 0)}" if int(identity.get("pid") or 0) > 0 else ""
        except (TypeError, ValueError):
            return ""
    return "admin" if kind == "admin" else ""


class H(BaseHTTPRequestHandler):
    server_version = "PTG/2.0"
    protocol_version = "HTTP/1.1"

    def version_string(self):
        return self.server_version

    def end_headers(self):
        # Keep the app self-contained while allowing Arena's cross-origin preview
        # frame. Do not send X-Frame-Options, which would block that preview.
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; base-uri 'self'; object-src 'none'; form-action 'self'; "
            "frame-ancestors 'self' https://arena.ai https://*.arena.ai https://*.e2b.app; "
            "script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'",
        )
        super().end_headers()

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
        if hasattr(self, "_body_cache"):
            return self._body_cache
        length_headers = self.headers.get_all("Content-Length", [])
        if self.headers.get("Transfer-Encoding") or len(length_headers) > 1:
            self._body_error = ("قالب انتقال بدنهٔ درخواست پشتیبانی نمی‌شود", 400)
            self._body_cache = {}
            self.close_connection = True
            return self._body_cache
        raw_length = length_headers[0].strip() if length_headers else "0"
        if not re.fullmatch(r"[0-9]{1,12}", raw_length):
            self._body_error = ("طول درخواست نامعتبر است", 400)
            self._body_cache = {}
            self.close_connection = True
            return self._body_cache
        n = int(raw_length)
        # Profile pictures are resized in the browser before base64 encoding.
        if n > 256_000:
            self._body_error = ("حجم درخواست بیش از حد مجاز است", 413)
            self._body_cache = {}
            self.close_connection = True
            return self._body_cache
        if n == 0:
            self._body_cache = {}
            return self._body_cache
        try:
            raw = self.rfile.read(n)
            value = json.loads(raw.decode("utf-8"))
            self._body_cache = value if isinstance(value, dict) else {}
        except Exception:
            self._body_error = ("بدنهٔ درخواست JSON معتبر نیست", 400)
            self._body_cache = {}
        return self._body_cache

    def _audit_login_failure(self, username: str, action: str = "login_failed") -> None:
        label = "".join(ch for ch in str(username or "")[:40] if ord(ch) >= 32)
        state.audit("player", action, f"username={label}; ip={self._ip()}")

    # ---------- routes ----------
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        try:
            u = urlparse(self.path)
            p, q = u.path, parse_qs(u.query)
            if p.startswith("/api/"):
                header = self.headers.get("Authorization", "")
                bearer = header[7:].strip() if header.startswith("Bearer ") else ""
                identity = auth.verify(bearer) if bearer else None
                if not rate_ok(self._ip(), _rate_actor(identity)):
                    return self._fail("درخواست زیاد است؛ کمی صبر کن", 429)
            state.ensure_ready()
            if p == "/healthz":
                return self._json({"ok": True, "time": int(time.time()), "flags": state.flag_count(),
                                   "version": os.getenv("PTG_REVISION", "local")})
            if p in {"/api/scores", "/api/active", "/api/me", "/api/profile", "/api/my-stage",
                     "/api/current-round", "/api/round-result", "/api/topics", "/api/majors",
                     "/api/free-play/games"}:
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
                                   "major": row["major"] if row else None,
                                   "education_level": row.get("education_level", "") if row else None})
            if p == "/api/profile":
                prof = state.player_profile(row["id"])
                if not prof:
                    return self._json({"ok": False, "error": "حساب پیدا نشد"}, 404)
                from src.puzzles import MODE_NAMES as _mode_names
                prof["badge_names"] = {mode: _mode_names[mode] for mode in prof["badges"] if mode in _mode_names}
                prof["practice_names"] = {
                    **_mode_names,
                    **{mode: details["name"] for mode, details in practice_games.GAMES.items()},
                }
                return self._json({"ok": True, **prof})
            if p == "/api/active":
                return self._json({"ok": True, **admin_api.stage_public()})
            if p == "/api/current-round":
                current = state.active_round(int(row["id"]))
                if not current:
                    return self._json({"ok": True, "active": False})
                return self._json(self._round_descriptor(current, resumed=True))
            if p == "/api/round-result":
                try:
                    round_id = int((q.get("round_id") or [""])[0])
                except (TypeError, ValueError):
                    return self._fail("شناسهٔ دور نامعتبر است", 400)
                if round_id <= 0 or round_id > 2**63 - 1:
                    return self._fail("شناسهٔ دور نامعتبر است", 400)
                result = state.round_result(round_id, int(row["id"]))
                if not result:
                    return self._json({"ok": True, "finished": False})
                return self._json({"ok": True, "finished": True,
                                   "result": self._finish_result_payload(result)})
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
                stage = admin_api.stage_public()
                return self._json({
                    "ok": True,
                    "site_title": settings.get("site_title", "PLAY THE GAME"),
                    "site_subtitle": settings.get("site_subtitle", ""),
                    "registration_open": settings.get("registration_open", "1") != "0",
                    "majors": majors,
                    "contest": {
                        "stage": stage["stage"],
                        "title": stage["title"],
                        "games": stage["games_names"],
                        "state": stage["state"],
                        "finished": stage["finished"],
                        "start_at": stage["start_at"],
                        "end_at": stage["end_at"],
                    },
                    "now": int(time.time()),
                })
            if p == "/api/majors":
                return self._json(state.major_stats())
            if p == "/api/free-play/games":
                games = [
                    {"mode": mode, "name": quiz_games.MODE_NAMES.get(mode, mode),
                     "category": "کدنویسی و الگوریتم",
                     "description": _FREE_PLAY_DESCRIPTIONS.get(mode, "یک چالش کوتاه را حل کن.")}
                    for mode in quiz_games.MODE_KINDS
                ]
                games.extend({
                    "mode": mode, "name": details["name"], "category": practice_games.CATEGORY,
                    "description": details["description"],
                } for mode, details in practice_games.GAMES.items())
                return self._json({
                    "ok": True,
                    "games": games,
                    "languages": [
                        {"code": code, "name": name}
                        for code, name in quiz_games.LANG_NAMES.items()
                    ],
                    "levels": [
                        {"value": level, "name": name}
                        for level, name in quiz_games.LEVEL_NAMES.items()
                    ],
                })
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
                return self._json({"ok": True, "stage": admin_api.stage_effective(include_progress=True)})
            if p == "/api/admin/players":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.players_list(self, q)
            if p == "/api/admin/player-rewards":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.player_rewards(self, q)
            if p == "/api/admin/rewards":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.rewards_list(self, q)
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
            if p.startswith("/assets/avatars/"):
                name = p.removeprefix("/assets/avatars/")
                if not re.fullmatch(r"[a-z0-9-]+\.webp", name):
                    return self._fail("not found", 404)
                avatar = ROOT / "assets" / "avatars" / name
                try:
                    data = avatar.read_bytes()
                except FileNotFoundError:
                    return self._fail("not found", 404)
                return self._send(200, data, "image/webp", cacheable=True)
            if p.startswith("/assets/game-artwork/"):
                name = p.removeprefix("/assets/game-artwork/")
                if not re.fullmatch(r"[a-z0-9_-]+\.webp", name):
                    return self._fail("not found", 404)
                artwork = ROOT / "assets" / "game-artwork" / name
                try:
                    data = artwork.read_bytes()
                except FileNotFoundError:
                    return self._fail("not found", 404)
                return self._send(200, data, "image/webp", cacheable=True)
            if p == "/assets/lobby.webp":
                return self._send(200, (ROOT / "assets/lobby.webp").read_bytes(), "image/webp")
            if p.startswith("/fonts/") and p.endswith(".woff2"):
                f = ROOT / "assets" / "fonts" / p.split("/")[-1]
                if not f.exists():
                    return self._fail("font not found", 404)
                return self._send(200, f.read_bytes(), "font/woff2", cacheable=True)
            if p == "/profile-badges.css":
                css = ROOT / "public" / "profile-badges.css"
                if not css.exists():
                    return self._fail("profile badge stylesheet not found", 404)
                # The HTML carries a content-hashed URL; also avoid retaining stale CSS on phones/proxies.
                return self._send(200, css.read_bytes(), "text/css; charset=utf-8")
            if p == "/admin.css":
                return self._send(200, _asset("admin.css", ADMIN_CSS), "text/css; charset=utf-8")
            if p == "/choice-control.css":
                return self._send(200, _asset("choice-control.css", ""), "text/css; charset=utf-8")
            if p == "/choice-control.js":
                return self._send(200, _asset("choice-control.js", ""), "application/javascript; charset=utf-8")
            if p == "/admin.js":
                return self._send(200, _asset("admin.js", ADMIN_JS), "application/javascript; charset=utf-8")
            if p in ("/organizer", "/organizer/"):
                return admin_api.admin_page(self)
            if p in ("/", "/index.html", "/play-the-game.html", "/admin", "/admin/", "/admin.html"):
                try:
                    data = GAME_FILE.read_bytes()
                except FileNotFoundError:
                    return self._fail("public/play-the-game.html ساخته نشده — python3 scripts/build.py", 503)
                return self._send(200, data, "text/html; charset=utf-8")
            return self._fail("not found", 404)
        except Exception as e:
            _safe_print("[ptg] GET error:", e, flush=True)
            return self._fail("internal error", 500)

    def do_POST(self):
        # BaseHTTPRequestHandler may serve multiple keep-alive requests on the
        # same instance. The decoded body and parse error are request-scoped.
        self.__dict__.pop("_body_cache", None)
        self.__dict__.pop("_body_error", None)
        try:
            p = urlparse(self.path).path
            body = self._body()
            if getattr(self, "_body_error", None):
                message, status = self._body_error
                return self._fail(message, status)
            auth_header = self.headers.get("Authorization", "")
            bearer = auth_header[7:].strip() if auth_header.startswith("Bearer ") else ""
            identity = None
            for candidate in (bearer, body.get("player_token"), body.get("round_token")):
                if candidate:
                    identity = auth.verify(str(candidate))
                    if identity:
                        break
            actor = _rate_actor(identity)
            ip = self._ip()
            if not rate_ok(ip, actor):
                return self._fail("درخواست زیاد است؛ کمی صبر کن", 429)
            if p in ("/api/login", "/api/admin/login"):
                username = body.get("username") or ("admin" if p == "/api/admin/login" else "")
                if not login_rate_ok(ip, str(username)):
                    return self._fail("تلاش‌های ورود زیاد است؛ یک دقیقه دیگر دوباره امتحان کن", 429)
            state.ensure_ready()
            if p == "/api/feedback":
                if not feedback_rate_ok(self._ip(), actor):
                    return self._fail("برای جلوگیری از پیام‌های تکراری کمی بعد دوباره تلاش کن", 429)
                return self.submit_feedback()
            if p == "/api/register":
                return self.register()
            if p == "/api/signup-availability":
                return self.signup_availability()
            if p == "/api/login":
                return self.login()
            if p == "/api/profile":
                return self.save_profile()
            if p == "/api/password":
                return self.change_my_password()
            if p == "/api/begin-round":
                return self.begin_round()
            if p == "/api/free-play/start":
                return self.free_play_start()
            if p == "/api/free-play/resume":
                return self.free_play_resume()
            if p == "/api/free-play/round-start":
                return self.free_play_round_start()
            if p == "/api/free-play/state":
                return self.free_play_state()
            if p == "/api/free-play/progress":
                return self.free_play_progress()
            if p == "/api/free-play/abandon":
                return self.free_play_abandon()
            if p == "/api/free-play/finish":
                return self.free_play_finish()
            if p == "/api/round-start":
                return self.start_round()
            if p == "/api/round-progress":
                return self.round_progress()
            if p == "/api/round-state":
                return self.round_state()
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
            if p == "/api/admin/rewards":
                if not admin_ok(self.headers):
                    return self._fail("دسترسی ادمین لازم است", 403)
                return admin_api.rewards_action(self)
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

    def signup_availability(self):
        """Narrow public boolean checks for registration; never return account details."""
        body = self._body()
        response = {"ok": True}
        if "username" in body:
            username = str(body.get("username") or "").strip()
            normalized = normalized_username(username)
            valid = bool(USERNAME_RE.fullmatch(username))
            reserved = normalized in RESERVED_USERNAMES
            response["username_valid"] = valid
            response["username_reserved"] = reserved
            response["username_available"] = bool(
                valid and not reserved and not state.find_player_by_username(username)
            )
        if "student_id" in body:
            student_id = clean_digits(body.get("student_id"), 15)
            valid = valid_student_id(student_id)
            duplicate = state.find_player_by_sid(student_id) if valid else None
            player = self._player()
            response["student_id_valid"] = valid
            response["student_id_available"] = bool(
                valid and (not duplicate or (player and int(duplicate["id"]) == int(player["id"])))
            )
        return self._json(response)

    def register(self):
        """ثبت‌نام با هویت کاربری، اطلاعات تحصیلی/فعالیت، تلفن و گذرواژه."""
        if state.get_setting("registration_open") == "0":
            return self._fail("ثبت‌نام فعلاً بسته است", 403)
        body = self._body()
        first = clean_name(body.get("first_name"), 24)
        last = clean_name(body.get("last_name"), 32)
        username_input = str(body.get("username") or "").strip()
        username = username_input.lower()
        education_level = normalize_education_level(body.get("education_level"))
        is_student = education_level in EDUCATION_LEVELS[:3]
        sid = clean_digits(body.get("student_id"), 15) if is_student else ""
        major = normalize_major(body.get("major"))
        phone = normalize_phone(body.get("phone"))
        password = str(body.get("password") or "")
        password_confirm = str(body.get("password_confirm") or "")
        name = f"{first} {last}".strip()

        if len(first) < 2:
            return self._fail("نام را کامل بنویس", 400)
        if len(last) < 2:
            return self._fail("نام خانوادگی را کامل بنویس", 400)
        if normalized_username(username_input) in RESERVED_USERNAMES:
            return self._fail("این نام کاربری قابل استفاده نیست.", 400)
        if not USERNAME_RE.fullmatch(username):
            return self._fail("نام کاربری باید ۳ تا ۲۰ نویسهٔ انگلیسی، عدد، نقطه یا زیرخط باشد.", 400)
        if education_level not in EDUCATION_LEVEL_SET:
            return self._fail("مقطع تحصیلی را انتخاب کن.", 400)
        if is_student and not valid_student_id(sid):
            return self._fail("شمارهٔ دانشجویی را درست وارد کن.", 400)
        if not major:
            return self._fail(
                "رشته یا حوزهٔ فعالیت را وارد کن." if not is_student else "رشتهٔ تحصیلی را وارد کن.", 400,
            )
        if len(major) > MAX_MAJOR_LENGTH:
            return self._fail("رشته یا حوزهٔ فعالیت باید حداکثر ۸۰ نویسه باشد.", 400)
        if not valid_phone(phone):
            return self._fail("شمارهٔ تلفن همراه را درست وارد کن.", 400)
        pw_err = passwords.password_problem(password)
        if pw_err:
            return self._fail(pw_err, 400)
        if "password_confirm" in body and password_confirm != password:
            return self._fail("رمز عبور و تکرار آن یکسان نیستند.", 400)

        if state.find_player_by_username(username):
            return self._fail("این نام کاربری قبلاً گرفته شده است.", 409)
        if sid and state.find_player_by_sid(sid):
            return self._fail("این شمارهٔ دانشجویی قبلاً ثبت شده است.", 409)

        pw_hash = passwords.hash_password(password)
        tmp = auth.sign({"kind": "player", "n": name}, ttl_seconds=PLAYER_TOKEN_TTL)
        try:
            pid = state.create_player(
                name, tmp, self._ip(),
                student_id=sid, phone=phone, first_name=first, last_name=last,
                username=username, password_hash=pw_hash, major=major,
                education_level=education_level,
            )
        except sqlite3.IntegrityError:
            # The transaction repeats both canonical checks, while normalized DB
            # indexes remain the last guard against simultaneous registrations.
            if state.find_player_by_username(username):
                return self._fail("این نام کاربری قبلاً گرفته شده است.", 409)
            if sid and state.find_player_by_sid(sid):
                return self._fail("این شمارهٔ دانشجویی قبلاً ثبت شده است.", 409)
            return self._fail("ثبت‌نام با این مشخصات ممکن نشد؛ دوباره تلاش کن", 409)
        final = auth.sign({"kind": "player", "pid": pid, "n": name, "ver": 0}, ttl_seconds=PLAYER_TOKEN_TTL)
        with state.connect() as con:
            con.execute("UPDATE players SET recover_token=? WHERE id=?", (final, pid))
        return self._json({
            "ok": True, "player_token": final, "name": name, "first_name": first,
            "last_name": last, "username": username, "student_id": sid, "major": major,
            "education_level": education_level, "player_id": pid, "returning": False,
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
            self._audit_login_failure(username)
            time.sleep(0.35)
            return self._json({"ok": False, "error": "نام کاربری یا رمز عبور اشتباه است"}, 401)
        if int(row.get("blocked") or 0):
            self._audit_login_failure(username, "login_blocked")
            return self._json({"ok": False, "error": "این حساب مسدود شده است — با برگزارکننده تماس بگیر"}, 403)
        if not passwords.verify_password(password, row["password_hash"]):
            self._audit_login_failure(username)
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
            "major": row.get("major", ""), "education_level": row.get("education_level", ""),
            "player_id": pid, "returning": True,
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
        student_id = None
        education_level = None
        major = None
        identity_fields = {"phone", "student_id", "education_level", "major"}
        if identity_fields.intersection(body):
            effective_education_level = normalize_education_level(
                body.get("education_level") if "education_level" in body else row.get("education_level", "")
            )
            if effective_education_level not in EDUCATION_LEVEL_SET:
                return self._fail("مقطع تحصیلی را انتخاب کن.", 400)
            is_student = effective_education_level in EDUCATION_LEVELS[:3]
            effective_major = normalize_major(
                body.get("major") if "major" in body else row.get("major", "")
            )
            if not effective_major:
                return self._fail(
                    "رشته یا حوزهٔ فعالیت را وارد کن." if not is_student else "رشتهٔ تحصیلی را وارد کن.", 400,
                )
            if len(effective_major) > MAX_MAJOR_LENGTH:
                return self._fail("رشته یا حوزهٔ فعالیت باید حداکثر ۸۰ نویسه باشد.", 400)
            effective_phone = normalize_phone(body.get("phone") if "phone" in body else row.get("phone", ""))
            if not valid_phone(effective_phone):
                return self._fail("شمارهٔ تلفن همراه را درست وارد کن.", 400)
            effective_student_id = clean_digits(
                body.get("student_id") if "student_id" in body else row.get("student_id", ""), 15,
            ) if is_student else ""
            if is_student and not valid_student_id(effective_student_id):
                return self._fail("شمارهٔ دانشجویی را درست وارد کن.", 400)
            if effective_student_id:
                duplicate = state.find_player_by_sid(effective_student_id)
                if duplicate and int(duplicate["id"]) != int(pid):
                    return self._fail("این شمارهٔ دانشجویی قبلاً ثبت شده است.", 409)
            phone = effective_phone
            student_id = effective_student_id
            education_level = effective_education_level
            major = effective_major

        avatar = None
        if "avatar" in body:
            avatar = str(body.get("avatar") or "").strip()
            # یا ایموجی/حروف اول (حداکثر ۱۶ نویسه، بدون تگ)، یا تصویر data:image
            if len(avatar) > 200000:
                return self._fail("تصویر پروفایل خیلی بزرگ است", 400)
            if avatar.startswith("data:image/"):
                if not valid_avatar_data_url(avatar):
                    return self._fail("تصویر باید PNG، JPG یا WebP معتبر و کمتر از ۱۵۰ کیلوبایت باشد", 400)
            elif avatar:
                numbered_preset = avatar.startswith("avatar:") and avatar[7:] in AVATAR_PRESET_IDS
                if (len(avatar) > 16 and not numbered_preset) or any(c in avatar for c in "<>\n\r\t"):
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
                                 education_level=education_level, avatar=avatar, bio=bio, theme=theme)
        except sqlite3.IntegrityError:
            return self._fail("این شمارهٔ دانشجویی قبلاً ثبت شده است.", 409)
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

    @staticmethod
    def _practice_descriptor(session, *, practice_token: str, resumed: bool = False):
        game = json.loads(json.dumps(session.get("game") or {}, ensure_ascii=False))
        started = bool(session.get("started"))
        if not started and isinstance(game, dict):
            game.pop("data", None)
            game.pop("prompt", None)
            game.pop("title", None)
        now_ms = time.time_ns() // 1_000_000
        preview_remaining_ms = 0
        if started and session.get("mode") == "flash":
            data = game.get("data") if isinstance(game, dict) else None
            if isinstance(data, dict) and session.get("preview_started_at_ms") is not None:
                preview_ms = max(0, int(data.get("preview_seconds") or 5)) * 1000
                elapsed_ms = max(0, now_ms - int(session["preview_started_at_ms"]))
                preview_remaining_ms = max(0, preview_ms - elapsed_ms)
                if preview_remaining_ms <= 0:
                    data.pop("preview", None)
                    data.pop("preview_seconds", None)
                else:
                    data["preview_seconds"] = max(1, (preview_remaining_ms + 999) // 1000)
        total = max(1, int(session.get("units") or 1))
        fixed = max(0, min(total, int(session.get("fixed") or 0)))
        mistakes = max(0, int(session.get("mistakes") or 0))
        score_preview = _free_play_points(
            fixed, total, int(session.get("level") or 1), bool(session.get("full")), mistakes,
            str(session.get("mode") or ""),
        )
        return {
            "ok": True, "active": True, "practice": True, "practice_token": practice_token,
            "resumed": bool(resumed), "started": started,
            "mode": session.get("mode"),
            "mode_name": game.get("name") or game.get("title") or session.get("mode"),
            "game_index": 1, "games_total": 1, "lang": session.get("lang"),
            "level": int(session.get("level") or 1), "line_count": total,
            "seconds": 0, "shields": 0, "bonus": 0, "game": game,
            "preview_remaining_ms": preview_remaining_ms,
            "progress": {"fixed": fixed, "mistakes": mistakes, "full": bool(session.get("full")),
                         "score_preview": score_preview},
            "ui_state": session.get("ui_state") or {},
        }

    def _free_play_session(self, body, player, *, active_only=True):
        practice_token = str(body.get("practice_token") or "")
        if len(practice_token) < 32:
            return None, self._fail("توکن بازی آزاد نامعتبر است", 401)
        now = int(time.time())
        session = state.get_practice_session(
            practice_token, now=now, active_only=active_only,
        )
        if not session:
            return None, self._fail("این بازی تمرینی دیگر فعال نیست؛ یک بازی تازه شروع کن", 410)
        if int(session.get("player_id") or 0) != int(player["id"]):
            return None, self._fail("این بازی آزاد متعلق به حساب دیگری است", 403)
        if active_only and session.get("status") != "active":
            return None, self._fail("این بازی تمرینی دیگر فعال نیست؛ یک بازی تازه شروع کن", 410)
        if active_only and int(session.get("expires_at") or 0) <= now:
            return None, self._fail("مهلت این بازی آزاد تمام شده است؛ یک بازی تازه شروع کن", 410)
        return session, None

    def free_play_start(self):
        """Create an unranked, persistent attempt; contest rounds remain untouched."""
        player = self._player()
        if not player:
            return self._fail("اول وارد حساب کاربری شو", 401)
        body = self._body()
        mode = str(body.get("mode") or "").strip()
        is_math = mode in practice_games.GAMES
        lang = "math" if is_math else str(body.get("lang") or "js").strip()
        try:
            level = int(body.get("level") or 2)
        except (TypeError, ValueError):
            return self._fail("سطح بازی نامعتبر است", 400)
        if mode not in quiz_games.MODE_KINDS and not is_math:
            return self._fail("بازی انتخاب‌شده نامعتبر است", 400)
        if not is_math and lang not in quiz_games.LANG_NAMES:
            return self._fail("زبان انتخاب‌شده نامعتبر است", 400)
        if level not in quiz_games.LEVEL_NAMES:
            return self._fail("سطح بازی نامعتبر است", 400)
        try:
            game, private = _build_free_play_game(mode, lang, level)
        except (TypeError, ValueError) as exc:
            return self._fail(str(exc) or "ساخت بازی تمرینی ممکن نشد", 400)
        if not isinstance(private, dict) or not isinstance(game, dict):
            return self._fail("دادهٔ بازی معتبر نیست", 500)

        practice_token = secrets.token_urlsafe(32)
        now = int(time.time())
        with _free_play_lock:
            session = state.create_practice_session(
                practice_token, int(player["id"]), mode, lang, level, game, private,
                max(1, int(private.get("units") or 1)), now=now,
                expires_at=now + _FREE_PLAY_TTL_SECONDS,
            )
        return self._json(self._practice_descriptor(session, practice_token=practice_token))

    def free_play_resume(self):
        player = self._player()
        if not player:
            return self._fail("اول وارد حساب کاربری شو", 401)
        body = self._body()
        with _free_play_lock:
            session, error = self._free_play_session(body, player)
            if error:
                return error
            token = str(body.get("practice_token") or "")
            return self._json(self._practice_descriptor(session, practice_token=token, resumed=True))

    def free_play_round_start(self):
        player = self._player()
        if not player:
            return self._fail("اول وارد حساب کاربری شو", 401)
        body = self._body()
        with _free_play_lock:
            session, error = self._free_play_session(body, player)
            if error:
                return error
            token = str(body.get("practice_token") or "")
            preview = session.get("mode") == "flash"
            started = state.start_practice_session(
                token, int(player["id"]), now=int(time.time()),
                expires_at=int(time.time()) + _FREE_PLAY_TTL_SECONDS, preview=preview,
            )
            if not started:
                return self._fail("شروع بازی تمرینی ممکن نشد", 410)
            return self._json(self._practice_descriptor(started, practice_token=token))

    def free_play_state(self):
        player = self._player()
        if not player:
            return self._fail("اول وارد حساب کاربری شو", 401)
        body = self._body()
        ui_state, ui_error = self._validated_ui_state(body.get("ui_state"))
        if ui_error:
            return self._fail(ui_error, 400)
        with _free_play_lock:
            session, error = self._free_play_session(body, player)
            if error:
                return error
            now = int(time.time())
            saved = state.save_practice_ui_state(
                str(body.get("practice_token") or ""), int(player["id"]), ui_state,
                now=now, expires_at=now + _FREE_PLAY_TTL_SECONDS,
            )
            if not saved:
                return self._fail("وضعیت بازی دیگر فعال نیست", 410)
        return self._json({"ok": True})

    def free_play_progress(self):
        player = self._player()
        if not player:
            return self._fail("اول وارد حساب کاربری شو", 401)
        body = self._body()
        ui_state = None
        if "ui_state" in body:
            ui_state, ui_error = self._validated_ui_state(body.get("ui_state"))
            if ui_error:
                return self._fail(ui_error, 400)
        with _free_play_lock:
            session, error = self._free_play_session(body, player)
            if error:
                return error
            result = _grade_free_play_game(session["mode"], session["private"], body.get("response"))
            current = max(0, int(result.get("correct_units") or 0))
            now = int(time.time())
            updated = state.save_practice_session(
                str(body.get("practice_token") or ""), int(player["id"]), now=now,
                expires_at=now + _FREE_PLAY_TTL_SECONDS, ui_state=ui_state, fixed=current,
                add_mistakes=int(bool(result.get("mistake"))), full=bool(result.get("full")),
            )
            if not updated:
                return self._fail("این بازی تمرینی دیگر فعال نیست", 410)
            fixed = max(0, int(updated.get("fixed") or 0))
            mistakes = max(0, int(updated.get("mistakes") or 0))
            total = max(1, int(result.get("total_units") or session.get("units") or 1))
            score_preview = _free_play_points(
                fixed, total, int(updated.get("level") or 1), bool(updated.get("full")), mistakes,
                str(updated.get("mode") or session.get("mode") or ""),
            )
            mistake_penalty = (_free_play_mistake_penalty(
                str(updated.get("mode") or session.get("mode") or ""), int(updated.get("level") or 1),
            ) if result.get("mistake") else 0)
            return self._json({
                "ok": True, "correct_units": fixed, "response_units": current,
                "total_units": total, "full": bool(result.get("full")), "remaining": 0,
                "bonus_added": 0, "bonus_awarded": 0,
                "mistakes": mistakes, "shields_left": 0,
                "exhausted": False, "score_preview": score_preview,
                "mistake_penalty": mistake_penalty,
            })

    def free_play_abandon(self):
        player = self._player()
        if not player:
            return self._fail("اول وارد حساب کاربری شو", 401)
        body = self._body()
        with _free_play_lock:
            session, error = self._free_play_session(body, player)
            if error:
                return error
            abandoned = state.abandon_practice_session(
                str(body.get("practice_token") or ""), int(player["id"]), now=int(time.time()),
            )
            if not abandoned:
                return self._fail("این بازی دیگر فعال نیست", 410)
        return self._json({"ok": True, "abandoned": True})

    @staticmethod
    def _practice_finish_response(result, session):
        return {
            "ok": True, "practice": True, "win": bool(result.get("win")),
            "outcome": result.get("outcome") or "partial", "score": int(result.get("score") or 0),
            "correct_lines": int(result.get("correct_units") or 0),
            "total_lines": max(1, int(result.get("total_units") or 1)),
            "mistakes": int(result.get("mistakes") or 0), "time_left": 0,
            "timed_out": False,
            "explanation": str(session.get("private", {}).get("explanation") or "")[:500],
            "server_trusted": True,
        }

    def free_play_finish(self):
        player = self._player()
        if not player:
            return self._fail("اول وارد حساب کاربری شو", 401)
        body = self._body()
        practice_token = str(body.get("practice_token") or "")
        if len(practice_token) < 32:
            return self._fail("توکن بازی آزاد نامعتبر است", 401)
        with _free_play_lock:
            session, error = self._free_play_session(body, player, active_only=False)
            if error:
                return error
            existing = state.get_practice_result(int(session["id"]))
            if existing:
                return self._json(self._practice_finish_response(existing, session))
            now = int(time.time())
            if session.get("status") != "active" or int(session.get("expires_at") or 0) <= now:
                return self._fail("این بازی تمرینی دیگر فعال نیست؛ یک بازی تازه شروع کن", 410)
            response = body.get("response") if isinstance(body.get("response"), dict) else {}
            result = _grade_free_play_game(session["mode"], session["private"], response)
            fixed = max(int(session.get("fixed") or 0), int(result.get("correct_units") or 0))
            total = max(1, int(session.get("units") or result.get("total_units") or 1))
            forfeit = body.get("forfeit") is True or body.get("forfeit") == 1
            reason = str(body.get("reason") or "")
            win = bool((session.get("full") or result.get("full")) and not forfeit)
            if win:
                outcome = "win"
            elif forfeit and reason == "quit":
                outcome = "quit"
            elif forfeit and reason == "time":
                outcome = "timeout"
            elif forfeit and reason == "mistake":
                outcome = "loss"
            else:
                outcome = "partial"
            score = _free_play_points(
                fixed, total, int(session.get("level") or 1), win, int(session.get("mistakes") or 0),
                str(session.get("mode") or ""),
            )
            saved = state.complete_practice_session(
                practice_token, int(player["id"]), score=score, win=win, outcome=outcome,
                mistakes=int(session.get("mistakes") or 0), correct_units=fixed,
                total_units=total, now=now,
            )
            if not saved:
                return self._fail("ثبت نتیجهٔ تمرین ممکن نشد", 409)
            return self._json(self._practice_finish_response(saved, session))

    def begin_round(self):
        body = self._body()
        player = self._player()
        if not player:
            return self._json({"ok": False, "error": "شرکت‌کننده نامعتبر"}, 401)
        if not player.get("student_id") or not player.get("phone") or not player.get("password_hash"):
            return self._json({"ok": False, "error": "ثبت‌نام کامل نیست — نام، شماره دانشجویی و تلفن لازم است"}, 403)

        player_id = int(player["id"])
        existing_round = state.active_round(player_id)
        if existing_round:
            return self._json(self._round_descriptor(existing_round, resumed=True))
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
        lang = str(config.get("lang") or "js")
        try:
            level = int(config.get("level") or 2)
            seconds = max(10, min(antifraud.MAX_ROUND_DURATION_S, int(config.get("time") or 30)))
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
            mode, lang, level, total_units, json.dumps(legacy_order), seconds, bonus,
            game_data=private_blob, shields=shields, stage=stage, stage_key=stage_key,
            game_index=game_index + 1, games_total=len(games),
        )
        created = state.get_round(round_id)
        if not created:
            return self._fail("ساخت دور بازی ممکن نشد", 500)
        return self._json(self._round_descriptor(created, resumed=created["puzzle_key"] != round_key))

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
        if str(token.get("pk") or "") != str(row.get("puzzle_key") or "")[:16]:
            self._fail("توکن این دور دیگر معتبر نیست", 401)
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

    @staticmethod
    def _ui_state_from_row(round_row):
        try:
            value = json.loads(round_row.get("ui_state") or "{}")
            return value if isinstance(value, dict) else {}
        except (TypeError, ValueError):
            return {}

    def _round_descriptor(self, round_row, *, resumed: bool):
        """Return only mission metadata before the player's explicit start."""
        public, _private = self._game_payload(round_row)
        if isinstance(public, dict):
            game = {key: value for key, value in public.items() if key not in {"data", "prompt", "title"}}
        else:
            mode = str(round_row.get("mode") or "sort")
            game = {"mode": mode, "name": MODE_NAMES.get(mode, mode)}
        mode = str(round_row.get("mode") or "sort")
        started_ms = round_row.get("seen_at_ms")
        if started_ms is None and round_row.get("seen_at"):
            started_ms = int(round_row["seen_at"]) * 1000
        started = started_ms is not None
        seconds = max(0, min(antifraud.MAX_ROUND_DURATION_S, int(round_row.get("seconds") or 0)))
        bonus = max(0, int(round_row.get("bonus") or 0))
        awarded = max(0, int(round_row.get("bonus_awarded") or 0))
        duration_ms = antifraud.round_duration_seconds(seconds, bonus, awarded) * 1000
        solved_at_ms = round_row.get("solved_at_ms")
        timer_at_ms = min(time.time_ns() // 1_000_000, int(solved_at_ms)) if solved_at_ms else time.time_ns() // 1_000_000
        elapsed_ms = max(0, timer_at_ms - int(started_ms)) if started else 0
        remaining_ms = max(0, duration_ms - elapsed_ms) if started else seconds * 1000
        remaining = (remaining_ms + 999) // 1000
        fixed = max(0, int(round_row.get("fixed") or 0))
        total_units = max(1, int((_private or {}).get("units") or round_row.get("lines") or 1))
        shields_applicable = not isinstance(_private, dict) or mode in quiz_games.SHIELDED_MODES
        exhausted = (shields_applicable
                     and max(0, int(round_row.get("mistakes") or 0)) > max(0, int(round_row.get("shields") or 0)))
        score_fixed = min(fixed, total_units - 1) if exhausted else fixed
        score_preview = antifraud.final_score(
            score_fixed, bool(score_fixed >= total_units and not exhausted), remaining, total_units,
        )
        progress = {
            "fixed": fixed,
            "mistakes": max(0, int(round_row.get("mistakes") or 0)),
            "bonus_awarded": awarded,
            "remaining": remaining,
            "expired": bool(started and elapsed_ms > (duration_ms + antifraud.MAX_DURATION_GRACE_S * 1000)),
            "solved": bool(solved_at_ms),
            "exhausted": exhausted,
            "score_preview": score_preview,
        }
        token = auth.sign({
            "kind": "round", "rid": int(round_row["id"]), "pid": int(round_row["player_id"]),
            "pk": str(round_row.get("puzzle_key") or "")[:16], "mode": mode,
            "game_index": max(1, int(round_row.get("game_index") or 1)),
            "games_total": max(1, int(round_row.get("games_total") or 1)),
            "lang": str(round_row.get("lang") or "js"), "level": int(round_row.get("level") or 1),
        }, ttl_seconds=ROUND_TOKEN_TTL)
        return {
            "ok": True, "active": True, "resumed": bool(resumed), "started": bool(started),
            "round_id": int(round_row["id"]), "round_token": token,
            "mode": mode, "mode_name": MODE_NAMES.get(mode, mode),
            "game_index": max(1, int(round_row.get("game_index") or 1)),
            "games_total": max(1, int(round_row.get("games_total") or 1)),
            "lang": str(round_row.get("lang") or "js"), "level": int(round_row.get("level") or 1),
            "seconds": seconds, "shields": max(0, int(round_row.get("shields") or 0)),
            "shields_applicable": shields_applicable,
            "bonus": bonus, "line_count": max(1, int(round_row.get("lines") or 1)),
            "game": game, "progress": progress, "ui_state": self._ui_state_from_row(round_row),
        }

    @staticmethod
    def _validated_ui_state(value):
        if not isinstance(value, dict):
            return None, "وضعیت بازی نامعتبر است"
        try:
            encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError, RecursionError):
            return None, "وضعیت بازی نامعتبر است"
        if len(encoded.encode("utf-8")) > 16_384:
            return None, "وضعیت بازی بیش از حد بزرگ است"
        return value, ""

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
        now_ms = time.time_ns() // 1_000_000
        started_ms = int(started.get("seen_at_ms") or int(started["seen_at"]) * 1000)
        solved_at_ms = started.get("solved_at_ms")
        timer_at_ms = min(now_ms, int(solved_at_ms)) if solved_at_ms else now_ms
        elapsed_ms = max(0, timer_at_ms - started_ms)
        duration = antifraud.round_duration_seconds(
            started.get("seconds") or 0, started.get("bonus") or 0, started.get("bonus_awarded") or 0,
        )
        remaining_ms = max(0, duration * 1000 - elapsed_ms)
        remaining = (remaining_ms + 999) // 1000
        public, _private = self._game_payload(started)
        public = json.loads(json.dumps(public)) if isinstance(public, dict) else None
        preview_remaining_ms = 0
        if isinstance(public, dict) and started.get("mode") == "flash":
            data = public.get("data")
            if isinstance(data, dict):
                try:
                    preview_ms = max(0, int(data.get("preview_seconds") or 5)) * 1000
                except (TypeError, ValueError):
                    preview_ms = 5_000
                preview_remaining_ms = max(0, preview_ms - elapsed_ms)
                if preview_remaining_ms <= 0:
                    data.pop("preview", None)
                    data.pop("preview_seconds", None)
                else:
                    data["preview_seconds"] = max(1, (preview_remaining_ms + 999) // 1000)
        fixed = max(0, int(started.get("fixed") or 0))
        total_units = max(1, int(started.get("lines") or 1))
        mistakes = max(0, int(started.get("mistakes") or 0))
        mode = str(started.get("mode") or "sort")
        shields_applicable = not isinstance(_private, dict) or mode in quiz_games.SHIELDED_MODES
        exhausted = shields_applicable and mistakes > max(0, int(started.get("shields") or 0))
        score_fixed = min(fixed, total_units - 1) if exhausted else fixed
        score_preview = antifraud.final_score(
            score_fixed, bool(score_fixed >= total_units and not exhausted), remaining, total_units,
        )
        return self._json({
            "ok": True, "server_now": now, "started_at": int(started["seen_at"]),
            "seconds_left": remaining, "bonus_awarded": int(started.get("bonus_awarded") or 0),
            "fixed": fixed, "mistakes": mistakes, "shields_applicable": shields_applicable,
            "shields_left": max(0, int(started.get("shields") or 0) - mistakes),
            "score_preview": score_preview, "solved": bool(solved_at_ms),
            "ui_state": self._ui_state_from_row(started), "game": public,
            "preview_remaining_ms": preview_remaining_ms,
            "expired": elapsed_ms > (duration + antifraud.MAX_DURATION_GRACE_S) * 1000,
        })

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
        ui_state = None
        if "ui_state" in body:
            ui_state, ui_error = self._validated_ui_state(body.get("ui_state"))
            if ui_error:
                return self._fail(ui_error, 400)
        progress = state.record_round_progress(
            int(row["id"]), int(result["correct_units"]),
            add_mistake=1 if result.get("mistake") else 0,
            grace_seconds=antifraud.MAX_DURATION_GRACE_S,
            enforce_shields=row["mode"] in quiz_games.SHIELDED_MODES,
            ui_state=ui_state, solved=bool(result.get("full")),
        )
        if not progress:
            return self._fail("این دور دیگر فعال نیست", 409)
        if progress.get("expired"):
            return self._fail("مهلت این دور تمام شده است", 409)
        total_units = max(1, int(result.get("total_units") or 1))
        score_fixed = min(int(progress["fixed"]), total_units - 1) if progress.get("exhausted") else int(progress["fixed"])
        score_preview = antifraud.final_score(
            score_fixed, bool(score_fixed >= total_units and not progress.get("exhausted")),
            int(progress["remaining"]), total_units,
        )
        return self._json({
            "ok": True, "correct_units": int(progress["fixed"]),
            "response_units": int(result["correct_units"]),
            "total_units": total_units,
            "full": bool(result["full"] and not progress.get("exhausted")),
            "remaining": int(progress["remaining"]),
            "score_preview": score_preview,
            "bonus_added": int(progress.get("bonus_added") or 0),
            "bonus_awarded": int(progress.get("bonus_awarded") or 0),
            "mistakes": int(progress["mistakes"]),
            "shields_left": max(0, int(row.get("shields") or 0) - int(progress["mistakes"])),
            "exhausted": bool(progress.get("exhausted")),
        })

    def round_state(self):
        body = self._body()
        token, row = self._round_for_request(body)
        if row is None:
            return
        if row["status"] not in ("issued", "playing"):
            return self._fail("این دور دیگر فعال نیست", 409)
        ui_state, ui_error = self._validated_ui_state(body.get("ui_state"))
        if ui_error:
            return self._fail(ui_error, 400)
        if not state.save_round_ui_state(int(row["id"]), ui_state):
            return self._fail("وضعیت دور دیگر فعال نیست", 409)
        return self._json({"ok": True})

    def click(self):
        """Secure compatibility endpoint for pre-quiz legacy ordering rounds."""
        body = self._body()
        token = auth.verify(str(body.get("round_token") or ""))
        if not token or token.get("kind") != "round":
            return self._json({"ok": False, "error": "توکن دور نامعتبر"}, 401)
        player = self._player()
        if not player or int(player["id"]) != int(token.get("pid") or 0):
            return self._fail("ورود مجدد لازم است", 401)
        round_id = int(token.get("rid") or 0)
        row = state.get_round(round_id)
        if not row:
            return self._json({"ok": False, "error": "دور پیدا نشد"}, 404)
        if int(row["player_id"]) != int(player["id"]):
            return self._fail("این دور متعلق به حساب دیگری است", 403)
        if (row["status"] not in ("issued", "playing") or row["mode"] == "predict"
                or row.get("game_data") not in (None, "", "{}")):
            return self._json({"ok": False, "error": "این دور از رابط بازی جدید استفاده می‌کند یا تمام شده است"}, 409)
        raw_index = body.get("index")
        if type(raw_index) is not int:
            return self._fail("جای خط نامعتبر")
        index = raw_index

        progress = state.record_legacy_click(
            round_id, index, grace_seconds=antifraud.MAX_DURATION_GRACE_S,
        )
        if not progress:
            return self._json({"ok": False, "error": "دور پیدا نشد"}, 404)
        if progress.get("invalid"):
            return self._fail("درخواست یا ترتیب دور نامعتبر است")
        if progress.get("inactive"):
            return self._fail("این دور دیگر فعال نیست", 409)
        if progress.get("expired"):
            return self._fail("مهلت این دور تمام شده است", 409)
        if progress.get("exhausted") and "correct" not in progress:
            return self._fail("شیلدهای این دور تمام شده‌اند", 409)
        return self._json({"ok": True, **progress})

    def _finish_result_payload(self, result_row):
        """Build the stable API response from the persisted result, not retry input."""
        try:
            fixed, total = (int(part) for part in str(result_row.get("score_lines") or "0/1").split("/", 1))
        except (TypeError, ValueError):
            fixed, total = 0, 1
        fixed = max(0, fixed)
        total = max(1, total)
        _public, private = self._game_payload({"game_data": result_row.get("round_game_data") or "{}"})
        explanation = str(private.get("explanation") or "")[:500] if isinstance(private, dict) else ""
        outcome = str(result_row.get("outcome") or "partial")
        mode = str(result_row.get("mode") or "")
        mistakes = max(0, int(result_row.get("mistakes") or 0))
        shields = max(0, int(result_row.get("shields") or 0))
        shields_applicable = not isinstance(private, dict) or mode in quiz_games.SHIELDED_MODES
        score_breakdown = antifraud.score_breakdown(
            fixed, bool(result_row.get("win")), result_row.get("time_left") or 0, total,
            mistakes=mistakes, shields=shields, shields_applicable=shields_applicable,
        )
        return {
            "ok": True,
            "win": bool(result_row.get("win")),
            "outcome": outcome,
            "score": int(result_row.get("score") or 0),
            "score_breakdown": score_breakdown,
            "correct_lines": fixed,
            "total_lines": total,
            "mistakes": max(0, int(result_row.get("mistakes") or 0)),
            "time_left": max(0, int(result_row.get("time_left") or 0)),
            "timed_out": bool(result_row.get("timed_out")),
            "explanation": explanation,
            "round_id": int(result_row.get("round_id") or 0),
            "mode": str(result_row.get("mode") or ""),
            "lang": str(result_row.get("lang") or ""),
            "level": int(result_row.get("level") or 0),
            "stage": int(result_row.get("stage") or 0),
            "game_index": int(result_row.get("game_index") or 1),
            "games_total": int(result_row.get("games_total") or 1),
            "server_trusted": True,
        }

    def finish_round(self):
        body = self._body()
        token, round_row = self._round_for_request(body)
        if round_row is None:
            return
        if round_row["status"] not in ("issued", "playing"):
            persisted = state.round_result(int(round_row["id"]), int(token["pid"]))
            if persisted:
                return self._json(self._finish_result_payload(persisted))
            return self._fail("این دور قبلاً ثبت شده یا منقضی است", 409)

        if not round_row.get("seen_at"):
            round_row = state.start_round(int(round_row["id"])) or round_row
        started_at = int(round_row.get("seen_at") or round_row["issued_at"])
        started_at_ms = int(round_row.get("seen_at_ms") or started_at * 1000)
        now = int(time.time())
        now_ms = time.time_ns() // 1_000_000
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
        shield_limit = max(0, int(round_row.get("shields") or 0))
        shield_enforced = (isinstance(private, dict) and mode in quiz_games.SHIELDED_MODES) or not isinstance(private, dict)
        shield_exhausted = bool(
            shield_enforced and int(round_row.get("mistakes") or 0) > shield_limit
        )
        if shield_exhausted:
            # The submitted forfeit flag is advisory only. The server's mistake
            # count and shield budget decide whether a win is still possible.
            forfeit = True
            finish_reason = "mistake"

        # When progress already proved a complete answer, preserve that exact
        # server timestamp; UI feedback/network latency after the win must not
        # reduce the player's awarded time.
        solved_at_ms = round_row.get("solved_at_ms")
        finish_at_ms = min(now_ms, int(solved_at_ms)) if solved_at_ms and not forfeit else now_ms
        elapsed_ms = max(0, finish_at_ms - started_at_ms)
        elapsed = elapsed_ms // 1000

        if isinstance(private, dict):
            total = max(1, int(private.get("units") or round_row.get("lines") or 1))
            issued_bonus = max(0, int(round_row.get("bonus_awarded") or 0))
            duration = antifraud.round_duration_seconds(
                round_row.get("seconds") or 0, round_row.get("bonus") or 0, issued_bonus,
            )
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
            score_cap = total - 1 if shield_exhausted else total
            saved = max(0, min(score_cap, int(round_row.get("fixed") or 0)))
            fixed = saved if forfeit or timed_out else max(saved, int(graded["correct_units"]))
            if shield_exhausted:
                fixed = min(fixed, total - 1)
            win = bool(not forfeit and not timed_out and (saved >= total or graded["full"]) and fixed >= total)
            time_left = max(0, duration - elapsed)
        else:
            # Legacy rounds remain finishable after an upgrade; their clock and
            # verified click progress are server-owned, not client assertions.
            raw_seq = body.get("seq")
            if raw_seq is not None and not isinstance(raw_seq, list):
                return self._fail("seq نامعتبر")
            try:
                if any(type(value) is not int for value in (raw_seq or [])):
                    return self._fail("seq نامعتبر")
                seq = raw_seq or []
                correct_order = json.loads(round_row.get("correct_order") or "[]")
                if (not isinstance(correct_order, list)
                        or any(type(value) is not int for value in correct_order)
                        or not correct_order
                        or sorted(correct_order) != list(range(len(correct_order)))):
                    return self._fail("ترتیب دور نامعتبر است", 409)
            except (TypeError, ValueError):
                return self._fail("ترتیب دور نامعتبر است", 409)
            total = len(correct_order)
            stored_fixed = max(0, min(total, int(round_row.get("fixed") or 0)))
            legacy_bonus = max(0, int(round_row.get("bonus_awarded") or 0), stored_fixed)
            duration = antifraud.round_duration_seconds(
                round_row.get("seconds") or 0, round_row.get("bonus") or 0, legacy_bonus,
            )
            timed_out = elapsed_ms > (duration + antifraud.MAX_DURATION_GRACE_S) * 1000
            if mode == "predict":
                fixed = int(not forfeit and not timed_out and body.get("choice") == correct_order[0])
            elif forfeit or timed_out:
                fixed = min(stored_fixed, total - 1)
            else:
                fixed = stored_fixed
                if seq:
                    if (len(seq) != total or any(not 0 <= value < total for value in seq)
                            or sorted(seq) != list(range(total))):
                        return self._fail("ترتیب نامعتبر است")
                    verified = 0
                    for index in seq:
                        if correct_order[index] != verified:
                            break
                        verified += 1
                    fixed = max(fixed, verified)
            if shield_exhausted:
                fixed = min(fixed, total - 1)
            win = fixed == total and not forfeit and not timed_out and not shield_exhausted
            time_left = max(0, duration - elapsed)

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
            enforce_shields=shield_enforced,
            player_id=int(token["pid"]), name=score_name,
            stage=round_row["stage"], student_id=score_sid, major=score_major,
            mode=mode, lang=lang, level=level, lines=f"{fixed}/{total}",
            score=score, client_score=client_score, win=int(win), outcome=outcome, time_left=time_left,
            duration_ms=elapsed_ms, timed_out=int(timed_out), created_at=now, ip=self._ip(),
            round_id=int(round_row["id"]),
        )
        persisted = state.round_result(int(round_row["id"]), int(token["pid"]))
        if not persisted:
            if not score_id:
                # Another request may have won the atomic close; in that case
                # the saved row is returned above. No row means this was a
                # competing/stale attempt with no recoverable result.
                return self._fail("این نتیجه قبلاً ثبت شده است", 409)
            return self._fail("نتیجه ثبت شد اما بازخوانی آن ممکن نشد", 500)
        return self._json(self._finish_result_payload(persisted))

    def admin_active(self):
        """منسوخ — به admin_api منتقل شد."""
        return admin_api.stage_save(self)

    def reset_scores(self):
        if not admin_ok(self.headers):
            return self._fail("دسترسی ادمین لازم است", 403)
        if self._body().get("confirmation") != "حذف نتایج":
            return self._fail("برای تأیید، عبارت «حذف نتایج» را وارد کن", 400)
        deleted = state.delete_all_scores()
        state.audit("admin", "results_reset", f"scores={deleted}; stage=all; source=legacy")
        return self._json({"ok": True, "deleted": deleted})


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
