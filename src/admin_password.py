# -*- coding: utf-8 -*-
"""
مدیریت رمز ادمین — رفع باگ «رمز اشتباهه» در نسخهٔ قبلی.

مشکل قبلی:
  اگر ADMIN_PASSWORD روی سیستم ست نشده بود، هیچ راهی برای ورود به پنل نبود
  و پیام «رمز اشتباه است» نمایش داده می‌شد — بن‌بست کامل.

راه‌حل:
  ۱) رمز ادمین فقط در دیتابیس ذخیره می‌شود (هش PBKDF2)
  ۲) اگر هیچ رمزی در دیتابیس نبود، خودکار با ADMIN_PASSWORD ساخته می‌شود
  ۳) اگر آن هم نبود → رمز پیش‌فرض admin12345 با هشدار واضح (قابل تغییر از پنل)
  ۴)اگر رمز را فراموش کردی:  python reset-admin-password.py
"""
from __future__ import annotations

import os


DEFAULT_ADMIN_PASSWORD = "admin12345"

# نسخهٔ طرح رمز ادمین. اگر دیتابیسی از نسخهٔ قدیمی (v6) باقی مانده باشد،
# رمزش با سیستم جدید نمی‌خواند و کاربر «رمز اشتباهه» می‌گیرد — پس یک بار ریست می‌شود.
PW_SCHEMA_KEY = "admin_pw_schema"
PW_SCHEMA_VERSION = "2"

_MIGRATION_WARN = (
    "🔄 دیتابیس قدیمی (نسخهٔ قبل) پیدا شد — رمز ادمین به «admin12345» برگشت.\n"
    "   اگر بازیکن‌های قبلی را می‌خواستی نگه داری، همین رمز را از پنل عوض کن."
)


def bootstrap_admin_password(con, hash_password) -> tuple[str, str]:
    """
    رمز ادمین را تضمین می‌کند. برمی‌گرداند (منبع، هشدار).
      منبع: "db" | "env" | "default"
    """
    row = con.execute("SELECT value FROM settings WHERE key='admin_password_hash'").fetchone()
    ver = con.execute("SELECT value FROM settings WHERE key=?", (PW_SCHEMA_KEY,)).fetchone()

    if row and row["value"]:
        if ver and ver["value"] == PW_SCHEMA_VERSION:
            return "db", ""
        # هش از نسخهٔ قدیمی → قابل اطمینان نیست؛ به پیش‌فرض برمی‌گردان
        con.execute(
            "INSERT INTO settings(key,value,updated_at) VALUES (?,?,strftime('%s','now')) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (PW_SCHEMA_KEY, PW_SCHEMA_VERSION),
        )
        env_pw = (os.environ.get("ADMIN_PASSWORD") or "").strip()
        if env_pw:
            set_admin_password(con, hash_password, env_pw)
            return "env", _MIGRATION_WARN
        set_admin_password(con, hash_password, DEFAULT_ADMIN_PASSWORD)
        return "default", _MIGRATION_WARN

    env_pw = (os.environ.get("ADMIN_PASSWORD") or "").strip()
    if env_pw:
        pw = env_pw
        source = "env"
        warn = ""
    else:
        pw = DEFAULT_ADMIN_PASSWORD
        source = "default"
        warn = (
            "⛔ هیچ رمزی تنظیم نشده بود — رمز پیش‌فرض «admin12345» ساخته شد.\n"
            "   همین حالا از پنل ادمین → تنظیمات عوضش کن."
        )

    con.execute(
        "INSERT INTO settings(key,value,updated_at) VALUES ('admin_password_hash',?,strftime('%s','now')) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (hash_password(pw),),
    )
    con.execute(
        "INSERT INTO settings(key,value,updated_at) VALUES (?,?,strftime('%s','now')) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (PW_SCHEMA_KEY, PW_SCHEMA_VERSION),
    )
    return source, warn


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
