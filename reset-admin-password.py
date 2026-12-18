# -*- coding: utf-8 -*-
"""
بازیابی رمز ادمین — اگر رمز را فراموش کردی.

روش استفاده:
  ۱) این اسکریپت را روی همان سروری اجرا کن که دیتابیس پایدار سایت روی آن است.
  ۲) بدون پارامتر، یک رمز تصادفی امن می‌سازد، هش را در دیتابیس می‌نویسد و رمز را در
     فایل admin-password.txt کنار دیتابیس ذخیره می‌کند (فقط برای صاحب فایل قابل خواندن).
  ۳) یا یک رمز دلخواه (حداقل ۸ نویسه و نه فقط عدد) به‌عنوان آرگومان بده؛ آن هم در فایل ذخیره می‌شود.

نمونه:
  python reset-admin-password.py
  python reset-admin-password.py 'رمز-قوی-جدید'

در Docker، فایل در /app/reset-admin-password.py قرار دارد و DATA_DIR باید همان مسیر دیتابیس پایدار باشد. دیتابیس یا volume را حذف نکن.

اگر دیتابیس پیدا نشد، این ابزار به‌جای خطا، مسیرهای ممکن را نشان می‌دهد.
"""
from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _pause(msg: str = "\nEnter برای بستن...") -> None:
    try:
        input(msg)
    except (EOFError, KeyboardInterrupt):
        pass


def find_db() -> Path | None:
    """دیتابیس را در همهٔ مکان‌های ممکن می‌گردد."""
    candidates = []
    if os.environ.get("DATA_DIR"):
        candidates.append(Path(os.environ["DATA_DIR"]) / "ptg.sqlite3")
    candidates += [
        ROOT / "data" / "ptg.sqlite3",
        ROOT / "ptg.sqlite3",
        Path.cwd() / "data" / "ptg.sqlite3",
        Path("/data/ptg.sqlite3"),
    ]
    for c in candidates:
        if c.exists():
            return c
    return None


def main() -> None:
    db = find_db()
    if not db:
        print("❌ دیتابیس پیدا نشد.")
        print("   ابتدا یک بار سرور را اجرا کن تا دیتابیس ساخته شود، بعد این ابزار را بزن.")
        print("   مسیرهای بررسی‌شده:")
        for p in [ROOT / "data" / "ptg.sqlite3", Path("/data/ptg.sqlite3")]:
            print("     ", p)
        _pause()
        return

    print(f"📂 دیتابیس: {db}\n")

    from src.passwords import hash_password, password_problem
    from src.admin_password import save_password_file

    # ۱) آرگومان خط فرمان  ۲) وگرنه رمز تصادفی تازه (بدون رمز ثابت در کد)
    pw = (sys.argv[1] if len(sys.argv) > 1 else "").strip()
    generated = False
    if pw:
        err = password_problem(pw)
        if err:
            print("⚠️  ", err)
            _pause()
            return
        print("رمز از پارامتر خط فرمان گرفته شد.")
    else:
        from src.admin_password import generated_password
        pw = generated_password()
        generated = True
        print("بدون پارامتر اجرا شد → یک رمز تصادفی ساخته شد.")
        print("(اگر رمز دلخواه می‌خواهی: python reset-admin-password.py رمزجدید)")

    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    con.execute(
        "INSERT INTO settings(key,value,updated_at) VALUES ('admin_password_hash',?,strftime('%s','now')) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (hash_password(pw),),
    )
    con.execute(
        "INSERT INTO settings(key,value,updated_at) VALUES ('admin_pw_schema','2',strftime('%s','now')) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value"
    )
    con.commit()
    con.close()

    print("\n✅ رمز ادمین عوض شد.")
    if generated:
        print(f"   رمز تازه: {pw}")
    try:
        password_file = save_password_file(db.parent, pw)
        print(f"   فایل موقت رمز: {password_file}")
        print("   پس از تغییر رمز در پنل، فایل موقت به‌طور خودکار حذف می‌شود.")
    except OSError as exc:
        print(f"⚠️ فایل رمز ساخته نشد ({exc}); رمز بالا را همین حالا یادداشت کن.")
    print("   حالا با نام کاربری admin وارد شو و رمز را از پنل تغییر بده.")
    _pause()


if __name__ == "__main__":
    main()
