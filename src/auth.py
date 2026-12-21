"""
توکن امضاشده — بدون کتابخانه‌ی بیرونی (HMAC-SHA256، استاندارد پایتون).

چرا: امتیاز نباید از کلاینت قابل جعل باشد.
هر شرکت‌کننده یک توکن دارد که فقط سرور می‌تواند امضا کند.
هر نشستِ بازی هم یک توکن دارد که «شناسه‌ی پازل» در آن قفل است؛
امتیاز فقط برای همان پازلی پذیرفته می‌شود که سرور داده.

قالب: base64url(payload_json) + "." + base64url(hmac)
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any

def _load_secret() -> str:
    """Load the operator-managed signing key; never generate or persist a fallback."""
    value = (os.environ.get("SECRET_KEY") or "").strip()
    if value.casefold() in {"local-dev-secret-change-me", "ptg-local-secret-change-me", "change-me"}:
        raise RuntimeError("SECRET_KEY is a known placeholder; configure a private random value")
    if len(value.encode("utf-8")) < 32:
        raise RuntimeError("SECRET_KEY is required and must contain at least 32 bytes of high-entropy data")
    return value


_SECRET = _load_secret()


def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def sign(payload: dict[str, Any], ttl_seconds: int) -> str:
    """payload را با انقضا امضا کن و رشته‌ی توکن را برگردان."""
    body = dict(payload)
    body["exp"] = int(time.time()) + int(ttl_seconds)
    raw = json.dumps(body, separators=(",", ":"), sort_keys=True).encode()
    mac = hmac.new(_SECRET.encode(), raw, hashlib.sha256).digest()
    return _b64e(raw) + "." + _b64e(mac)


def verify(token: str) -> dict[str, Any] | None:
    """توکن را بررسی کن؛ اگر معتبر و منقضی‌نشده است payload را بده، وگرنه None."""
    if not isinstance(token, str) or token.count(".") != 1:
        return None
    raw_s, mac_s = token.split(".", 1)
    try:
        raw = _b64d(raw_s)
        mac = _b64d(mac_s)
    except Exception:
        return None
    expected = hmac.new(_SECRET.encode(), raw, hashlib.sha256).digest()
    if not hmac.compare_digest(mac, expected):
        return None
    try:
        payload = json.loads(raw.decode())
    except Exception:
        return None
    if int(payload.get("exp", 0)) < int(time.time()):
        return None
    return payload
