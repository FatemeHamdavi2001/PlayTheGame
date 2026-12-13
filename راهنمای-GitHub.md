# 📤 گذاشتن پروژه روی GitHub — سه راه

> پروژه آماده است: ورک‌فلو ساخت ایمیج (`.github/workflows/docker.yml`) و `Dockerfile` داخلش هستند.
> فقط باید به گیت برسد.

---

## ⭐ راه ۱ — آپلود با مرورگر (بدون توکن، بدون نصب چیزی)

**ساده‌ترین و مطمئن‌ترین راه اگر git نداری.**

### ۱. ریپو بساز
برو <https://github.com/new> → نام: `play-the-game` → **Public** → هیچ فایلی اضافه نکن → Create.

### ۲. پوشه را باز کن
`PLAY-THE-GAME-v9` را روی سیستم باز کن و **همهٔ محتویاتش** را انتخاب کن (Ctrl+A) — نه خود پوشه را.

> ⚠️ فایل‌های مخفی را هم ببین: در ویندوز **View → Show → Hidden items**. دو مورد مهم دارد:
> - `.github` (پوشه — بدون آن ایمیج ساخته نمی‌شود)
> - `.dockerignore` و `.gitignore`

اگر ویندوز اجازهٔ انتخاب فایل مخفی را نمی‌دهد، از راه ۲ یا ۳ استفاده کن.

### ۳. آپلود
در صفحهٔ ریپو → **Add file → Upload files** → فایل‌ها را بکش و رها کن → دکمهٔ پایین: **Commit changes**.

### ۴. چک کن
ریشهٔ ریپو باید این‌ها را داشته باشد:

```
Dockerfile          ← حتماً
src/  public/  assets/  base/  scripts/
.github/workflows/docker.yml   ← حتماً (اگر نیست، راه ۲)
data/  (خالی)
```

> اگر پوشهٔ `.github` آپلود نشد، مسیرش را دستی بساز: **Add file → Create new file** → در کادر نام بنویس:
> `.github/workflows/docker.yml` → محتوایش را از فایل پروژه کپی کن → Commit.

---

## ⭐⭐ راه ۲ — اسکریپت آماده (با توکن)

مناسب اگر git داری.

### ۱. ریپوی خالی بساز
<https://github.com/new> → `play-the-game` → **Public** → هیچ فایلی اضافه نکن.

### ۲. توکن بساز
<https://github.com/settings/tokens/new>
- Note: `ptg-deploy`
- Expiration: `90 days`
- Scope: **فقط `repo`** را تیک بزن
- Generate token → رشتهٔ `ghp_...` را کپی کن (دیگر نشان داده نمی‌شود)

### ۳. اجرا

**ویندوز:** روی `push-to-github.bat` دابل‌کلیک کن
**لینوکس/مک:**
```bash
cd PLAY-THE-GAME-v9
bash push-to-github.sh
```

اسکریپت این‌ها را می‌پرسد: نام کاربری، نام ریپو، و در انتها تأیید. وقتی git رمز خواست، **توکن** را paste کن (نه رمز حساب).

> ✅ تست شد: `.gitignore` طوری تنظیم است که `data/ptg.sqlite3` و فایل‌های WAL **هرگز** به گیت نروند، ولی ساختار پوشه `data/` حفظ شود.

---

## ⭐⭐⭐ راه ۳ — دستی با git (اگر ترجیح می‌دهی)

```bash
cd PLAY-THE-GAME-v9

git init
git branch -M main
git config user.name  "your-username"
git config user.email "your-username@users.noreply.github.com"

git add -A
git commit -m "PLAY THE GAME v9"

git remote add origin https://github.com/your-username/play-the-game.git
git push -u origin main
```

اگر خطای `repository not found` داد → توکن نداری یا ریپو Private است و دسترسی نداری.

---

## 🚨 دو تلهٔ خطرناک

### تلهٔ ۱ — دیتابیس واقعی
اگر `data/ptg.sqlite3` آپلود شود، **دادهٔ بازیکن‌های تو عمومی می‌شود**.  
`.gitignore` جلویش را می‌گیرد. بعد از آپلود چک کن:

```bash
# باید هیچ خروجی نداشته باشد:
git ls-files | grep sqlite
```

اگر داشت، این را بزن:
```bash
git rm --cached data/*.sqlite3 data/*.sqlite3-wal data/*.sqlite3-shm
git commit -m "remove leaked db" && git push
```
> ⚠️ تاریخچهٔ گیت همچنان آن را نگه می‌دارد. اگر واقعاً لو رفته، رمزهای داخلش را عوض کن (یا ریپو را پاک و از نو بساز).

### تلهٔ ۲ — `.github`
اگر پوشهٔ `.github` آپلود نشود، **هیچ ایمیجی ساخته نمی‌شود** و Altare ایمیج پیدا نمی‌کند.  
بعد از آپلود، تب **Actions** را ببین: باید ورک‌فلو `Build and publish image` اجرا شده باشد.

---

## ✅ قدم بعد از آپلود (۳ کار)

| # | کجا | چه کار |
|---|---|---|
| ۱ | تب **Actions** | صبر کن تا `Build and publish image` **سبز** شود (~۳ دقیقه) |
| ۲ | پروفایل → **Packages** | `play-the-game` → Package settings → Danger Zone → **Change visibility → Public** 🔴 |
| ۳ | Altare | **Create app → Docker image** → `ghcr.io/<username>/play-the-game:latest` → Port `8000` · Data folder `/data` · `SECRET_KEY=...` |

جزئیات کامل مرحلهٔ ۳ در فایل `راهنمای-Altare-قدم-به-قدم.md`.

---

## 🆘 اگر آپلود گیر کرد

| مشکل | راه‌حل |
|---|---|
| پوشهٔ `.github` آپلود نمی‌شود | Add file → Create new file → نام: `.github/workflows/docker.yml` → محتوا را paste کن |
| `push declined` یا `403` | توکن منقضی است یا scope `repo` ندارد → توکن تازه بساز |
| `repository not found` | نام ریپو یا کاربری غلط است، یا ریپو Private و توکن دسترسی ندارد |
| Actions اجرا نمی‌شود | تب Actions → دکمهٔ **Enable Actions** |
| Actions قرمز می‌شود | لاگ را ببین؛ شایع‌ترین علت: حروف بزرگ در نام ایمیج (ورک‌فلو خودش `tr` می‌زند، پس اگر قرمز شد، مشکل جای دیگری است) |
| ایمیج ساخته شد ولی Altare نمی‌کشد | ایمیج Private است → مرحلهٔ ۲ را انجام بده |
