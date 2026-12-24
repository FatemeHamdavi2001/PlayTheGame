"""
پایگاه‌داده — SQLite با WAL (بدون وابستگی بیرونی)

جدول‌ها:
  players    شرکت‌کننده‌ها (نام + توکن بازیابی)
  rounds     هر نشستِ بازی که سرور صادر کرده (پازل قفل‌شده در آن)
  scores     نتایج نهایی — امتیاز همیشه سمت سرور حساب می‌شود
  feedback   پیشنهادها و گزارش‌های باگ ارسال‌شده از حساب‌های کاربری
  player_rewards هدایا و جایزه‌های ثبت‌شده توسط ادمین
  flags      پرچم‌های ضدتقلب (نشست‌های مشکوک)
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import threading
import time
import unicodedata
from pathlib import Path

from src import antifraud
from src.puzzles import COMPETITION_GAMES

DATA_DIR = Path(os.environ.get("DATA_DIR") or (Path(__file__).resolve().parent.parent / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "ptg.sqlite3"
_IDENTITY_DIGIT_TRANSLATION = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_IDENTITY_TRIM_CHARS = "".join(chr(codepoint) for codepoint in range(0x110000) if chr(codepoint).isspace())


def _identity_trim_sql_expression(column: str) -> str:
    """SQLite trim expression using the same Unicode boundary whitespace as str.strip()."""
    return f"trim({column}, '{_IDENTITY_TRIM_CHARS}')"


def _username_sql_expression(column: str = "username") -> str:
    return f"lower({_identity_trim_sql_expression(column)})"


def normalize_student_id_identity(value) -> str:
    """Canonical valid student number for duplicate scans and lookups."""
    text = str(value or "").translate(_IDENTITY_DIGIT_TRANSLATION).strip()
    return text if re.fullmatch(r"[0-9]{6,15}", text) else ""


def _student_id_sql_expression(column: str = "student_id") -> str:
    """SQLite expression mirroring digit translation and whitespace trimming for the index."""
    expression = _identity_trim_sql_expression(column)
    for source, target in zip("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"):
        expression = f"replace({expression}, '{source}', '{target}')"
    return _identity_trim_sql_expression(expression)


def _identity_duplicate_groups(con: sqlite3.Connection):
    """Scan legacy identity values before normalized unique indexes are installed."""
    usernames: dict[str, list[int]] = {}
    student_ids: dict[str, list[int]] = {}
    for row in con.execute("SELECT id, username, student_id FROM players ORDER BY id"):
        username_key = str(row["username"] or "").strip().casefold()
        if username_key:
            usernames.setdefault(username_key, []).append(int(row["id"]))
        student_key = normalize_student_id_identity(row["student_id"])
        if student_key:
            student_ids.setdefault(student_key, []).append(int(row["id"]))
    return (
        {key: ids for key, ids in usernames.items() if len(ids) > 1},
        {key: ids for key, ids in student_ids.items() if len(ids) > 1},
    )


_SCHEMA = """
CREATE TABLE IF NOT EXISTS players (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,                    -- نام کامل (نمایش در جدول)
    first_name TEXT NOT NULL DEFAULT '',
    last_name TEXT NOT NULL DEFAULT '',
    username TEXT NOT NULL DEFAULT '',     -- نام کاربری ورود
    password_hash TEXT NOT NULL DEFAULT '',
    auth_version INTEGER NOT NULL DEFAULT 0,
    student_id TEXT NOT NULL DEFAULT '',
    major TEXT NOT NULL DEFAULT '',        -- رشتهٔ تحصیلی
    education_level TEXT NOT NULL DEFAULT '', -- مقطع تحصیلی
    bio TEXT NOT NULL DEFAULT '',          -- دربارهٔ من (پروفایل)
    theme TEXT NOT NULL DEFAULT 'brand',   -- تم انتخابی بازی
    phone TEXT NOT NULL DEFAULT '',
    recover_token TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    ip TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_player_token ON players(recover_token);

CREATE TABLE IF NOT EXISTS rounds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player_id INTEGER NOT NULL,
    puzzle_key TEXT NOT NULL,        -- hash(code) — مرجع بازسازی در پایان دور
    puzzle_title TEXT NOT NULL DEFAULT '',  -- نام پازل برای بازسازی سمت سرور
    mode TEXT NOT NULL,
    lang TEXT NOT NULL,
    level INTEGER NOT NULL,
    lines INTEGER NOT NULL,
    issued_at INTEGER NOT NULL,
    seen_at INTEGER,                 -- وقتی داوطلب «شروع» را زد
    seen_at_ms INTEGER,              -- زمان دقیق شروع، برای سنجش سرعت تا میلی‌ثانیه
    solved_at_ms INTEGER,            -- لحظهٔ نخستین پاسخ کاملِ تأییدشده از سوی سرور
    finished_at INTEGER,
    status TEXT NOT NULL DEFAULT 'issued', -- issued | playing | done
    correct_order TEXT NOT NULL DEFAULT '', -- ترتیب درست نسخه‌های قدیمی (JSON), فقط سمت سرور
    game_data TEXT NOT NULL DEFAULT '{}', -- دادهٔ خصوصی/پاسخ دورهای نسخهٔ جدید، فقط سمت سرور
    bonus_awarded INTEGER NOT NULL DEFAULT 0, -- زمان اضافهٔ تأییدشدهٔ سرور
    shields INTEGER NOT NULL DEFAULT 0, -- خطاهای قابل‌قبول برای همین دور
    stage INTEGER NOT NULL DEFAULT 0,
    stage_key TEXT NOT NULL DEFAULT '',
    game_index INTEGER NOT NULL DEFAULT 1,
    games_total INTEGER NOT NULL DEFAULT 1,
    ui_state TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_rounds_player ON rounds(player_id);

CREATE TABLE IF NOT EXISTS scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player_id INTEGER,
    name TEXT NOT NULL,
    student_id TEXT NOT NULL DEFAULT '',
    major TEXT NOT NULL DEFAULT '',
    mode TEXT NOT NULL,
    lang TEXT NOT NULL,
    level INTEGER NOT NULL,
    lines TEXT NOT NULL,
    score INTEGER NOT NULL,
    client_score INTEGER,
    win INTEGER NOT NULL,
    outcome TEXT NOT NULL DEFAULT 'partial',
    time_left INTEGER,
    duration_ms INTEGER,
    timed_out INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL,
    ip TEXT,
    round_id INTEGER
);
CREATE INDEX IF NOT EXISTS idx_scores_rank ON scores(win DESC, score DESC, created_at ASC);
CREATE INDEX IF NOT EXISTS idx_scores_badge_rank ON scores(mode, win, player_id, duration_ms);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player_id INTEGER,
    sender_name TEXT NOT NULL DEFAULT 'ناشناس',
    kind TEXT NOT NULL CHECK(kind IN ('bug','idea','other')),
    message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'new' CHECK(status IN ('new','read','done')),
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_feedback_status_created ON feedback(status, created_at DESC);

CREATE TABLE IF NOT EXISTS player_rewards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player_id INTEGER NOT NULL,
    kind TEXT NOT NULL DEFAULT 'gift' CHECK(kind IN ('win','occasion','gift','other')),
    title TEXT NOT NULL,
    message TEXT NOT NULL DEFAULT '',
    emoji TEXT NOT NULL DEFAULT 'gift',
    created_at INTEGER NOT NULL,
    created_by TEXT NOT NULL DEFAULT 'admin'
);
CREATE INDEX IF NOT EXISTS idx_player_rewards_created ON player_rewards(player_id, created_at DESC);

-- Free-play sessions and attempts are kept wholly separate from contest rounds/scores.
CREATE TABLE IF NOT EXISTS practice_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token_hash TEXT NOT NULL UNIQUE,
    player_id INTEGER NOT NULL,
    mode TEXT NOT NULL,
    lang TEXT NOT NULL,
    level INTEGER NOT NULL,
    game_json TEXT NOT NULL,
    answer_json TEXT NOT NULL,
    units INTEGER NOT NULL DEFAULT 1,
    fixed INTEGER NOT NULL DEFAULT 0,
    mistakes INTEGER NOT NULL DEFAULT 0,
    full INTEGER NOT NULL DEFAULT 0,
    ui_state TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','completed','abandoned')),
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL,
    started_at_ms INTEGER,
    preview_started_at_ms INTEGER,
    expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_practice_sessions_player ON practice_sessions(player_id, status, expires_at DESC);

CREATE TABLE IF NOT EXISTS practice_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL UNIQUE,
    player_id INTEGER NOT NULL,
    mode TEXT NOT NULL,
    lang TEXT NOT NULL,
    level INTEGER NOT NULL,
    score INTEGER NOT NULL DEFAULT 0,
    win INTEGER NOT NULL DEFAULT 0,
    outcome TEXT NOT NULL DEFAULT 'partial',
    mistakes INTEGER NOT NULL DEFAULT 0,
    correct_units INTEGER NOT NULL DEFAULT 0,
    total_units INTEGER NOT NULL DEFAULT 1,
    created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_practice_results_player ON practice_results(player_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_practice_results_best ON practice_results(player_id, mode, score DESC);

CREATE TABLE IF NOT EXISTS flags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    round_id INTEGER,
    player_id INTEGER,
    reason TEXT NOT NULL,
    detail TEXT,
    created_at INTEGER NOT NULL
);
"""


_ready = {"initialized": False}
_init_lock = threading.Lock()


def ensure_ready() -> None:
    """Initialize schema once per process instead of running migrations on requests."""
    if _ready["initialized"]:
        return
    with _init_lock:
        if _ready["initialized"]:
            return
        init()
        _ready["initialized"] = True


def backup_bytes() -> bytes:
    """کپی سازگار از کل دیتابیس — حتی وقتی WAL فعال است.

    از API رسمی sqlite3.backup استفاده می‌کند تا فایل نیمه‌نوشته تحویل نشود.
    """
    import tempfile

    fd, tmp = tempfile.mkstemp(suffix=".sqlite3")
    os.close(fd)
    try:
        src = sqlite3.connect(DB_PATH)
        dst = sqlite3.connect(tmp)
        try:
            with dst:
                src.backup(dst)
        finally:
            dst.close()
            src.close()
        return Path(tmp).read_bytes()
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass


_SEARCH_CHAR_TRANSLATION = str.maketrans({
    "ي": "ی", "ى": "ی", "ك": "ک", "ة": "ه", "ۀ": "ه",
    "أ": "ا", "إ": "ا", "ٱ": "ا", "ـ": "",
})
_PERSIAN_PHONETIC = {
    "ا": "a", "آ": "a", "ء": "", "ئ": "y", "ؤ": "v", "ع": "",
    "ب": "b", "پ": "p", "ت": "t", "ث": "s", "ج": "j", "چ": "ch",
    "ح": "h", "خ": "kh", "د": "d", "ذ": "z", "ر": "r", "ز": "z",
    "ژ": "zh", "س": "s", "ش": "sh", "ص": "s", "ض": "z", "ط": "t",
    "ظ": "z", "غ": "gh", "ف": "f", "ق": "gh", "ک": "k", "گ": "g",
    "ل": "l", "م": "m", "ن": "n", "و": "v", "ه": "h", "ی": "y",
}
_SEARCH_VOWELS = frozenset("aeiouy")


def _normalized_search_text(value) -> str:
    """Normalize Persian/Arabic spelling, Latin case, digits and spacing for admin search."""
    text = unicodedata.normalize("NFKC", str(value or "")).casefold().translate(_SEARCH_CHAR_TRANSLATION)
    chars = []
    for char in text:
        if char in "\u200c\u200d\ufeff":
            chars.append(" ")
        elif char.isdecimal():
            try:
                chars.append(str(unicodedata.digit(char)))
            except (TypeError, ValueError):
                chars.append(char)
        else:
            chars.append(char)
    return " ".join("".join(chars).split())


def _phonetic_skeleton(value: str) -> str:
    """A conservative consonant key so Persian and common Latin name spellings cross-match."""
    out = []
    for char in _normalized_search_text(value):
        if char in _PERSIAN_PHONETIC:
            letters = _PERSIAN_PHONETIC[char]
        elif "a" <= char <= "z":
            letters = "v" if char == "w" else char
        else:
            continue
        out.extend(letter for letter in letters if letter not in _SEARCH_VOWELS)
    return "".join(out)


def _player_search_match(query, *values) -> int:
    """SQLite callback used by both player and result search (including cross-script names)."""
    needle = _normalized_search_text(query)
    if not needle:
        return 1
    normalized = [_normalized_search_text(value) for value in values if value]
    if any(needle in value for value in normalized):
        return 1
    tokens = re.findall(r"[^\W_]+", needle, flags=re.UNICODE)
    if not tokens:
        return 0
    candidate_words = [word for value in normalized for word in re.findall(r"[^\W_]+", value, flags=re.UNICODE)]
    phonetics = {_phonetic_skeleton(word) for word in candidate_words}
    for token in tokens:
        if any(token in value for value in normalized):
            continue
        skeleton = _phonetic_skeleton(token)
        if len(skeleton) < 3 or skeleton not in phonetics:
            return 0
    return 1


def _active_is_open(cfg: dict, now: int | None = None) -> bool:
    """Match the organizer's effective manual/automatic stage-open rules."""
    now = int(time.time()) if now is None else int(now)
    cfg = _migrate_active_schedule(cfg)
    start_at = int(cfg.get("start_at") or 0)
    end_at = int(cfg.get("end_at") or 0)
    if int(cfg.get("auto") or 0) and start_at:
        return now >= start_at and (not end_at or now < end_at)
    return bool(int(cfg.get("open") or 0))


