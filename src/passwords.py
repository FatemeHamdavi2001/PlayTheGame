"""
رمز عبور — PBKDF2-HMAC-SHA256 با نمک تصادفی. فقط پایتون استاندارد.
قالب: pbkdf2_sha256$<iterations>$<salt_b64>$<hash_b64>
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os

ITERATIONS = 180_000


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return "pbkdf2_sha256${}${}${}".format(
        ITERATIONS,
        base64.b64encode(salt).decode(),
        base64.b64encode(dk).decode(),
    )


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iters, salt_b64, hash_b64 = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(hash_b64)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iters))
        return hmac.compare_digest(dk, expected)
    except Exception:
        return False


def password_problem(password: str) -> str | None:
    """پیام خطای فارسی یا None اگر رمز خوب بود."""
    if len(password) < 8:
        return "رمز عبور حداقل ۸ کاراکتر باشد"
    if password.isdigit():
        return "رمز عبور فقط عدد نباشد — حرف هم بگذار"
    return None
