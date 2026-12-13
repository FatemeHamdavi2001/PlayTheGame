#!/usr/bin/env bash
# اجرای بازی روی مک / لینوکس
cd "$(dirname "$0")"
if command -v python3 >/dev/null 2>&1; then
  python3 run.py
elif command -v python >/dev/null 2>&1; then
  python run.py
else
  echo "❌ پایتون ۳ نصب نیست."
  echo "  مک:   brew install python   (یا از python.org)"
  echo "  اوبونتو: sudo apt install python3"
  exit 1
fi