def connect() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    con.execute("PRAGMA foreign_keys=ON")
    con.create_function("ptg_player_search", -1, _player_search_match, deterministic=True)
    return con


def init() -> None:
    with connect() as con:
        con.executescript(_SCHEMA)
        cols = {r["name"] for r in con.execute("PRAGMA table_info(rounds)")}
        pcols = {r["name"] for r in con.execute("PRAGMA table_info(players)")}
        if "blocked" not in pcols:
            con.execute("ALTER TABLE players ADD COLUMN blocked INTEGER NOT NULL DEFAULT 0")
        for add in [
            ("student_id", "TEXT NOT NULL DEFAULT ''"),
            ("phone", "TEXT NOT NULL DEFAULT ''"),
            ("first_name", "TEXT NOT NULL DEFAULT ''"),
            ("last_name", "TEXT NOT NULL DEFAULT ''"),
            ("username", "TEXT NOT NULL DEFAULT ''"),
            ("password_hash", "TEXT NOT NULL DEFAULT ''"),
            ("auth_version", "INTEGER NOT NULL DEFAULT 0"),
            ("major", "TEXT NOT NULL DEFAULT ''"),
            ("education_level", "TEXT NOT NULL DEFAULT ''"),
        ]:
            if add[0] not in pcols:
                con.execute(f"ALTER TABLE players ADD COLUMN {add[0]} {add[1]}")
        if "avatar" not in pcols:
            con.execute("ALTER TABLE players ADD COLUMN avatar TEXT NOT NULL DEFAULT ''")
        if "bio" not in pcols:
            con.execute("ALTER TABLE players ADD COLUMN bio TEXT NOT NULL DEFAULT ''")
        if "theme" not in pcols:
            con.execute("ALTER TABLE players ADD COLUMN theme TEXT NOT NULL DEFAULT 'brand'")
        scols = {r["name"] for r in con.execute("PRAGMA table_info(scores)")}
        if "student_id" not in scols:
            con.execute("ALTER TABLE scores ADD COLUMN student_id TEXT NOT NULL DEFAULT ''")
        if "major" not in scols:
            con.execute("ALTER TABLE scores ADD COLUMN major TEXT NOT NULL DEFAULT ''")
        # Audit legacy values under the exact canonical rules before changing any
        # identity index. Never repair duplicate accounts automatically.
        duplicate_usernames, duplicate_student_ids = _identity_duplicate_groups(con)
        username_expression = _username_sql_expression()
        username_trimmed = _identity_trim_sql_expression("username")
        if duplicate_usernames:
            account_groups = [ids for ids in duplicate_usernames.values()]
            print("[ptg] normalized username duplicates found; unique index was not changed; "
                  f"account id groups={account_groups}. Resolve manually; no accounts were modified.", flush=True)
        else:
            con.execute(f"""CREATE UNIQUE INDEX IF NOT EXISTS idx_players_username_normalized
                ON players({username_expression}) WHERE {username_trimmed} <> ''""")
            con.execute("DROP INDEX IF EXISTS idx_players_un")
        student_expression = _student_id_sql_expression()
        student_valid = (f"length({student_expression}) BETWEEN 6 AND 15 AND "
                         f"{student_expression} NOT GLOB '*[^0-9]*'")
        if duplicate_student_ids:
            account_groups = [ids for ids in duplicate_student_ids.values()]
            print("[ptg] normalized student-number duplicates found; unique index was not changed; "
                  f"account id groups={account_groups}. Resolve manually; no accounts were modified.", flush=True)
        else:
            con.execute(f"""CREATE UNIQUE INDEX IF NOT EXISTS idx_players_student_id_normalized
                ON players({student_expression}) WHERE {student_valid}""")
            con.execute("DROP INDEX IF EXISTS idx_players_sid")
        fcols = {r["name"] for r in con.execute("PRAGMA table_info(flags)")}
        if "score_id" not in fcols:
            con.execute("ALTER TABLE flags ADD COLUMN score_id INTEGER")
        # Both the result filter and anti-cheat counter/list match flags through one of these keys.
        con.execute("CREATE INDEX IF NOT EXISTS idx_flags_score ON flags(score_id)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_flags_round ON flags(round_id)")
        rcols = {r["name"] for r in con.execute("PRAGMA table_info(rounds)")}
        if "stage" not in rcols:
            con.execute("ALTER TABLE rounds ADD COLUMN stage INTEGER NOT NULL DEFAULT 0")
        if "stage_key" not in rcols:
            con.execute("ALTER TABLE rounds ADD COLUMN stage_key TEXT NOT NULL DEFAULT ''")
        scols2 = {r["name"] for r in con.execute("PRAGMA table_info(scores)")}
        if "stage" not in scols2:
            con.execute("ALTER TABLE scores ADD COLUMN stage INTEGER NOT NULL DEFAULT 0")
        if "outcome" not in scols2:
            con.execute("ALTER TABLE scores ADD COLUMN outcome TEXT NOT NULL DEFAULT 'partial'")
            con.execute("UPDATE scores SET outcome=CASE WHEN win=1 THEN 'win' ELSE 'partial' END")
        if "timed_out" not in scols2:
            con.execute("ALTER TABLE scores ADD COLUMN timed_out INTEGER NOT NULL DEFAULT 0")
            con.execute("UPDATE scores SET timed_out=1 WHERE outcome='timeout'")
        if "round_id" in scols2:
            con.execute("CREATE INDEX IF NOT EXISTS idx_scores_round ON scores(round_id)")
        for add in [
            ("puzzle_title", "TEXT NOT NULL DEFAULT ''"),
            ("correct_order", "TEXT NOT NULL DEFAULT ''"),
            ("seconds", "INTEGER NOT NULL DEFAULT 30"),
            ("bonus", "INTEGER NOT NULL DEFAULT 2"),
            ("fixed", "INTEGER NOT NULL DEFAULT 0"),
            ("clicks", "TEXT NOT NULL DEFAULT '[]'"),
            ("mistakes", "INTEGER NOT NULL DEFAULT 0"),
            ("game_data", "TEXT NOT NULL DEFAULT '{}'"),
            ("bonus_awarded", "INTEGER NOT NULL DEFAULT 0"),
            ("shields", "INTEGER NOT NULL DEFAULT 0"),
            ("seen_at_ms", "INTEGER"),
            ("solved_at_ms", "INTEGER"),
            ("game_index", "INTEGER NOT NULL DEFAULT 1"),
            ("games_total", "INTEGER NOT NULL DEFAULT 1"),
            ("ui_state", "TEXT NOT NULL DEFAULT '{}'"),
        ]:
            if add[0] not in cols:
                con.execute(f"ALTER TABLE rounds ADD COLUMN {add[0]} {add[1]}")
        if "seen_at_ms" not in cols:
            con.execute("UPDATE rounds SET seen_at_ms=seen_at*1000 WHERE seen_at IS NOT NULL")
        reward_cols = {r["name"] for r in con.execute("PRAGMA table_info(player_rewards)")}
        for add in [
            ("reward_type", "TEXT NOT NULL DEFAULT 'other'"),
            ("value", "TEXT NOT NULL DEFAULT ''"),
            ("status", "TEXT NOT NULL DEFAULT 'awarded'"),
            ("delivery_status", "TEXT NOT NULL DEFAULT 'pending'"),
            ("delivered_at", "INTEGER"),
            ("updated_at", "INTEGER NOT NULL DEFAULT 0"),
            ("award_stage", "INTEGER"),
            ("award_rank", "INTEGER"),
            ("source", "TEXT NOT NULL DEFAULT 'manual'"),
        ]:
            if add[0] not in reward_cols:
                con.execute(f"ALTER TABLE player_rewards ADD COLUMN {add[0]} {add[1]}")
        con.execute("UPDATE player_rewards SET updated_at=created_at WHERE updated_at=0")
        con.execute("CREATE INDEX IF NOT EXISTS idx_player_rewards_type_status ON player_rewards(reward_type,status,delivery_status,created_at DESC)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_player_rewards_stage_rank ON player_rewards(award_stage,award_rank)")
    _ready["initialized"] = True


def _practice_token_hash(token: str) -> str:
    return hashlib.sha256(str(token).encode("utf-8")).hexdigest()


def _practice_session_from_row(row) -> dict | None:
    if not row:
        return None
    item = dict(row)
    for source, target, fallback in (
        ("game_json", "game", {}), ("answer_json", "private", {}), ("ui_state", "ui_state", {}),
    ):
        try:
            parsed = json.loads(item.pop(source, "{}"))
            item[target] = parsed if isinstance(parsed, dict) else fallback
        except (TypeError, ValueError):
            item[target] = fallback
    item["full"] = bool(item.get("full"))
    item["started"] = item.get("started_at_ms") is not None
    return item


