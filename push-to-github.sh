#!/usr/bin/env bash
# ============================================================
#  PLAY THE GAME — push به GitHub در یک قدم
#  اجرا:  bash push-to-github.sh
#  پیش‌نیاز: git نصب باشد + یک ریپوی خالی در GitHub ساخته باشی
# ============================================================
set -euo pipefail

echo "══════════════════════════════════════════════════════════"
echo "  PLAY THE GAME — آپلود به GitHub"
echo "══════════════════════════════════════════════════════════"
echo

# ۱) ساخت فایل بازی اگر نبود
if [ ! -f public/play-the-game.html ]; then
  echo "→ ساخت فایل بازی…"
  python3 scripts/build.py
fi

# ۲) گرفتن اطلاعات
read -rp "نام کاربری GitHub: " GHUSER
read -rp "نام ریپو (پیش‌فرض: play-the-game): " GHREPO
GHREPO="${GHREPO:-play-the-game}"
GHEMAIL="${GHEMAIL:-${GHUSER}@users.noreply.github.com}"

if [ -z "$GHUSER" ]; then
  echo "✗ نام کاربری خالی است."; exit 1
fi

REMOTE="https://github.com/${GHUSER}/${GHREPO}.git"
echo
echo "→ ریپو: $REMOTE"
echo

# ۳) git init اگر لازم بود
if [ ! -d .git ]; then
  git init -q
  git branch -M main 2>/dev/null || true
fi

git config user.name  "$GHUSER"
git config user.email "$GHEMAIL"

# ۴) .gitignore اطمینان‌بخش
cat > .gitignore <<'IGN'
# دادهٔ واقعی — هرگز به گیت نرود (فقط ساختار پوشه می‌ماند)
data/*
!data/.gitkeep

*.sqlite3
*.sqlite3-wal
*.sqlite3-shm

# پایتون
__pycache__/
*.py[cod]
.venv/
venv/

# سیستم / ادیتور
.DS_Store
Thumbs.db
.vscode/
.idea/
*.log
*.zip
IGN

# ۵) پوشهٔ خالی data را نگه داریم (ساختار ریپو درست بماند)
mkdir -p data
touch data/.gitkeep

# ۶) commit
git add -A
if git diff --cached --quiet; then
  echo "→ تغییری برای commit نیست."
else
  git commit -q -m "PLAY THE GAME v9 — پنل کاربر، حذف قوانین/پیش‌نمایش کد، آمادهٔ Docker"
  echo "→ commit ساخته شد."
fi

# ۷) remote
if git remote get-url origin >/dev/null 2>&1; then
  git remote set-url origin "$REMOTE"
else
  git remote add origin "$REMOTE"
fi

# ۸) push (GitHub از رمز عبور قبول نمی‌کند → توکن لازم است)
echo
echo "🔑 GitHub دیگر «رمز حساب» را نمی‌پذیرد؛ یک توکن لازم داری:"
echo "   ۱. برو: https://github.com/settings/tokens/new"
echo "   ۲. Note: ptg-deploy   ·   Expiration: 90 days"
echo "   ۳. Scope را تیک بزن:  ✅ repo"
echo "   ۴. Generate token → رشتهٔ ghp_... را کپی کن"
echo
echo "   وقتی پرسیده شد:"
echo "   Username: $GHUSER"
echo "   Password: <توکن ghp_... را paste کن>"
echo
read -rp "ادامه می‌دهی؟ (y/n) " GO
if [ "$GO" != "y" ] && [ "$GO" != "Y" ]; then
  echo "لغو شد. وقتی آماده بودی دوباره: bash push-to-github.sh"
  exit 0
fi

git push -u origin main

echo
echo "✅ تمام! ریپو: https://github.com/${GHUSER}/${GHREPO}"
echo
echo "📌 قدم بعد:"
echo "   ۱. Actions → ورک‌فلو «Build and publish image» باید سبز شود (~۳ دقیقه)"
echo "   ۲. Packages → play-the-game → Package settings → Change visibility → Public 🔴"
echo "   ۳. Altare → Create app → Docker image →"
echo "      ghcr.io/$GHUSER/play-the-game:latest"
echo "      Port=8000 · Data folder=/data · SECRET_KEY=<۶۴ کاراکتر>"
echo
