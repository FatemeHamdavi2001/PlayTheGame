# -*- coding: utf-8 -*-
"""
مدیریت رمز ادمین — رفع باگ «رمز اشتباهه» در نسخهٔ قبلی.

مشکل قبلی:
  اگر ADMIN_PASSWORD روی سیستم ست نشده بود، هیچ راهی برای ورود به پنل نبود
  و پیام «رمز اشتباه است» نمایش داده می‌شد — بن‌بست کامل.

راه‌حل:
  ۱) رمز ادمین فقط در دیتابیس ذخیره می‌شود (هش PBKDF2)
  ۲) اگر هیچ رمزی در دیتابیس نبود، خودکار با ADMIN_PASSWORD ساخته می‌شود
  ۳) اگر هیچ رمزی نبود → یک رمز تصادفی ساخته می‌شود، یک‌بار در لاگ چاپ و در
     DATA_DIR/admin-password.txt با دسترسی محدود ذخیره می‌شود.
  ۴) اگر رمز را فراموش کردی: python reset-admin-password.py یا ADMIN_PASSWORD را در محیط استقرار تنظیم کن
"""
from __future__ import annotations

import os
import secrets
from pathlib import Path


# نسخهٔ طرح رمز ادمین. اگر دیتابیسی از نسخهٔ قدیمی (v6) باقی مانده باشد،
# رمزش با سیستم جدید نمی‌خواند و کاربر «رمز اشتباهه» می‌گیرد — پس یک بار ریست می‌شود.
PW_SCHEMA_KEY = "admin_pw_schema"
PW_SCHEMA_VERSION = "2"

_ALPHABET = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def generated_password(length: int = 14) -> str:
    """رمز تصادفی خوانا (بدون کاراکترهای گیج‌کننده)."""
    return "".join(secrets.choice(_ALPHABET) for _ in range(length))


def save_password_file(directory: str | Path, password: str) -> Path:
    """Save a one-time credential beside the persistent database, readable only by its owner."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "admin-password.txt"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        if hasattr(os, "fchmod"):
            os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            fd = -1
            handle.write(password + "\n")
            handle.flush()
            os.fsync(handle.fileno())
    finally:
        if fd >= 0:
            os.close(fd)
    return path


def _generated_warn(password: str, password_file: Path | None) -> str:
    if password_file:
        file_note = f"   رمز موقت به‌صورت خصوصی در فایل {password_file} هم ذخیره شد.\n"
        cleanup_note = "   پس از تغییر رمز در پنل، فایل موقت به‌طور خودکار حذف می‌شود."
    else:
        file_note = "   ذخیرهٔ فایل رمز ناموفق بود؛ رمز را از همین لاگ یادداشت کن.\n"
        cleanup_note = "   همین حالا بعد از ورود، رمز را از پنل تغییر بده."
    return (
        f"🔐 رمز ادمین ساخته شد: {password}\n"
        + file_note
        + cleanup_note
    )


def bootstrap_admin_password(con, hash_password, password_directory: str | Path | None = None) -> tuple[str, str]:
    """رمز ادمین را تضمین می‌کند. برمی‌گرداند (منبع، هشدار).

    منبع: "env" | "db" | "generated"
      • ADMIN_PASSWORD ست شده باشد → همان در هر بوت اعمال می‌شود (منبع حقیقت).
      • وگرنه اگر رمزی در دیتابیس باشد → دست نمی‌خورد.
      • وگرنه یک رمز تصادفی ساخته، در لاگ چاپ و به‌صورت خصوصی در فایل admin-password.txt ذخیره می‌شود.
    """
    env_pw = (os.environ.get("ADMIN_PASSWORD") or "").strip()
    row = con.execute("SELECT value FROM settings WHERE key='admin_password_hash'").fetchone()
    ver = con.execute("SELECT value FROM settings WHERE key=?", (PW_SCHEMA_KEY,)).fetchone()

    if env_pw:
        set_admin_password(con, hash_password, env_pw)
        con.execute(
            "INSERT INTO settings(key,value,updated_at) VALUES (?,?,strftime('%s','now')) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (PW_SCHEMA_KEY, PW_SCHEMA_VERSION),
        )
        return "env", ""

    if row and row["value"] and ver and ver["value"] == PW_SCHEMA_VERSION:
        return "db", ""

    pw = generated_password()
    set_admin_password(con, hash_password, pw)
    con.execute(
        "INSERT INTO settings(key,value,updated_at) VALUES (?,?,strftime('%s','now')) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (PW_SCHEMA_KEY, PW_SCHEMA_VERSION),
    )
    directory = password_directory or os.environ.get("DATA_DIR") or (Path(__file__).resolve().parent.parent / "data")
    try:
        password_file = save_password_file(directory, pw)
    except OSError:
        password_file = None
    return "generated", _generated_warn(pw, password_file)


def set_admin_password(con, hash_password, password: str) -> None:
    con.execute(
        "INSERT INTO settings(key,value,updated_at) VALUES ('admin_password_hash',?,strftime('%s','now')) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (hash_password(password),),
    )


def verify_admin_password(con, verify_password, password: str) -> bool:
    row = con.execute("SELECT value FROM settings WHERE key='admin_password_hash'").fetchone()
    if not row or not row["value"]:
        return False
    return verify_password(password, row["value"])