def create_practice_session(token: str, player_id: int, mode: str, lang: str, level: int,
                            game: dict, private: dict, units: int, *, now: int, expires_at: int) -> dict:
    """Start a durable unranked attempt without writing to contest tables."""
    token_hash = _practice_token_hash(token)
    encoded_game = json.dumps(game, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    encoded_private = json.dumps(private, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        # Only the newest active attempt is resumable; old unfinished attempts
        # remain as audit rows, but are not deleted or counted as results.
        con.execute(
            "UPDATE practice_sessions SET status='abandoned', updated_at=? "
            "WHERE player_id=? AND status='active'",
            (int(now), int(player_id)),
        )
        cur = con.execute(
            """INSERT INTO practice_sessions
               (token_hash, player_id, mode, lang, level, game_json, answer_json, units,
                fixed, mistakes, full, ui_state, status, created_at, updated_at, expires_at)
               VALUES (?,?,?,?,?,?,?,?,0,0,0,'{}','active',?,?,?)""",
            (token_hash, int(player_id), str(mode), str(lang), int(level), encoded_game,
             encoded_private, max(1, int(units)), int(now), int(now), int(expires_at)),
        )
        row = con.execute("SELECT * FROM practice_sessions WHERE id=?", (cur.lastrowid,)).fetchone()
    return _practice_session_from_row(row) or {}


def get_practice_session(token: str, player_id: int | None = None, *, now: int | None = None,
                         active_only: bool = True) -> dict | None:
    token_hash = _practice_token_hash(token)
    clauses = ["token_hash=?"]
    params: list[object] = [token_hash]
    if player_id is not None:
        clauses.append("player_id=?")
        params.append(int(player_id))
    if active_only:
        clauses.append("status='active'")
        if now is not None:
            clauses.append("expires_at>? ")
            params.append(int(now))
    with connect() as con:
        row = con.execute(
            "SELECT * FROM practice_sessions WHERE " + " AND ".join(clauses) + " LIMIT 1", params,
        ).fetchone()
    return _practice_session_from_row(row)


def start_practice_session(token: str, player_id: int, *, now: int, expires_at: int,
                           preview: bool = False) -> dict | None:
    token_hash = _practice_token_hash(token)
    now_ms = time.time_ns() // 1_000_000
    preview_start = now_ms if preview else None
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        con.execute(
            "UPDATE practice_sessions SET started_at_ms=COALESCE(started_at_ms,?), "
            "preview_started_at_ms=CASE WHEN ? THEN COALESCE(preview_started_at_ms,?) "
            "ELSE preview_started_at_ms END, updated_at=?, expires_at=? "
            "WHERE token_hash=? AND player_id=? AND status='active' AND expires_at>?",
            (now_ms, int(preview), preview_start, int(now), int(expires_at), token_hash,
             int(player_id), int(now)),
        )
        row = con.execute(
            "SELECT * FROM practice_sessions WHERE token_hash=? AND player_id=? AND status='active'",
            (token_hash, int(player_id)),
        ).fetchone()
    return _practice_session_from_row(row)


def save_practice_session(token: str, player_id: int, *, now: int, expires_at: int,
                          ui_state: dict | None = None, fixed: int | None = None,
                          add_mistakes: int = 0, full: bool = False) -> dict | None:
    token_hash = _practice_token_hash(token)
    ui_json = (json.dumps(ui_state, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
               if isinstance(ui_state, dict) else None)
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute(
            "SELECT id, fixed, mistakes, full FROM practice_sessions "
            "WHERE token_hash=? AND player_id=? AND status='active' AND expires_at>?",
            (token_hash, int(player_id), int(now)),
        ).fetchone()
        if not row:
            return None
        next_fixed = max(int(row["fixed"] or 0), int(fixed or 0))
        con.execute(
            "UPDATE practice_sessions SET fixed=?, mistakes=mistakes+?, full=MAX(full,?), "
            "ui_state=COALESCE(?,ui_state), updated_at=?, expires_at=? WHERE id=?",
            (next_fixed, max(0, int(add_mistakes)), int(bool(full)), ui_json,
             int(now), int(expires_at), int(row["id"])),
        )
        updated = con.execute("SELECT * FROM practice_sessions WHERE id=?", (row["id"],)).fetchone()
    return _practice_session_from_row(updated)


def abandon_practice_session(token: str, player_id: int, *, now: int) -> bool:
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        cur = con.execute(
            "UPDATE practice_sessions SET status='abandoned', updated_at=? "
            "WHERE token_hash=? AND player_id=? AND status='active'",
            (int(now), _practice_token_hash(token), int(player_id)),
        )
        return bool(cur.rowcount)


def get_practice_result(session_id: int) -> dict | None:
    with connect() as con:
        row = con.execute("SELECT * FROM practice_results WHERE session_id=?", (int(session_id),)).fetchone()
    return dict(row) if row else None


def save_practice_ui_state(token: str, player_id: int, ui_state: dict, *, now: int,
                           expires_at: int) -> bool:
    encoded = json.dumps(ui_state, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        cur = con.execute(
            "UPDATE practice_sessions SET ui_state=?, updated_at=?, expires_at=? "
            "WHERE token_hash=? AND player_id=? AND status='active' AND expires_at>?",
            (encoded, int(now), int(expires_at), _practice_token_hash(token), int(player_id), int(now)),
        )
        return bool(cur.rowcount)


def complete_practice_session(token: str, player_id: int, *, score: int, win: bool,
                               outcome: str, mistakes: int, correct_units: int,
                               total_units: int, now: int) -> dict | None:
    """Record one attempt once; repeated finish requests return the same result."""
    token_hash = _practice_token_hash(token)
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        session = con.execute(
            "SELECT * FROM practice_sessions WHERE token_hash=? AND player_id=?",
            (token_hash, int(player_id)),
        ).fetchone()
        if not session:
            return None
        existing = con.execute(
            "SELECT * FROM practice_results WHERE session_id=?", (int(session["id"]),),
        ).fetchone()
        if existing:
            return dict(existing)
        if session["status"] != "active":
            return None
        cur = con.execute(
            """INSERT INTO practice_results
               (session_id, player_id, mode, lang, level, score, win, outcome, mistakes,
                correct_units, total_units, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (int(session["id"]), int(player_id), session["mode"], session["lang"],
             int(session["level"]), max(0, int(score)), int(bool(win)), str(outcome),
             max(0, int(mistakes)), max(0, int(correct_units)), max(1, int(total_units)), int(now)),
        )
        con.execute(
            "UPDATE practice_sessions SET status='completed', updated_at=? WHERE id=? AND status='active'",
            (int(now), int(session["id"])),
        )
        result = con.execute("SELECT * FROM practice_results WHERE id=?", (cur.lastrowid,)).fetchone()
    return dict(result) if result else None


def practice_profile(player_id: int) -> dict:
    """Practice totals and best-per-game records; never includes contest scores."""
    with connect() as con:
        total = con.execute(
            "SELECT COUNT(*) AS plays, COALESCE(SUM(score),0) AS score "
            "FROM practice_results WHERE player_id=?", (int(player_id),),
        ).fetchone()
        rows = con.execute(
            """SELECT mode, COUNT(*) AS plays, COALESCE(MAX(score),0) AS best_score,
                      COALESCE(SUM(CASE WHEN win=1 THEN 1 ELSE 0 END),0) AS wins,
                      COALESCE(MAX(CASE WHEN win=1 THEN score ELSE 0 END),0) AS best_win
               FROM practice_results WHERE player_id=? GROUP BY mode""",
            (int(player_id),),
        ).fetchall()
    return {
        "score": int(total["score"] or 0),
        "plays": int(total["plays"] or 0),
        "records": {str(row["mode"]): {
            "plays": int(row["plays"] or 0),
            "best_score": int(row["best_score"] or 0),
            "wins": int(row["wins"] or 0),
            "best_win": int(row["best_win"] or 0),
        } for row in rows},
    }


# ---------------- players ----------------
def create_player(name: str, recover_token: str, ip: str, *, student_id: str = "", phone: str = "",
                  first_name: str = "", last_name: str = "", username: str = "",
                  password_hash: str = "", major: str = "", education_level: str = "") -> int:
    with connect() as con:
        # Serialize the check and insert even on a legacy database where an
        # operator must first review unresolved normalized duplicates.
        con.execute("BEGIN IMMEDIATE")
        if username and con.execute(
            f"SELECT 1 FROM players WHERE {_username_sql_expression('username')}={_username_sql_expression('?')} LIMIT 1",
            (username,),
        ).fetchone():
            raise sqlite3.IntegrityError("duplicate username")
        sid = normalize_student_id_identity(student_id)
        if sid:
            student_expression = _student_id_sql_expression()
            student_valid = (f"length({student_expression}) BETWEEN 6 AND 15 AND "
                             f"{student_expression} NOT GLOB '*[^0-9]*'")
            if con.execute(
                f"SELECT 1 FROM players WHERE {student_expression}=? AND {student_valid} LIMIT 1",
                (sid,),
            ).fetchone():
                raise sqlite3.IntegrityError("duplicate student number")
        cur = con.execute(
            """INSERT INTO players (name, first_name, last_name, username, password_hash,
                                    student_id, major, education_level, phone, recover_token, created_at, ip)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (name, first_name, last_name, username, password_hash,
             student_id, major, education_level, phone, recover_token, int(time.time()), ip),
        )
        return int(cur.lastrowid)


def find_player_by_username(username: str):
    username_expression = _username_sql_expression("username")
    lookup_expression = _username_sql_expression("?")
    stored_trimmed = _identity_trim_sql_expression("username")
    lookup_trimmed = _identity_trim_sql_expression("?")
    with connect() as con:
        row = con.execute(
            f"""SELECT * FROM players
               WHERE {username_expression}={lookup_expression}
               ORDER BY CASE WHEN {stored_trimmed}={lookup_trimmed} THEN 0 ELSE 1 END, id ASC LIMIT 1""",
            (username, username),
        ).fetchone()
    return dict(row) if row else None


def major_stats():
    """چند نفر از هر رشته شرکت کرده‌اند + چند بازی."""
    with connect() as con:
        rows = con.execute("""
            SELECT COALESCE(NULLIF(major,''),'نامشخص') AS major,
                   COUNT(*) AS players,
                   (SELECT COUNT(*) FROM scores s JOIN players p2 ON p2.id=s.player_id
                     WHERE COALESCE(NULLIF(p2.major,''),'نامشخص') = COALESCE(NULLIF(p.major,''),'نامشخص')) AS plays
            FROM players p GROUP BY major ORDER BY players DESC
        """).fetchall()
    return [dict(r) for r in rows]


def find_player_by_sid(student_id: str):
    normalized = normalize_student_id_identity(student_id)
    if not normalized:
        return None
    expression = _student_id_sql_expression()
    valid = f"length({expression}) BETWEEN 6 AND 15 AND {expression} NOT GLOB '*[^0-9]*'"
    with connect() as con:
        row = con.execute(
            f"SELECT * FROM players WHERE {expression}=? AND {valid} ORDER BY id DESC LIMIT 1",
            (normalized,),
        ).fetchone()
    return dict(row) if row else None


def update_player(player_id: int, name: str, phone: str, recover_token: str,
                  major: str | None = None) -> None:
    with connect() as con:
        if major is None:
            con.execute("UPDATE players SET name=?, phone=?, recover_token=? WHERE id=?",
                        (name, phone, recover_token, player_id))
        else:
            con.execute("UPDATE players SET name=?, phone=?, major=?, recover_token=? WHERE id=?",
                        (name, phone, major, recover_token, player_id))


def set_password(player_id: int, password_hash: str) -> int | None:
    """Update credentials and advance the account auth version to revoke old tokens."""
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        cur = con.execute(
            "UPDATE players SET password_hash=?, auth_version=auth_version+1 WHERE id=?",
            (password_hash, player_id),
        )
        if not cur.rowcount:
            return None
        row = con.execute("SELECT auth_version FROM players WHERE id=?", (player_id,)).fetchone()
        return int(row["auth_version"]) if row else None


def get_player_by_token(recover_token: str):
    with connect() as con:
        row = con.execute("SELECT * FROM players WHERE recover_token=?", (recover_token,)).fetchone()
    return dict(row) if row else None


def get_player(player_id: int):
    with connect() as con:
        row = con.execute("SELECT * FROM players WHERE id=?", (player_id,)).fetchone()
    return dict(row) if row else None


# ---------------- rounds ----------------
def create_round(player_id: int, puzzle_key: str, puzzle_title: str, mode: str, lang: str,
                 level: int, lines: int, correct_order: str, seconds: int = 30, bonus: int = 2,
                 game_data: str = "{}", shields: int = 0, *, stage: int = 0,
                 stage_key: str = "", game_index: int = 1, games_total: int = 1) -> int:
    """Issue at most one unfinished round per player, even for simultaneous requests."""
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        existing = con.execute(
            "SELECT id FROM rounds WHERE player_id=? AND status IN ('issued','playing') "
            "ORDER BY id DESC LIMIT 1", (player_id,),
        ).fetchone()
        if existing:
            return int(existing["id"])
        cur = con.execute(
            "INSERT INTO rounds (player_id, puzzle_key, puzzle_title, mode, lang, level, lines, "
            "correct_order, game_data, seconds, bonus, shields, stage, stage_key, game_index, "
            "games_total, issued_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (player_id, puzzle_key, puzzle_title, mode, lang, level, lines, correct_order, game_data,
             seconds, bonus, max(0, int(shields)), int(stage), str(stage_key),
             max(1, int(game_index)), max(1, int(games_total)), int(time.time())),
        )
        return int(cur.lastrowid)


def active_round(player_id: int) -> dict | None:
    """Return the player's one resumable issued/playing round, if present."""
    with connect() as con:
        row = con.execute(
            "SELECT * FROM rounds WHERE player_id=? AND status IN ('issued','playing') "
            "ORDER BY id DESC LIMIT 1", (player_id,),
        ).fetchone()
    return dict(row) if row else None


def save_round_ui_state(round_id: int, ui_state: dict) -> bool:
    """Persist untrusted presentation state only; it never affects grading or score."""
    encoded = json.dumps(ui_state, ensure_ascii=False, separators=(",", ":"))
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        cur = con.execute(
            "UPDATE rounds SET ui_state=? WHERE id=? AND status IN ('issued','playing')",
            (encoded, round_id),
        )
        return bool(cur.rowcount)


def get_round(round_id: int):
    with connect() as con:
        row = con.execute("SELECT * FROM rounds WHERE id=?", (round_id,)).fetchone()
    return dict(row) if row else None


def start_round(round_id: int) -> dict | None:
    """Start the server clock once, when the player confirms the ready screen."""
    now = int(time.time())
    now_ms = time.time_ns() // 1_000_000
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        con.execute(
            "UPDATE rounds SET status='playing', seen_at=COALESCE(seen_at, ?), "
            "seen_at_ms=COALESCE(seen_at_ms, ?) WHERE id=? AND status IN ('issued','playing')",
            (now, now_ms, round_id),
        )
        row = con.execute("SELECT * FROM rounds WHERE id=?", (round_id,)).fetchone()
    return dict(row) if row else None


def record_round_progress(round_id: int, correct_units: int, *, add_mistake: int = 0,
                          grace_seconds: int = 3, enforce_shields: bool = False,
                          ui_state: dict | None = None, solved: bool = False) -> dict | None:
    """Persist verified progress, count mistakes, and enforce the issued shield budget."""
    now = int(time.time())
    now_ms = time.time_ns() // 1_000_000
    ui_json = (json.dumps(ui_state, ensure_ascii=False, separators=(",", ":"))
               if isinstance(ui_state, dict) else None)
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute(
            "SELECT fixed, mistakes, status, seen_at, seen_at_ms, solved_at_ms, lines, seconds, bonus, bonus_awarded, shields "
            "FROM rounds WHERE id=?", (round_id,),
        ).fetchone()
        if not row or row["status"] not in ("issued", "playing"):
            return None
        previous = max(0, int(row["fixed"] or 0))
        mistakes_before = max(0, int(row["mistakes"] or 0))
        shield_limit = max(0, int(row["shields"] or 0))
        if enforce_shields and mistakes_before > shield_limit:
            return {"expired": False, "exhausted": True, "fixed": previous,
                    "mistakes": mistakes_before, "bonus_awarded": int(row["bonus_awarded"] or 0),
                    "bonus_added": 0, "remaining": 0}

        started = int(row["seen_at"] or now)
        started_ms = int(row["seen_at_ms"] or (started * 1000 if row["seen_at"] else now_ms))
        solved_before_ms = row["solved_at_ms"]
        clock_at_ms = min(now_ms, int(solved_before_ms)) if solved_before_ms else now_ms
        elapsed_ms = max(0, clock_at_ms - started_ms)
        previous_bonus_count = max(0, int(row["bonus_awarded"] or 0))
        seconds = max(0, int(row["seconds"] or 0))
        bonus = max(0, int(row["bonus"] or 0))
        old_deadline_ms = antifraud.round_duration_seconds(seconds, bonus, previous_bonus_count) * 1000
        grace_ms = max(0, int(grace_seconds)) * 1000
        if elapsed_ms > old_deadline_ms + grace_ms:
            return {"expired": True, "exhausted": False, "fixed": previous,
                    "mistakes": mistakes_before, "bonus_awarded": previous_bonus_count,
                    "bonus_added": 0, "remaining": 0}

        best = max(previous, max(0, min(int(row["lines"] or 0), int(correct_units))))
        # A new bonus is earned only by progress received before the existing
        # deadline. A response accepted in network grace can still count as
        # progress, but cannot recursively extend its own grace window.
        bonus_added = int(
            best > previous
            and previous_bonus_count < max(1, int(row["lines"] or 1))
            and elapsed_ms <= old_deadline_ms
        )
        bonus_count = previous_bonus_count + bonus_added
        deadline_ms = antifraud.round_duration_seconds(seconds, bonus, bonus_count) * 1000
        mistakes = mistakes_before + max(0, int(add_mistake))
        exhausted = bool(enforce_shields and mistakes > shield_limit)
        solved_at_ms = solved_before_ms or (now_ms if solved and not exhausted else None)
        con.execute(
            "UPDATE rounds SET fixed=?, mistakes=?, bonus_awarded=?, status='playing', "
            "solved_at_ms=COALESCE(solved_at_ms, ?), ui_state=COALESCE(?,ui_state), "
            "seen_at=COALESCE(seen_at, ?), seen_at_ms=COALESCE(seen_at_ms, ?) WHERE id=?",
            (best, mistakes, bonus_count, solved_at_ms, ui_json, started, started_ms, round_id),
        )
        remaining_ms = max(0, deadline_ms - elapsed_ms)
        remaining_seconds = (remaining_ms + 999) // 1000
        return {"expired": False, "exhausted": exhausted, "fixed": best, "mistakes": mistakes,
                "bonus_awarded": bonus_count, "bonus_added": bonus_added,
                "remaining": remaining_seconds}


def update_round_progress(round_id: int, correct_units: int, add_mistake: int = 0) -> dict | None:
    """Compatibility wrapper for callers that do not need deadline metadata."""
    return record_round_progress(round_id, correct_units, add_mistake=add_mistake)


def record_legacy_click(round_id: int, index: int, *, grace_seconds: int = 5) -> dict | None:
    """Atomically verify and persist an old sort-round click with server timing/shields."""
    now = int(time.time())
    now_ms = time.time_ns() // 1_000_000
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute(
            "SELECT correct_order, fixed, clicks, mistakes, status, seen_at, seen_at_ms, solved_at_ms, "
            "lines, seconds, bonus, bonus_awarded, shields FROM rounds WHERE id=?",
            (round_id,),
        ).fetchone()
        if not row:
            return None
        if row["status"] not in ("issued", "playing"):
            return {"inactive": True}
        try:
            raw_order = json.loads(row["correct_order"] or "[]")
            if (not isinstance(raw_order, list)
                    or any(type(value) is not int for value in raw_order)):
                return {"invalid": True}
            order = raw_order
            n = len(order)
            if n < 1 or sorted(order) != list(range(n)):
                return {"invalid": True}
            click_index = int(index)
            if not 0 <= click_index < n:
                return {"invalid": True}
            fixed = max(0, min(n, int(row["fixed"] or 0)))
            mistakes_before = max(0, int(row["mistakes"] or 0))
            shields = max(0, int(row["shields"] or 0))
            previous_bonus = max(0, int(row["bonus_awarded"] or 0), fixed)
            seconds = max(0, int(row["seconds"] or 0))
            bonus = max(0, int(row["bonus"] or 0))
        except (TypeError, ValueError):
            return {"invalid": True}

        if fixed >= n:
            return {"inactive": True}
        started = int(row["seen_at"] or now)
        started_ms = int(row["seen_at_ms"] or (started * 1000 if row["seen_at"] else now_ms))
        elapsed_ms = max(0, now_ms - started_ms)
        old_deadline_ms = antifraud.round_duration_seconds(seconds, bonus, previous_bonus) * 1000
        if elapsed_ms > old_deadline_ms + max(0, int(grace_seconds)) * 1000:
            return {"expired": True, "fixed": fixed, "mistakes": mistakes_before}
        if mistakes_before > shields:
            return {"exhausted": True, "fixed": fixed, "mistakes": mistakes_before}

        inverse = [0] * n
        for display_index, original_index in enumerate(order):
            inverse[original_index] = display_index
        correct = click_index == inverse[fixed]
        if correct:
            next_fixed = fixed + 1
            bonus_added = int(next_fixed > previous_bonus and previous_bonus < n
                              and elapsed_ms <= old_deadline_ms)
            bonus_awarded = previous_bonus + bonus_added
            mistakes = mistakes_before
        else:
            next_fixed = 0
            bonus_added = 0
            bonus_awarded = previous_bonus
            mistakes = mistakes_before + 1
        exhausted = mistakes > shields
        try:
            clicks = json.loads(row["clicks"] or "[]")
            if not isinstance(clicks, list):
                clicks = []
        except (TypeError, ValueError):
            clicks = []
        clicks.append(click_index)
        clicks = clicks[-500:]
        deadline_ms = antifraud.round_duration_seconds(seconds, bonus, bonus_awarded) * 1000
        remaining_ms = max(0, deadline_ms - elapsed_ms)
        remaining = (remaining_ms + 999) // 1000
        solved_at_ms = now_ms if next_fixed >= n and not exhausted else None
        con.execute(
            "UPDATE rounds SET fixed=?, mistakes=?, clicks=?, bonus_awarded=?, status='playing', "
            "solved_at_ms=COALESCE(solved_at_ms, ?), seen_at=COALESCE(seen_at, ?), "
            "seen_at_ms=COALESCE(seen_at_ms, ?) WHERE id=?",
            (next_fixed, mistakes, json.dumps(clicks), bonus_awarded, solved_at_ms, started, started_ms, round_id),
        )
        return {"correct": correct, "fixed": next_fixed, "mistakes": mistakes,
                "total": n, "done": next_fixed == n, "exhausted": exhausted,
                "remaining": remaining, "bonus_added": bonus_added,
                "bonus_awarded": bonus_awarded}


def mark_round(round_id: int, **fields) -> None:
    if not fields:
        return
    cols = ", ".join(f"{k}=?" for k in fields)
    with connect() as con:
        con.execute(f"UPDATE rounds SET {cols} WHERE id=?", (*fields.values(), round_id))


# ---------------- scores ----------------
def add_score(*, enforce_shields: bool = False, **row) -> int:
    """Atomically close a round and insert its score, rechecking shield state."""
    row.setdefault("outcome", "win" if int(row.get("win") or 0) else "partial")
    keys = ",".join(row.keys())
    qs = ",".join("?" for _ in row)
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        round_row = con.execute(
            "SELECT player_id, stage_key, mode, status, mistakes, shields FROM rounds WHERE id=?",
            (row["round_id"],),
        ).fetchone()
        if not round_row or round_row["status"] not in ("issued", "playing"):
            return 0
        # A bad answer may race the final submit. The transaction makes the
        # persisted outcome depend on whichever verified request committed first.
        if enforce_shields and int(round_row["mistakes"] or 0) > max(0, int(round_row["shields"] or 0)):
            try:
                submitted_fixed, total = (int(part) for part in str(row.get("lines", "0/1")).split("/", 1))
            except (TypeError, ValueError):
                submitted_fixed, total = 0, 1
            total = max(1, total)
            fixed = min(max(0, submitted_fixed), total - 1)
            row["lines"] = f"{fixed}/{total}"
            row["score"] = fixed * 20
            row["win"] = 0
            if row.get("outcome") != "timeout":
                row["outcome"] = "loss"
        if round_row["stage_key"]:
            duplicate = con.execute("""
                SELECT 1 FROM scores s JOIN rounds r ON r.id=s.round_id
                WHERE r.player_id=? AND r.stage_key=? AND r.mode=? LIMIT 1
            """, (round_row["player_id"], round_row["stage_key"], round_row["mode"])).fetchone()
            if duplicate:
                con.execute("UPDATE rounds SET status='expired', finished_at=? WHERE id=?",
                            (int(time.time()), row["round_id"]))
                return 0
        claimed = con.execute(
            "UPDATE rounds SET status='done', finished_at=? WHERE id=? AND status IN ('issued','playing')",
            (int(time.time()), row["round_id"]),
        )
        if not claimed.rowcount:
            return 0
        cur = con.execute(f"INSERT INTO scores ({keys}) VALUES ({qs})", tuple(row.values()))
        return int(cur.lastrowid)


def round_result(round_id: int, player_id: int) -> dict | None:
    """Return a player's persisted result for one completed round, if present."""
    with connect() as con:
        row = con.execute(
            "SELECT s.score, s.win, s.outcome, s.lines AS score_lines, s.time_left, "
            "s.timed_out, r.mistakes, r.shields, r.game_data AS round_game_data, r.id AS round_id, "
            "r.mode, r.lang, r.level, r.stage, r.game_index, r.games_total "
            "FROM rounds r JOIN scores s ON s.round_id=r.id "
            "WHERE r.id=? AND r.player_id=? AND r.status='done' "
            "ORDER BY s.id DESC LIMIT 1",
            (int(round_id), int(player_id)),
        ).fetchone()
    return dict(row) if row else None


def _stage_score_rows(limit: int | None = None):
    """The single ranking source used by both the board and profile."""
    cfg = get_active()
    key = f"{int(cfg.get('stage') or 1)}:{int(cfg.get('start_at') or 0)}"
    games = cfg.get("games")
    if not isinstance(games, list) or not games:
        games = [cfg.get("mode") or "sort"]
    games = list(dict.fromkeys(str(mode) for mode in games if mode))
    if not games:
        games = [cfg.get("mode") or "sort"]
    marks = ",".join("?" for _ in games)
    limit_sql = " LIMIT ?" if limit is not None else ""
    params = (key, *games, key, int(limit)) if limit is not None else (key, *games, key)
    with connect() as con:
        rows = con.execute(f"""
            SELECT s.player_id, MAX(s.name) AS name, MAX(COALESCE(p.avatar,'')) AS avatar,
                   SUM(s.score) AS score, SUM(s.win) AS wins, COUNT(*) AS games_played,
                   MIN(s.id) AS first_id
            FROM scores s JOIN rounds r ON r.id=s.round_id
            LEFT JOIN players p ON p.id=s.player_id
            WHERE r.stage_key=? AND r.mode IN ({marks})
              AND s.id=(
                SELECT MIN(s2.id) FROM scores s2 JOIN rounds r2 ON r2.id=s2.round_id
                WHERE r2.stage_key=? AND r2.player_id=s.player_id AND r2.mode=r.mode
              )
            GROUP BY s.player_id
            ORDER BY score DESC, games_played DESC, first_id ASC{limit_sql}
        """, params).fetchall()
    return [dict(row) for row in rows], len(games)


def stage_scores():
    """جدول مجموعی مسابقه؛ امتیاز هر بازی تمام‌شده در مجموع حساب می‌شود."""
    rows, games_total = _stage_score_rows(20)
    return [{
        "name": row["name"],
        "avatar": str(row["avatar"] or ""),
        "score": int(row["score"] or 0),
        "win": int(row["wins"] or 0) == games_total,
        "lines": f"{int(row['games_played'])}/{games_total} بازی",
        "games_played": int(row["games_played"]), "games_total": games_total,
        "timeLeft": 0,
    } for row in rows]


def top_scores(limit: int = 20):
    with connect() as con:
        rows = con.execute(
            "SELECT name, mode, lang, level, lines, score, win, time_left AS timeLeft, created_at AS at "
            "FROM scores ORDER BY win DESC, score DESC, created_at ASC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


# ---------------- settings (مسابقهٔ فعال) ----------------
ACTIVE_DEFAULT = {
    "mode": COMPETITION_GAMES[0], "games": list(COMPETITION_GAMES), "lang": "js", "level": 2,
    "time": 30, "shields": 1, "bonus": 2, "stage": 1, "open": 0,
    "title": "مرحلهٔ ۱",
    "auto": 0, "start_at": 0, "end_at": 0,
}
MAX_STAGE_WINDOW_SECONDS = 30 * 24 * 60 * 60
MAX_STAGE_WINDOW_MINUTES = MAX_STAGE_WINDOW_SECONDS // 60


def _migrate_active_schedule(cfg: dict) -> dict:
    """Normalize legacy minute-based scheduled windows without changing saved epochs."""
    normalized = dict(cfg)
    try:
        automatic = int(normalized.get("auto") or 0) == 1
        start_at = int(normalized.get("start_at") or 0)
        end_at = int(normalized.get("end_at") or 0)
    except (TypeError, ValueError):
        return normalized
    if not automatic or start_at <= 0:
        return normalized

    if end_at <= start_at:
        raw_minutes = normalized.get("window_min", normalized.get("duration_minutes"))
        try:
            window_minutes = int(raw_minutes)
        except (TypeError, ValueError):
            window_minutes = 0
        if 1 <= window_minutes <= MAX_STAGE_WINDOW_MINUTES:
            normalized["end_at"] = start_at + window_minutes * 60
            end_at = normalized["end_at"]
    if end_at > start_at:
        normalized.pop("window_min", None)
        normalized.pop("duration_minutes", None)
    return normalized


def get_setting(key: str) -> str | None:
    with connect() as con:
        row = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else None


def set_setting(key: str, value: str) -> None:
    with connect() as con:
        con.execute(
            "INSERT INTO settings (key, value, updated_at) VALUES (?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (key, value, int(time.time())),
        )


def get_active() -> dict:
    import json as _json
    raw = get_setting("active")
    if not raw:
        return dict(ACTIVE_DEFAULT)
    try:
        cfg = dict(ACTIVE_DEFAULT)
        cfg.update(_json.loads(raw))
        return _migrate_active_schedule(cfg)
    except Exception:
        return dict(ACTIVE_DEFAULT)


def set_active(cfg: dict) -> dict:
    """Merge a stage update atomically so concurrent open/close/save calls do not lose fields."""
    import json as _json
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute("SELECT value FROM settings WHERE key='active'").fetchone()
        cur = dict(ACTIVE_DEFAULT)
        if row:
            try:
                saved = _json.loads(row["value"])
                if isinstance(saved, dict):
                    cur.update(saved)
            except (TypeError, ValueError):
                pass
        cur = _migrate_active_schedule(cur)
        cur.update({k: v for k, v in cfg.items() if v is not None})
        cur = _migrate_active_schedule(cur)
        con.execute(
            "INSERT INTO settings (key,value,updated_at) VALUES ('active',?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (_json.dumps(cur, ensure_ascii=False), int(time.time())),
        )
    return cur


def _configured_game_order(cfg: dict) -> list[str]:
    from src.puzzles import MODE_NAMES
    raw = cfg.get("games")
    if not isinstance(raw, list) or not raw:
        raw = [cfg.get("mode") or COMPETITION_GAMES[0]]
    games = list(dict.fromkeys(str(mode) for mode in raw if str(mode) in MODE_NAMES))
    return games or [COMPETITION_GAMES[0]]


def _stage_progress_counts(con: sqlite3.Connection, stage: int) -> dict[str, int]:
    stage = int(stage)
    results = int(con.execute(
        "SELECT COUNT(*) FROM scores WHERE COALESCE(stage,0)=?", (stage,),
    ).fetchone()[0])
    rounds = int(con.execute(
        "SELECT COUNT(*) FROM rounds WHERE COALESCE(stage,0)=?", (stage,),
    ).fetchone()[0])
    active_rounds = int(con.execute(
        "SELECT COUNT(*) FROM rounds WHERE COALESCE(stage,0)=? AND status IN ('issued','playing')", (stage,),
    ).fetchone()[0])
    return {"results": results, "rounds": rounds, "active_rounds": active_rounds}


def stage_progress_counts(stage: int) -> dict[str, int]:
    """Return result/round counts for the stage currently shown in the organizer UI."""
    with connect() as con:
        return _stage_progress_counts(con, stage)


def save_active_stage(cfg: dict, *, stage: int, games: list[str],
                      confirm_progress_change: bool = False) -> tuple[dict | None, str | None]:
    """Atomically save stage settings and gate result-affecting changes behind confirmation."""
    import json as _json
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute("SELECT value FROM settings WHERE key='active'").fetchone()
        current = dict(ACTIVE_DEFAULT)
        if row:
            try:
                saved = _json.loads(row["value"])
                if isinstance(saved, dict):
                    current.update(saved)
            except (TypeError, ValueError):
                pass
        current = _migrate_active_schedule(current)

        current_stage = max(1, int(current.get("stage") or 1))
        requested_stage = max(1, int(stage))
        if requested_stage != current_stage:
            if con.execute(
                "SELECT 1 FROM scores WHERE COALESCE(stage,0)=? "
                "UNION ALL SELECT 1 FROM rounds WHERE COALESCE(stage,0)=? LIMIT 1",
                (requested_stage, requested_stage),
            ).fetchone():
                return None, "این شمارهٔ مرحله قبلاً در نتایج یا دورهای ذخیره‌شده استفاده شده است؛ شمارهٔ یکتای دیگری انتخاب کن"
        elif requested_stage == current_stage:
            candidate = dict(current)
            candidate.update({key: value for key, value in cfg.items() if value is not None})
            candidate["games"] = list(games)
            if games:
                candidate["mode"] = games[0]
            result_affecting_change = (
                _configured_game_order(candidate) != _configured_game_order(current)
                or any(candidate.get(key) != current.get(key)
                       for key in ("lang", "level", "time", "shields", "bonus",
                                   "auto", "start_at", "end_at"))
            )
            if result_affecting_change:
                progress = _stage_progress_counts(con, current_stage)
                if progress["results"] and not confirm_progress_change:
                    return None, (
                        f"این مرحله {progress['results']} نتیجهٔ ثبت‌شده دارد و تنظیمات مؤثر بر نتیجه تغییر می‌کند؛ "
                        "برای تأیید آگاهانه دوباره ذخیره کن"
                    )

        current.update({key: value for key, value in cfg.items() if value is not None})
        con.execute(
            "INSERT INTO settings (key,value,updated_at) VALUES ('active',?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (_json.dumps(current, ensure_ascii=False), int(time.time())),
        )
    return current, None


# ---------------- ادمین (نسخهٔ ۶ — روی همان دیتابیس) ----------------
def audit(actor: str, action: str, detail: str = "") -> None:
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT, at INTEGER NOT NULL,
            actor TEXT NOT NULL DEFAULT 'system', action TEXT NOT NULL,
            detail TEXT NOT NULL DEFAULT '')""")
        con.execute("INSERT INTO audit(at,actor,action,detail) VALUES (?,?,?,?)",
                    (int(time.time()), actor, action, detail[:500]))


def recent_audit(limit: int = 50) -> list[dict]:
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT, at INTEGER NOT NULL,
            actor TEXT NOT NULL DEFAULT 'system', action TEXT NOT NULL,
            detail TEXT NOT NULL DEFAULT '')""")
        rows = con.execute("SELECT * FROM audit ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def add_feedback(*, player_id: int | None, sender_name: str, kind: str, message: str) -> int:
    with connect() as con:
        cur = con.execute(
            "INSERT INTO feedback(player_id,sender_name,kind,message,created_at) VALUES (?,?,?,?,?)",
            (player_id, sender_name, kind, message, int(time.time())),
        )
        return int(cur.lastrowid)


def count_feedback(status: str | None = None) -> int:
    with connect() as con:
        if status:
            row = con.execute("SELECT COUNT(*) FROM feedback WHERE status=?", (status,)).fetchone()
        else:
            row = con.execute("SELECT COUNT(*) FROM feedback").fetchone()
        return int(row[0])


def list_feedback(limit: int = 50, offset: int = 0, status: str | None = None) -> list[dict]:
    query = "SELECT id, player_id, sender_name, kind, message, status, created_at FROM feedback"
    args: tuple = ()
    if status:
        query += " WHERE status=?"
        args = (status,)
    query += " ORDER BY CASE status WHEN 'new' THEN 0 WHEN 'read' THEN 1 ELSE 2 END, created_at DESC LIMIT ? OFFSET ?"
    args += (max(1, min(100, int(limit))), max(0, int(offset)))
    with connect() as con:
        rows = con.execute(query, args).fetchall()
    return [dict(row) for row in rows]


def set_feedback_status(feedback_id: int, status: str) -> bool:
    with connect() as con:
        cur = con.execute("UPDATE feedback SET status=? WHERE id=?", (status, feedback_id))
        return bool(cur.rowcount)


def delete_feedback(feedback_id: int) -> bool:
    with connect() as con:
        cur = con.execute("DELETE FROM feedback WHERE id=?", (feedback_id,))
        return bool(cur.rowcount)


def get_settings() -> dict:
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at INTEGER NOT NULL)""")
        rows = con.execute("SELECT key,value FROM settings").fetchall()
    s = {r["key"]: r["value"] for r in rows}
    s.pop("admin_password_hash", None)
    s.setdefault("site_title", "PLAY THE GAME")
    old_subtitle = "انجمن علمی علوم کامپیوتر — دانشگاه ملایر"
    default_subtitle = "انجمن علمی علوم کامپیوتر دانشگاه ملایر"
    if s.get("site_subtitle") == old_subtitle:
        with connect() as con:
            con.execute(
                "UPDATE settings SET value=?, updated_at=? WHERE key='site_subtitle' AND value=?",
                (default_subtitle, int(time.time()), old_subtitle),
            )
        s["site_subtitle"] = default_subtitle
    s.setdefault("site_subtitle", default_subtitle)
    s.setdefault("registration_open", "1")
    s.setdefault("majors", json.dumps(MAJORS_DEFAULT, ensure_ascii=False))
    return s


MAJORS_DEFAULT = [
    "علوم کامپیوتر", "مهندسی کامپیوتر", "مهندسی نرم‌افزار",
    "مهندسی فناوری اطلاعات (IT)", "مهندسی برق", "مهندسی پزشکی",
    "ریاضیات و کاربردها", "آمار", "مهندسی مکانیک", "مهندسی عمران", "سایر رشته‌ها",
]


def set_blocked(pid: int, blocked: int) -> None:
    value = 1 if blocked else 0
    with connect() as con:
        cols = {r["name"] for r in con.execute("PRAGMA table_info(players)")}
        if "blocked" not in cols:
            con.execute("ALTER TABLE players ADD COLUMN blocked INTEGER NOT NULL DEFAULT 0")
        # A temporary block must not revive a copied session when the account is
        # later unblocked. Advance the account-wide token version on state change.
        con.execute(
            "UPDATE players SET auth_version=auth_version+CASE WHEN blocked<>? THEN 1 ELSE 0 END, blocked=? WHERE id=?",
            (value, value, pid),
        )


def release_student_id(pid: int) -> None:
    with connect() as con:
        con.execute("UPDATE players SET student_id='' WHERE id=?", (pid,))


def delete_player(pid: int) -> None:
    """Remove an account and its associated contest and practice records."""
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        con.execute("""DELETE FROM flags WHERE player_id=?
                        OR round_id IN (SELECT id FROM rounds WHERE player_id=?)
                        OR score_id IN (SELECT id FROM scores WHERE player_id=?)""", (pid, pid, pid))
        con.execute("DELETE FROM scores WHERE player_id=?", (pid,))
        con.execute("DELETE FROM rounds WHERE player_id=?", (pid,))
        con.execute("DELETE FROM practice_results WHERE player_id=?", (pid,))
        con.execute("DELETE FROM practice_sessions WHERE player_id=?", (pid,))
        con.execute("DELETE FROM player_rewards WHERE player_id=?", (pid,))
        con.execute("DELETE FROM feedback WHERE player_id=?", (pid,))
        con.execute("DELETE FROM players WHERE id=?", (pid,))


def delete_score(score_id: int) -> dict | None:
    """Remove one leaderboard result and its flags; preserve its completed round/attempt."""
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute("""SELECT s.id, s.player_id, s.round_id, COALESCE(p.name,s.name) AS name,
                   COALESCE(p.username,'') AS username,
                   COALESCE(NULLIF(p.student_id,''),s.student_id,'') AS student_id,
                   COALESCE(s.stage,0) AS stage, s.mode, s.score, s.created_at
            FROM scores s LEFT JOIN players p ON p.id=s.player_id WHERE s.id=?""",
            (score_id,)).fetchone()
        if not row:
            return None
        round_id = row["round_id"]
        con.execute("DELETE FROM flags WHERE score_id=? OR (? IS NOT NULL AND round_id=?)",
                    (score_id, round_id, round_id))
        con.execute("DELETE FROM scores WHERE id=?", (score_id,))
        # Keep the done round: removing its score must not reopen a one-attempt stage.
        return dict(row)


def update_score(score_id: int, score: int, win: int, outcome: str | None = None) -> dict | None:
    """Admin correction of ranking inputs; preserve the server's original client score."""
    outcome = outcome or ("win" if win else "partial")
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute("SELECT id, player_id, score, win, outcome FROM scores WHERE id=?", (score_id,)).fetchone()
        if not row:
            return None
        con.execute("UPDATE scores SET score=?, win=?, outcome=? WHERE id=?", (score, win, outcome, score_id))
        return {**dict(row), "new_score": score, "new_win": win, "new_outcome": outcome}


def add_player_reward(player_id: int, kind: str, title: str, message: str = "",
                      emoji: str = "gift", created_by: str = "admin", *,
                      reward_type: str = "other", value: str = "", status: str = "awarded",
                      delivery_status: str = "pending", award_stage: int | None = None,
                      award_rank: int | None = None, source: str = "manual") -> int | None:
    now = int(time.time())
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        if not con.execute("SELECT 1 FROM players WHERE id=?", (int(player_id),)).fetchone():
            return None
        cur = con.execute(
            """INSERT INTO player_rewards
               (player_id,kind,title,message,emoji,created_at,created_by,reward_type,value,status,
                delivery_status,delivered_at,updated_at,award_stage,award_rank,source)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (int(player_id), kind, title, message, emoji, now, created_by, reward_type, value,
             status, delivery_status, now if delivery_status == "delivered" else None,
             now, award_stage, award_rank, source),
        )
        return int(cur.lastrowid)


def bulk_add_player_rewards(player_ids: list[int], *, kind: str, reward_type: str,
                            title: str, value: str, message: str, emoji: str,
                            status: str, delivery_status: str, created_by: str = "admin",
                            award_stage: int | None = None, award_rank: int | None = None,
                            source: str = "bulk") -> list[int] | None:
    """Atomically grant one identical reward to a verified set of players."""
    ids = list(dict.fromkeys(int(pid) for pid in player_ids))
    if not ids or len(ids) > 250:
        return None
    now = int(time.time())
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        marks = ",".join("?" for _ in ids)
        present = {int(row[0]) for row in con.execute(
            f"SELECT id FROM players WHERE id IN ({marks})", ids,
        ).fetchall()}
        if present != set(ids):
            return None
        reward_ids = []
        for pid in ids:
            cur = con.execute(
                """INSERT INTO player_rewards
                   (player_id,kind,title,message,emoji,created_at,created_by,reward_type,value,status,
                    delivery_status,delivered_at,updated_at,award_stage,award_rank,source)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (pid, kind, title, message, emoji, now, created_by, reward_type, value, status,
                 delivery_status, now if delivery_status == "delivered" else None,
                 now, award_stage, award_rank, source),
            )
            reward_ids.append(int(cur.lastrowid))
        return reward_ids


def count_player_rewards(player_id: int) -> int:
    with connect() as con:
        row = con.execute("SELECT COUNT(*) FROM player_rewards WHERE player_id=?", (player_id,)).fetchone()
    return int(row[0]) if row else 0


_REWARD_SELECT = """SELECT pr.id, pr.player_id, COALESCE(p.name,'') AS player_name,
    COALESCE(p.username,'') AS username, pr.kind, pr.reward_type, pr.title, pr.value,
    pr.message, pr.emoji, pr.status, pr.delivery_status, pr.created_at, pr.delivered_at,
    pr.updated_at, pr.award_stage, pr.award_rank, pr.source
    FROM player_rewards pr LEFT JOIN players p ON p.id=pr.player_id"""


def list_player_rewards(player_id: int, limit: int = 100, offset: int = 0) -> list[dict]:
    with connect() as con:
        rows = con.execute(
            _REWARD_SELECT + " WHERE pr.player_id=? ORDER BY pr.created_at DESC, pr.id DESC LIMIT ? OFFSET ?",
            (int(player_id), max(1, min(100, int(limit))), max(0, int(offset))),
        ).fetchall()
    return [dict(row) for row in rows]


def _reward_filter(search: str = "", status: str | None = None,
                   delivery_status: str | None = None) -> tuple[str, tuple]:
    clauses = []
    args: list[object] = []
    if search:
        like = f"%{search[:100]}%"
        clauses.append("(pr.title LIKE ? OR p.name LIKE ? OR p.username LIKE ? OR pr.value LIKE ?)")
        args.extend((like, like, like, like))
    if status:
        clauses.append("pr.status=?")
        args.append(status)
    if delivery_status:
        clauses.append("pr.delivery_status=?")
        args.append(delivery_status)
    return (" WHERE " + " AND ".join(clauses) if clauses else "", tuple(args))


def list_rewards(search: str = "", status: str | None = None,
                 delivery_status: str | None = None, limit: int = 50,
                 offset: int = 0) -> list[dict]:
    where, args = _reward_filter(search, status, delivery_status)
    query = _REWARD_SELECT + where + " ORDER BY pr.created_at DESC,pr.id DESC LIMIT ? OFFSET ?"
    with connect() as con:
        rows = con.execute(query, (*args, max(1, min(100, int(limit))), max(0, int(offset)))).fetchall()
    return [dict(row) for row in rows]


def count_rewards(search: str = "", status: str | None = None,
                  delivery_status: str | None = None) -> int:
    where, args = _reward_filter(search, status, delivery_status)
    query = "SELECT COUNT(*) FROM player_rewards pr LEFT JOIN players p ON p.id=pr.player_id"
    with connect() as con:
        return int(con.execute(query + where, args).fetchone()[0])


def update_player_reward(reward_id: int, values: dict,
                         player_id: int | None = None) -> dict | None:
    allowed = {"kind", "reward_type", "title", "value", "message", "emoji",
               "status", "delivery_status", "award_stage", "award_rank", "source"}
    updates = {key: value for key, value in values.items() if key in allowed}
    if not updates:
        return None
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        query = "SELECT * FROM player_rewards WHERE id=?"
        args: tuple = (int(reward_id),)
        if player_id is not None:
            query += " AND player_id=?"
            args += (int(player_id),)
        row = con.execute(query, args).fetchone()
        if not row:
            return None
        merged = dict(row)
        merged.update(updates)
        now = int(time.time())
        delivered_at = merged.get("delivered_at")
        if merged.get("delivery_status") == "delivered":
            delivered_at = delivered_at or now
        else:
            delivered_at = None
        assignments = ",".join(f"{key}=?" for key in updates)
        parameters = [updates[key] for key in updates]
        con.execute(
            f"UPDATE player_rewards SET {assignments},delivered_at=?,updated_at=? WHERE id=?",
            (*parameters, delivered_at, now, int(reward_id)),
        )
        result = con.execute(
            _REWARD_SELECT + " WHERE pr.id=?", (int(reward_id),),
        ).fetchone()
    return dict(result) if result else None


def delete_player_reward(reward_id: int, player_id: int | None = None) -> dict | None:
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        query = "SELECT id, player_id, title FROM player_rewards WHERE id=?"
        args: tuple = (int(reward_id),)
        if player_id is not None:
            query += " AND player_id=?"
            args += (int(player_id),)
        row = con.execute(query, args).fetchone()
        if not row:
            return None
        con.execute("DELETE FROM player_rewards WHERE id=?", (int(reward_id),))
        return dict(row)


def stage_rankings(stage: int, limit: int = 10) -> list[dict]:
    """Aggregate one best/first result per player and game for a stage ranking."""
    with connect() as con:
        rows = con.execute("""WITH per_game AS (
            SELECT s.id, s.player_id, s.name, s.score, s.win, s.created_at, s.mode,
                   ROW_NUMBER() OVER (PARTITION BY s.player_id,s.mode ORDER BY s.id ASC) AS n
            FROM scores s
            WHERE COALESCE(s.stage,0)=? AND s.player_id IS NOT NULL
        )
        SELECT player_id, MAX(name) AS name, SUM(score) AS score, SUM(win) AS wins,
               COUNT(*) AS games_played, MIN(created_at) AS first_at
        FROM per_game WHERE n=1
        GROUP BY player_id
        ORDER BY score DESC,games_played DESC,first_at ASC,player_id ASC LIMIT ?""",
            (int(stage), max(1, min(10, int(limit))))).fetchall()
    return [dict(row) for row in rows]


def stage_number_exists(stage: int) -> bool:
    with connect() as con:
        row = con.execute("""SELECT 1 FROM scores WHERE COALESCE(stage,0)=?
            UNION ALL SELECT 1 FROM rounds WHERE COALESCE(stage,0)=? LIMIT 1""",
            (int(stage), int(stage))).fetchone()
    return bool(row)


def _score_filter(stage: int | None = None, flagged: bool | None = None,
                  search: str = "") -> tuple[str, tuple]:
    clauses = []
    args: list = []
    if stage is not None:
        clauses.append("COALESCE(s.stage,0)=?")
        args.append(int(stage))
    has_flag = (
        "EXISTS (SELECT 1 FROM flags f WHERE f.score_id=s.id "
        "OR (f.score_id IS NULL AND f.round_id=s.round_id))"
    )
    if flagged is True:
        clauses.append(has_flag)
    elif flagged is False:
        clauses.append("NOT " + has_flag)
    if search:
        term = str(search)[:100]
        clauses.append("""(ptg_player_search(?, s.name, s.student_id) OR EXISTS (
            SELECT 1 FROM players sp WHERE sp.id=s.player_id AND ptg_player_search(
                ?, sp.name, sp.first_name, sp.last_name, sp.username, sp.student_id, sp.major
            )
        ))""")
        args.extend((term, term))
    return (" WHERE " + " AND ".join(clauses) if clauses else "", tuple(args))


def score_review_context(score_id: int) -> dict | None:
    """Current player identity plus immutable result facts for review/audit."""
    with connect() as con:
        row = con.execute("""SELECT s.id, s.player_id, COALESCE(p.name,s.name) AS name,
                   COALESCE(p.username,'') AS username,
                   COALESCE(NULLIF(p.student_id,''),s.student_id,'') AS student_id,
                   COALESCE(s.stage,0) AS stage, s.mode, s.score, s.created_at
            FROM scores s LEFT JOIN players p ON p.id=s.player_id WHERE s.id=?""",
            (int(score_id),)).fetchone()
    return dict(row) if row else None


def all_scores(limit: int | None = 200, offset: int = 0, *, stage: int | None = None,
               flagged: bool | None = None, search: str = "") -> list[dict]:
    """Admin results with optional stage/flag/name filters; limit=None exports all rows."""
    where, filter_args = _score_filter(stage, flagged, search)
    query = """SELECT s.id, s.player_id, s.name,
                   COALESCE(p.name,s.name) AS player_name,
                   COALESCE(p.username,'') AS username,
                   COALESCE(NULLIF(p.student_id,''),s.student_id,'') AS student_id,
                   COALESCE(p.major,s.major,'') AS major,
                   COALESCE(p.blocked,0) AS player_blocked,
                   COALESCE(s.stage,0) AS stage, s.mode, s.lang, s.level, s.lines,
                   s.score, s.win, s.outcome, s.time_left, s.duration_ms,
                   COALESCE((SELECT GROUP_CONCAT(f.reason, ' · ') FROM flags f
                             WHERE f.score_id=s.id OR (f.score_id IS NULL AND f.round_id=s.round_id)), '') AS flag,
                   s.created_at
            FROM scores s LEFT JOIN players p ON p.id = s.player_id""" + where + " " \
            "ORDER BY s.win DESC, s.score DESC, s.created_at ASC, s.id ASC"
    args = filter_args
    if limit is not None:
        query += " LIMIT ? OFFSET ?"
        args += (max(1, min(500, int(limit))), max(0, int(offset)))
    with connect() as con:
        rows = con.execute(query, args).fetchall()
    return [dict(r) for r in rows]


def count_scores(stage: int | None = None, flagged: bool | None = None,
                 search: str = "") -> int:
    where, args = _score_filter(stage, flagged, search)
    with connect() as con:
        return int(con.execute("SELECT COUNT(*) FROM scores s" + where, args).fetchone()[0])


def count_score_players() -> int:
    with connect() as con:
        return int(con.execute("SELECT COUNT(DISTINCT player_id) FROM scores WHERE player_id IS NOT NULL").fetchone()[0])


def score_stages() -> list[int]:
    with connect() as con:
        rows = con.execute("SELECT DISTINCT COALESCE(stage,0) AS stage FROM scores ORDER BY stage DESC").fetchall()
    return [int(row["stage"]) for row in rows]


def list_players(search: str = "", limit: int = 50, offset: int = 0):
    """برای ادمین: یک صفحه از شرکت‌کننده‌ها + بهترین امتیازشان."""
    q = """SELECT p.id, p.name, p.username, p.student_id, p.major, p.education_level, p.phone, p.created_at,
                  COALESCE(p.blocked,0) AS blocked,
                  COALESCE(MAX(s.score), 0) AS best,
                  COUNT(s.id) AS plays,
                  (SELECT COUNT(*) FROM player_rewards pr WHERE pr.player_id=p.id) AS rewards
           FROM players p LEFT JOIN scores s ON s.player_id = p.id"""
    args: tuple = ()
    if search:
        q += " WHERE ptg_player_search(?, p.name, p.first_name, p.last_name, p.username, p.student_id, p.phone, p.major, p.education_level)"
        args = (str(search)[:100],)
    q += " GROUP BY p.id ORDER BY p.id DESC LIMIT ? OFFSET ?"
    args += (max(1, min(200, int(limit))), max(0, int(offset)))
    with connect() as con:
        rows = con.execute(q, args).fetchall()
    return [dict(r) for r in rows]


def count_players(search: str = "") -> int:
    q = "SELECT COUNT(*) FROM players p"
    args: tuple = ()
    if search:
        q += " WHERE ptg_player_search(?, p.name, p.first_name, p.last_name, p.username, p.student_id, p.phone, p.major, p.education_level)"
        args = (str(search)[:100],)
    with connect() as con:
        return int(con.execute(q, args).fetchone()[0])


def list_players_all():
    """برای ادمین: هر شرکت‌کننده + بهترین امتیازش."""
    with connect() as con:
        rows = con.execute("""
            SELECT p.id, p.name, p.username, p.student_id, p.major, p.education_level, p.phone, p.created_at,
                   COALESCE(MAX(s.score), 0) AS best,
                   COUNT(s.id) AS plays
            FROM players p LEFT JOIN scores s ON s.player_id = p.id
            GROUP BY p.id ORDER BY p.id DESC
        """).fetchall()
    return [dict(r) for r in rows]


def export_csv() -> str:
    import csv, io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["name", "username", "student_id", "major", "phone", "mode", "lang", "level", "lines", "score", "win", "outcome", "created_at"])
    with connect() as con:
        rows = con.execute("""
            SELECT p.name, p.username, p.student_id, p.major, p.phone, s.mode, s.lang, s.level, s.lines, s.score, s.win, s.outcome, s.created_at
            FROM scores s LEFT JOIN players p ON p.id = s.player_id
            ORDER BY s.win DESC, s.score DESC
        """).fetchall()
    for r in rows:
        w.writerow([r["name"], r["username"], r["student_id"], r["major"], r["phone"], r["mode"], r["lang"], r["level"],
                    r["lines"], r["score"], r["win"], r["outcome"], time.strftime("%Y-%m-%d %H:%M", time.localtime(r["created_at"] or 0))])
    return buf.getvalue()


def delete_all_scores(stage: int | None = None) -> int:
    """Reset contest results atomically while preserving accounts and settings.

    A reset removes scores and completed rounds in the requested scope. Active
    rounds are left untouched so the organizer cannot interrupt play.
    """
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        if stage is None:
            n = int(con.execute("SELECT COUNT(*) FROM scores").fetchone()[0])
            con.execute("""DELETE FROM flags
                WHERE score_id IN (SELECT id FROM scores)
                   OR round_id IN (SELECT id FROM rounds WHERE status NOT IN ('issued','playing'))""")
            con.execute("DELETE FROM scores")
            con.execute("DELETE FROM rounds WHERE status NOT IN ('issued','playing')")
            return n

        n = int(con.execute(
            "SELECT COUNT(*) FROM scores WHERE COALESCE(stage,0)=?", (int(stage),),
        ).fetchone()[0])
        con.execute("""DELETE FROM flags
            WHERE score_id IN (SELECT id FROM scores WHERE COALESCE(stage,0)=?)
               OR round_id IN (SELECT id FROM rounds
                               WHERE COALESCE(stage,0)=? AND status NOT IN ('issued','playing'))""",
            (int(stage), int(stage)))
        con.execute("DELETE FROM scores WHERE COALESCE(stage,0)=?", (int(stage),))
        con.execute("DELETE FROM rounds WHERE COALESCE(stage,0)=? AND status NOT IN ('issued','playing')",
                    (int(stage),))
    return n


def delete_all_participant_data() -> dict[str, int] | None:
    """Clear participant accounts and all associated site data atomically.

    Return None while a contest is open. Site/admin settings and the admin audit
    log intentionally remain untouched.
    """
    tables = ("players", "scores", "rounds", "practice_sessions", "practice_results",
              "flags", "player_rewards", "feedback")
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        active_row = con.execute("SELECT value FROM settings WHERE key='active'").fetchone()
        cfg = dict(ACTIVE_DEFAULT)
        if active_row:
            try:
                stored = json.loads(active_row["value"])
                if isinstance(stored, dict):
                    cfg.update(stored)
            except (TypeError, ValueError):
                pass
        if _active_is_open(cfg):
            return None

        counts = {
            table: int(con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
            for table in tables
        }
        # No FK cascades are assumed: older databases may not declare these
        # relationships, so remove dependent records explicitly in one transaction.
        for table in ("flags", "scores", "rounds", "practice_results", "practice_sessions",
                      "player_rewards", "feedback", "players"):
            con.execute(f"DELETE FROM {table}")
    return counts


# ---------------- flags ----------------
def add_flag(reason: str, detail: str = "", round_id: int | None = None,
             player_id: int | None = None, score_id: int | None = None) -> int | None:
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        if score_id is not None:
            score = con.execute("SELECT round_id, player_id FROM scores WHERE id=?", (score_id,)).fetchone()
            if not score:
                return None
            if round_id is None:
                round_id = score["round_id"]
            if player_id is None:
                player_id = score["player_id"]
        cur = con.execute(
            "INSERT INTO flags (round_id, player_id, reason, detail, score_id, created_at) VALUES (?,?,?,?,?,?)",
            (round_id, player_id, str(reason)[:120], str(detail)[:300], score_id, int(time.time())),
        )
        return int(cur.lastrowid)


def delete_score_flags(score_id: int) -> int | None:
    with connect() as con:
        if not con.execute("SELECT 1 FROM scores WHERE id=?", (score_id,)).fetchone():
            return None
        cur = con.execute(
            "DELETE FROM flags WHERE score_id=? OR round_id=(SELECT round_id FROM scores WHERE id=?)",
            (score_id, score_id),
        )
        return int(cur.rowcount)


def flag_count() -> int:
    with connect() as con:
        return int(con.execute("SELECT COUNT(*) FROM flags").fetchone()[0])


# ---------------- پروفایل و افتخارات ----------------
def update_profile(pid: int, *, first_name=None, last_name=None, phone=None,
                   student_id=None, major=None, education_level=None, avatar=None, bio=None, theme=None) -> None:
    """تکمیل/ویرایش پروفایل. فقط فیلدهای داده‌شده تغییر می‌کنند."""
    fields, vals = [], []
    if first_name is not None or last_name is not None:
        row = get_player(pid) or {}
        fn = first_name if first_name is not None else row.get("first_name", "")
        ln = last_name if last_name is not None else row.get("last_name", "")
        fields += ["first_name=?", "last_name=?", "name=?"]
        vals += [fn, ln, (f"{fn} {ln}".strip() or row.get("name", ""))]
    for col, val in (("phone", phone), ("student_id", student_id), ("major", major),
                     ("education_level", education_level), ("avatar", avatar),
                     ("bio", bio), ("theme", theme)):
        if val is not None:
            fields.append(f"{col}=?")
            vals.append(val)
    if not fields:
        return
    vals.append(pid)
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        normalized_sid = normalize_student_id_identity(student_id) if student_id is not None else ""
        if normalized_sid:
            expression = _student_id_sql_expression()
            valid = f"length({expression}) BETWEEN 6 AND 15 AND {expression} NOT GLOB '*[^0-9]*'"
            duplicate = con.execute(
                f"SELECT 1 FROM players WHERE id<>? AND {expression}=? AND {valid} LIMIT 1",
                (int(pid), normalized_sid),
            ).fetchone()
            if duplicate:
                raise sqlite3.IntegrityError("duplicate student number")
        con.execute(f"UPDATE players SET {', '.join(fields)} WHERE id=?", tuple(vals))


def stage_attempt_done(pid: int, stage_key: str, mode: str | None = None) -> bool:
    """آیا بازیکن بازی مشخصی را در این مسابقه تمام کرده است؟"""
    if not stage_key:
        return False
    with connect() as con:
        if mode is None:
            row = con.execute(
                "SELECT 1 FROM rounds WHERE player_id=? AND stage_key=? AND status='done' LIMIT 1",
                (pid, stage_key),
            ).fetchone()
        else:
            row = con.execute(
                "SELECT 1 FROM rounds WHERE player_id=? AND stage_key=? AND mode=? AND status='done' LIMIT 1",
                (pid, stage_key, mode),
            ).fetchone()
    return bool(row)


def release_open_rounds(pid: int, stage_key: str, mode: str | None = None) -> None:
    """دور نیمه‌کارهٔ همان بازی را با شروع دوباره منقضی می‌کند."""
    if not stage_key:
        return
    with connect() as con:
        if mode is None:
            con.execute(
                "UPDATE rounds SET status='expired', finished_at=? "
                "WHERE player_id=? AND stage_key=? AND status IN ('issued','playing')",
                (int(time.time()), pid, stage_key),
            )
        else:
            con.execute(
                "UPDATE rounds SET status='expired', finished_at=? "
                "WHERE player_id=? AND stage_key=? AND mode=? AND status IN ('issued','playing')",
                (int(time.time()), pid, stage_key, mode),
            )


def stage_result(pid: int, stage_key: str, mode: str | None = None) -> dict | None:
    """نتیجهٔ بازی تمام‌شده در مسابقه؛ با mode می‌توان یک بازی را بررسی کرد."""
    if not stage_key:
        return None
    with connect() as con:
        if mode is None:
            row = con.execute(
                "SELECT r.id, r.mode, s.score, s.win FROM rounds r "
                "LEFT JOIN scores s ON s.round_id=r.id "
                "WHERE r.player_id=? AND r.stage_key=? AND r.status='done' "
                "ORDER BY COALESCE(s.score,0) DESC LIMIT 1", (pid, stage_key),
            ).fetchone()
        else:
            row = con.execute(
                "SELECT r.id, r.mode, s.score, s.win FROM rounds r "
                "LEFT JOIN scores s ON s.round_id=r.id "
                "WHERE r.player_id=? AND r.stage_key=? AND r.mode=? AND r.status='done' "
                "ORDER BY COALESCE(s.score,0) DESC LIMIT 1", (pid, stage_key, mode),
            ).fetchone()
    return dict(row) if row else None


def stage_progress(pid: int, stage_key: str, games: list[str]) -> list[dict]:
    """وضعیت قطعی هر بازی؛ نتیجه‌ها مستقل ذخیره شده و با بستن صفحه پاک نمی‌شوند."""
    out = []
    with connect() as con:
        for mode in games:
            row = con.execute("""
                SELECT r.id, s.score, s.win, s.lines, s.created_at
                FROM rounds r LEFT JOIN scores s ON s.round_id=r.id
                WHERE r.player_id=? AND r.stage_key=? AND r.mode=? AND r.status='done'
                ORDER BY r.id LIMIT 1
            """, (pid, stage_key, mode)).fetchone()
            out.append({
                "mode": mode, "played": bool(row),
                "score": int(row["score"] or 0) if row else 0,
                "win": bool(row["win"]) if row else False,
                "lines": row["lines"] if row else "",
                "saved": bool(row and row["score"] is not None),
            })
    return out


def player_badges(pid: int) -> dict:
    """Profile stats plus all-time speed and precision podiums, ranked per game."""
    with connect() as con:
        rows = con.execute(
            """SELECT mode,
                      COUNT(*)                                   AS plays,
                      SUM(CASE WHEN win=1 THEN 1 ELSE 0 END)     AS wins,
                      MAX(CASE WHEN win=1 THEN score END)        AS best_win,
                      MAX(score)                                 AS best_score
               FROM scores s WHERE player_id=? AND NOT EXISTS (
                   SELECT 1 FROM flags f WHERE f.score_id=s.id
                     OR (s.round_id IS NOT NULL AND f.round_id=s.round_id)
               ) GROUP BY mode""",
            (pid,),
        ).fetchall()
        precision_rows = con.execute(
            """SELECT s.mode, MIN(COALESCE(r.mistakes,0)) AS fewest_mistakes
               FROM scores s LEFT JOIN rounds r ON r.id=s.round_id
               WHERE s.player_id=? AND s.win=1 AND s.duration_ms IS NOT NULL AND s.duration_ms>=0
                 AND NOT EXISTS (SELECT 1 FROM flags f
                                 WHERE f.score_id=s.id OR (s.round_id IS NOT NULL AND f.round_id=s.round_id))
               GROUP BY s.mode""",
            (pid,),
        ).fetchall()
        podium_rows = con.execute(
            """WITH eligible AS (
                   SELECT s.id, s.player_id, s.mode, s.duration_ms,
                          COALESCE(r.mistakes,0) AS mistakes, s.score, s.created_at
                   FROM scores s LEFT JOIN rounds r ON r.id=s.round_id
                   WHERE s.player_id IS NOT NULL AND s.win=1
                     AND s.duration_ms IS NOT NULL AND s.duration_ms>=0
                     AND NOT EXISTS (SELECT 1 FROM flags f
                                     WHERE f.score_id=s.id OR (s.round_id IS NOT NULL AND f.round_id=s.round_id))
               ), speed_candidates AS (
                   SELECT *, ROW_NUMBER() OVER (
                       PARTITION BY mode, player_id
                       ORDER BY duration_ms ASC, mistakes ASC, score DESC, created_at ASC, id ASC
                   ) AS attempt_rank FROM eligible
               ), speed_best AS (
                   SELECT * FROM speed_candidates WHERE attempt_rank=1
               ), speed_ranked AS (
                   SELECT *, ROW_NUMBER() OVER (
                       PARTITION BY mode
                       ORDER BY duration_ms ASC, mistakes ASC, score DESC, created_at ASC, player_id ASC
                   ) AS place FROM speed_best
               ), accuracy_candidates AS (
                   SELECT *, ROW_NUMBER() OVER (
                       PARTITION BY mode, player_id
                       ORDER BY mistakes ASC, duration_ms ASC, score DESC, created_at ASC, id ASC
                   ) AS attempt_rank FROM eligible
               ), accuracy_best AS (
                   SELECT * FROM accuracy_candidates WHERE attempt_rank=1
               ), accuracy_ranked AS (
                   SELECT *, ROW_NUMBER() OVER (
                       PARTITION BY mode
                       ORDER BY mistakes ASC, duration_ms ASC, score DESC, created_at ASC, player_id ASC
                   ) AS place FROM accuracy_best
               ), awards AS (
                   SELECT mode, player_id, 'speed' AS kind, place, duration_ms AS metric
                   FROM speed_ranked WHERE place<=3
                   UNION ALL
                   SELECT mode, player_id, 'precision' AS kind, place, mistakes AS metric
                   FROM accuracy_ranked WHERE place<=3
               )
               SELECT mode, kind, place, metric FROM awards
               WHERE player_id=? ORDER BY mode, kind, place""",
            (pid,),
        ).fetchall()

    out = {}
    for r in rows:
        out[r["mode"]] = {
            "plays": int(r["plays"] or 0),
            "wins": int(r["wins"] or 0),
            "best_win": int(r["best_win"] or 0),
            "best_score": int(r["best_score"] or 0),
            "speed_rank": None,
            "fastest_ms": None,
            "precision_rank": None,
            "fewest_mistakes": None,
            "flawless": False,
        }
    for r in precision_rows:
        data = out.setdefault(r["mode"], {
            "plays": 0, "wins": 0, "best_win": 0, "best_score": 0,
            "speed_rank": None, "fastest_ms": None, "precision_rank": None,
            "fewest_mistakes": None, "flawless": False,
        })
        data["fewest_mistakes"] = int(r["fewest_mistakes"] or 0)
        data["flawless"] = data["fewest_mistakes"] == 0
    for r in podium_rows:
        data = out.setdefault(r["mode"], {
            "plays": 0, "wins": 0, "best_win": 0, "best_score": 0,
            "speed_rank": None, "fastest_ms": None, "precision_rank": None,
            "fewest_mistakes": None, "flawless": False,
        })
        if r["kind"] == "speed":
            data["speed_rank"] = int(r["place"])
            data["fastest_ms"] = int(r["metric"])
        else:
            data["precision_rank"] = int(r["place"])
            data["fewest_mistakes"] = int(r["metric"])
            data["flawless"] = int(r["metric"]) == 0
    return out


def player_profile(pid: int) -> dict | None:
    """همهٔ چیزی که پنل کاربر لازم دارد — بدون هیچ فیلد حساس."""
    row = get_player(pid)
    if not row:
        return None
    # Only victories earn per-game profile badges. Losses and unplayed modes stay hidden.
    badges = {
        mode: data for mode, data in player_badges(pid).items()
        if int(data.get("wins") or 0) > 0
    }
    rewards = list_player_rewards(pid)
    with connect() as con:
        agg = con.execute(
            "SELECT COUNT(*) AS plays, COALESCE(MAX(score),0) AS best, "
            "COALESCE(SUM(CASE WHEN win=1 THEN 1 ELSE 0 END),0) AS wins "
            "FROM scores WHERE player_id=?",
            (pid,),
        ).fetchone()
    stage_rows, _stage_games = _stage_score_rows()
    rank_value = next(
        (index for index, stage_row in enumerate(stage_rows, start=1)
         if stage_row.get("player_id") is not None and int(stage_row["player_id"]) == int(pid)),
        None,
    )
    ranked_players = len(stage_rows)
    practice = practice_profile(pid)
    return {
        "id": row["id"],
        "name": row.get("name", ""),
        "first_name": row.get("first_name", ""),
        "last_name": row.get("last_name", ""),
        "username": row.get("username", ""),
        "student_id": row.get("student_id", ""),
        "major": row.get("major", ""),
        "education_level": row.get("education_level", ""),
        "phone": row.get("phone", ""),
        "avatar": row.get("avatar", ""),
        "bio": row.get("bio", ""),
        "theme": row.get("theme", "brand"),
        "created_at": row.get("created_at", 0),
        "plays": int(agg["plays"] or 0),
        "wins": int(agg["wins"] or 0),
        "best": int(agg["best"] or 0),
        "rank": rank_value,
        "ranked_players": ranked_players,
        "better_than": max(0, ranked_players - rank_value) if rank_value is not None else 0,
        "practice": practice,
        "badges": badges,
        "rewards": rewards,
    }
