#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🚀 اجرای PLAY THE GAME روی سیستم خودت — فقط این فایل را دابل‌کلیک کن.

چه می‌کند؟
  ۱) بررسی می‌کند پایتون ۳ نصب باشد
  ۲) پکیج بازی (public/play-the-game.html) را اگر نبود می‌سازد
  ۳) سرور را روی پورت ۸۰۰۰ بالا می‌آورد و مرورگر را باز می‌کند
  ۴) آدرس گوشی (همان وای‌فای) را نشان می‌دهد

برای خاموش کردن: پنجرهٔ سیاه را ببند یا Ctrl+C بزن.
"""
import os
import socket
import subprocess
import sys
import threading
import time
import traceback
import webbrowser
from pathlib import Path

# ویندوز گاهی کنسول را با کدپیج قدیمی باز می‌کند → چاپ فارسی/ایموجی خطا می‌داد
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parent
PORT = int(os.environ.get("PORT", "8000"))


LOG_PATH = Path(__file__).resolve().parent / "startup-log.txt"
_log_fh = None


def log_open():
    global _log_fh
    try:
        _log_fh = open(LOG_PATH, "w", encoding="utf-8")
    except Exception:
        _log_fh = None


def say(msg=""):
    text = str(msg)
    try:
        print(text, flush=True)
    except Exception:
        # اگر کنسول نتوانست چاپ کند، حداقل در فایل بریز
        try:
            print(text.encode("ascii", "replace").decode("ascii"), flush=True)
        except Exception:
            pass
    if _log_fh:
        try:
            _log_fh.write(text + "\n")
            _log_fh.flush()
        except Exception:
            pass


def have_python() -> bool:
    return sys.version_info >= (3, 8)


def lan_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def port_busy(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("0.0.0.0", port))
            return False
        except OSError:
            return True


def build_if_needed():
    game = ROOT / "public" / "play-the-game.html"
    if game.exists():
        return True
    say("⏳ فایل بازی ساخته نشده — در حال ساخت...")
    try:
        subprocess.check_call([sys.executable, str(ROOT / "scripts" / "build.py")], cwd=str(ROOT))
        return True
    except Exception as e:
        say(f"❌ ساخت بازی نشد: {e}")
        say("   مطمئن شو پوشهٔ assets/ و src/ کنار همین فایل هستند.")
        return False


def open_browser_later(url: str, delay: float = 1.8):
    def go():
        time.sleep(delay)
        try:
            webbrowser.open(url)
        except Exception:
            pass
    threading.Thread(target=go, daemon=True).start()


def safe_pause():
    try:
        input("\nEnter برای بستن...")
    except EOFError:
        pass


def run_real():
    os.chdir(ROOT)
    say("")
    say("╔══════════════════════════════════════════════════════╗")
    say("║        🎮  PLAY THE GAME — اجرای محلی               ║")
    say("║        انجمن علمی علوم کامپیوتر · دانشگاه ملایر       ║")
    say("╚══════════════════════════════════════════════════════╝")
    say("")

    if not have_python():
        say("❌ پایتون ۳.۸ یا بالاتر لازم است.")
        say("   از python.org دانلود و نصب کن (تیک «Add to PATH» را بزن).")
        safe_pause()
        return 1

    say(f"✅ پایتون {sys.version.split()[0]}")

    if not build_if_needed():
        safe_pause()
        return 1

    (ROOT / "data").mkdir(exist_ok=True)

    global PORT
    if port_busy(PORT):
        say(f"⚠️  پورت {PORT} مشغول است — دنبال پورت آزاد بعدی می‌گردم...")
        for cand in range(PORT + 1, PORT + 12):
            if not port_busy(cand):
                PORT = cand
                say(f"✅ پورت {PORT} انتخاب شد")
                break
        else:
            say("❌ هیچ پورت آزادی در دسترس نیست.")
            say("   کمی صبر کن یا کامپیوتر را ری‌استارت کن.")
            safe_pause()
            return 1

    url = f"http://localhost:{PORT}"
    ip = lan_ip()

    say("")
    say("┌──────────────────────────────────────────────────────")
    say(f"│  ✅ سرور روشن شد")
    say("│")
    say(f"│  💻 روی همین کامپیوتر:  {url}")
    say(f"│  📱 از گوشی (همان وای‌فای): http://{ip}:{PORT}")
    say("│")
    say("│  ℹ️  اگر گوشی باز نکرد: فایروال ویندوز را برای پایتون Allow کن")
    say("│  ⏹  برای خاموش کردن: Ctrl + C")
    say("└──────────────────────────────────────────────────────")
    say("")

    open_browser_later(url)

    env = dict(os.environ)
    env.setdefault("SECRET_KEY", "local-dev-secret-change-me")
    env.setdefault("ADMIN_TOKEN", "admin")
    env["PORT"] = str(PORT)

    try:
        subprocess.call([sys.executable, "-m", "src.server"], cwd=str(ROOT), env=env)
    except KeyboardInterrupt:
        pass
    finally:
        say("")
        say("👋 سرور خاموش شد.")
    return 0


def main():
    log_open()
    try:
        return run_real()
    except KeyboardInterrupt:
        say("")
        say("👋 سرور خاموش شد.")
        return 0
    except Exception:
        say("")
        say("❌ خطای غیرمنتظره:")
        say(traceback.format_exc())
        say("")
        say(f"📄 این متن در فایل ثبت شد: {LOG_PATH}")
        say("   همین فایل را برای پشتیبانی بفرست.")
        safe_pause()
        return 1


if __name__ == "__main__":
    sys.exit(main())
