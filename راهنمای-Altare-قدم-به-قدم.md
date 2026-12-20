# 🚀 بردن PLAY THE GAME روی **Altare** — قدم به قدم

> پنل تو «**Default team**» با **۱ اپ‌اسلات** و **۵۰ بولت** است.
> Altare برای این پروژه **Docker App** می‌خواهد: یعنی ایمیج آماده را از GHCR می‌کشد و اجرا می‌کند.
> (روتینگ Altare فقط با `SERVER_PORT` کار می‌کند — این را در کد پشتیبانی کردیم، بخش ۰.)

---

## 📋 نمای کلی — ۶ مرحله

```
۱. GitHub  ←  کد را push کن
۲. GHCR    ←  ایمیج Docker را بساز و push کن (GitHub Actions خودکار)
۳. GHCR    ←  ایمیج را Public کن
۴. Altare  ←  New app → Docker image
۵. Altare  ←  Port / Data folder / Variables
۶. تست     ←  باز کردن آدرس و پنل ادمین
```

---

# مرحلهٔ ۰ — قبل از شروع (فقط یک‌بار)

### ۰-۱. مطمئن شو فایل بازی ساخته شده

```bash
cd ptg-live
python3 scripts/build.py       # → public/play-the-game.html
```

### ۰-۲. مطمئن شو پورت/دیتافولدر با Altare سازگار است

Altare متغیرهای `PORT` و `SERVER_PORT` تزریق می‌کند و دیسک دائمی را روی مسیری mount می‌کند که خودش نشان می‌دهد (معمولاً `/data`).

نسخهٔ ۹ این را خودش هندل می‌کند:

```python
# src/server.py
def _listen_port() -> int:
    for key in ("PORT", "SERVER_PORT"):
        raw = (os.environ.get(key) or "").strip()
        if raw.isdigit():
            return int(raw)
    return 8000
```

✅ تست شده: `PORT=8401`، `SERVER_PORT=8402`، و `PORT='$PORT'` (fallback) — هر سه بالا آمدند.

---

# مرحلهٔ ۱ — کد را روی GitHub بگذار

### ۱-۱. یک ریپازیتوری تازه بساز

برو به <https://github.com/new>:

| فیلد | مقدار |
|---|---|
| Repository name | `play-the-game` |
| Visibility | **Public** (ساده‌تر است؛ اگر Private می‌خواهی، GHCR را هم Private کنیم) |
| Initialize | **هیچ‌کدام** را تیک نزن |

### ۱-۲. آپلود کد

**راه ساده (بدون git):** صفحهٔ ریپو → **Add file → Upload files** → همهٔ محتویات پوشهٔ `PLAY-THE-GAME-v9` را بکش و رها کن → Commit.

> ⚠️ **مهم:** محتویات پوشه را آپلود کن، نه خودِ ZIP را. ریشهٔ ریپو باید مستقیماً `Dockerfile`، `src/`، `public/`، `assets/` داشته باشد.

**راه درست (با git):**

```bash
cd PLAY-THE-GAME-v9
git init
git add -A
git commit -m "PLAY THE GAME v9"
git branch -M main
git remote add origin https://github.com/<username>/play-the-game.git
git push -u origin main
```

---

# مرحلهٔ ۲ — ایمیج Docker را خودکار بساز

Altare ایمیج آماده می‌خواهد؛ پس با GitHub Actions می‌سازیمش. **یک فایل** اضافه کن:

### ۲-۱. فایل ورک‌فلو را بساز

مسیر: `.github/workflows/docker.yml`

```yaml
name: Build and publish image

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v4

      - uses: docker/setup-buildx-action@v3

      - name: Login to GHCR
        uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}

      - name: Build and push
        uses: docker/build-push-action@v6
        with:
          context: .
          platforms: linux/amd64       # Altare فقط amd64
          push: true
          tags: ghcr.io/${{ github.repository }}:latest
          cache-from: type=gha
          cache-to: type=gha,mode=max
```

> نکته: `${{ github.repository }}` خودش حروف بزرگ را نگه می‌دارد و GHCR حروف کوچک می‌خواهد. اگر ریپوی تو `<User>/play-the-game` است، تگ می‌شود `ghcr.io/User/play-the-game:latest` که **کار نمی‌کند**. برای اطمینان این خط را جایگزین کن:
>
> ```yaml
>           tags: ghcr.io/${{ github.repository_owner }}/play-the-game:latest
> ```
> و مالک را هم دستی کوچک بنویس:
> ```yaml
>           tags: ghcr.io/your-github-username/play-the-game:latest
> ```

### ۲-۲. push کن و منتظر بیلد بمان

```bash
git add .github/workflows/docker.yml
git commit -m "ci: build image"
git push
```

برو به تب **Actions** ریپو → ورک‌فلو باید سبز شود (۲ تا ۴ دقیقه).  
اگر خطا داد، لاگ را ببین؛ شایع‌ترین علت: **حروف بزرگ** در نام ایمیج.

### ۲-۳. ایمیج را Public کن 🔴

بدون این کار Altare نمی‌تواند ایمیج را بکشد (خطای `unauthorized`):

1. پروفایل GitHub‌ات → تب **Packages**
2. `play-the-game` → **Package settings** (پایین راست)
3. **Danger Zone → Change visibility → Public** → تأیید

اسم دقیق ایمیج چیزی شبیه این می‌شود:

```
ghcr.io/your-github-username/play-the-game:latest
```

این را کپی کن — در مرحلهٔ بعد لازمش داری.

---

# مرحلهٔ ۳ — ساخت اپ در Altare

### ۳-۱. شروع

در <https://console.altare.gg> که در تصویرت هست:

**Apps → Create app** (یا دکمهٔ **Create app** پایین صفحه)

### ۳-۲. گزینه‌های اپ

| فیلد | مقدار |
|---|---|
| **Image** | `ghcr.io/your-github-username/play-the-game:latest` |
| | روی **Check** بزن تا تأیید شود |
| **Port** | `8000` |
| **Data folder** | `/data` |
| **Start command** | *(خالی بگذار — Dockerfile خودش `python -m src.server` را اجرا می‌کند)* |
| **Region** | نزدیک‌ترین به ایران (Frankfurt/Stockholm اگر بود) |
| **Memory** | `256 MiB` کافی است |
| **CPU** | `25%` کافی است |
| **Disk** | `1 GiB` کافی است |

> 💰 در پلن رایگان، این اپ تقریباً **۱ از ۱ اسلات**، **۲۵۶MB از ۴GB رم** و **۲۵٪ از ۱۲۵٪ CPU** را می‌گیرد. بولت‌هایت (۵۰) بابت اسلات‌ها و نگه‌داشتن پورت خرج می‌شود.

### ۳-۳. متغیرهای محیطی (Environment variables)

این‌ها را **قبل از ساخت اپ** یا در تب **Settings** بعد از ساخت اضافه کن:

| نام | مقدار | توضیح |
|---|---|---|
| `SECRET_KEY` | یک رشتهٔ تصادفی ۶۴ کاراکتری | 🔴 **اجباری.** با `openssl rand -hex 32` بساز و ثابت نگه دار. اگر تنظیم نشده، کوتاه یا placeholder باشد، سرور شروع نمی‌شود |
| `DATA_DIR` | `/data` | دیتابیس SQLite + آواتارها اینجا می‌مانند |
| `TZ` | `Asia/Tehran` | ساعت لاگ‌ها و گزارش‌ها |

**ساخت SECRET_KEY:**

```bash
# لینوکس/مک
openssl rand -hex 32

# ویندوز PowerShell (خروجی: ۶۴ رقم hex)
$bytes = New-Object byte[] 32
$rng = [Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($bytes)
[BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
$rng.Dispose()
```

> 💡 **`PORT` را دستی نگذار** — Altare خودش تصمیم می‌گیرد. کد ما هر دو `PORT` و `SERVER_PORT` را می‌خواند.

### ۳-۴. ساخت اپ

روی **Create** بزن. اپ می‌رود به حالت **Starting** تا ایمیج کشیده و بالا بیاید (۱ تا ۳ دقیقه).

---

# مرحلهٔ ۴ — تست

### ۴-۱. لاگ را ببین

در صفحهٔ اپ → تب **Logs**. باید ببینی:

```
[ptg] 🔐 رمز ادمین ساخته شد: <رمز تصادفی یک‌بارمصرف>
   فایل موقت رمز: /data/admin-password.txt
   پس از ورود و تغییر رمز، فایل به‌طور خودکار حذف می‌شود.
[ptg] ready → http://localhost:8000  |  http://<node-ip>:8000
[ptg] db=/data/ptg.sqlite3
```

اگر `ADMIN_PASSWORD` را در تنظیمات محیط اپ تعریف کرده باشی، همان رمز در شروع اعمال می‌شود
و در لاگ به‌عنوان رمز تصادفی چاپ نمی‌شود.

اگر `db=/data/...` دیدی، **دیتافولدر درست mount شده است.** ✅

### ۴-۲. آدرس اپ

برو تب **Network** → آدرس شبیه این پیدا می‌شود:

```
https://play-the-game.go.altare.global
```
یا
```
https://<app-name>.<random>.go.altare.global
```

اگر HTTPS نبود، **Network → Domains** → add **HTTPS** برای پورت ۸۰۰۰.

### ۴-۳. چک‌لیست مرورگر

- [ ] صفحهٔ اصلی باز می‌شود (تیتر PLAY THE GAME)
- [ ] «قوانین» و «پیش‌نمایش کد» **نیستند**
- [ ] `/#` ثبت‌نام یک کاربر تازه کار می‌کند
- [ ] بازی تا آخر می‌رود
- [ ] دکمهٔ «👤 پروفایل» باز می‌شود و ۱۳ نشان دارد
- [ ] `/admin` باز می‌شود و با نام کاربری `admin` و رمز تصادفی لاگ (یا `ADMIN_PASSWORD` تنظیم‌شده) وارد می‌شود
- [ ] رمز ادمین فقط در secrets اپ یا password manager نگه‌داری می‌شود

### ۴-۴. از گوشی

همان آدرس HTTPS را در مرورگر گوشی باز کن. هیچ تنظیم اضافه‌ای لازم نیست.

---

# 🔧 عیب‌یابی روی Altare

| مشکل | علت | راه‌حل |
|---|---|---|
| `manifest unknown` / `unauthorized` | ایمیج Private است یا نامش غلط | مرحلهٔ ۲-۳؛ حروف کوچک در نام |
| اپ کرش می‌کند و ری‌استارت می‌شود | `PORT` اشتباه ست شده | متغیر `PORT` را از Settings پاک کن |
| `[ptg] خطا: پورت 8000 آزاد نیست` | پورت اشتباه | مطمئن شو `PORT`/`SERVER_PORT` جزو متغیرها نیستند؛ Altare خودش تزریق می‌کند |
| داده‌ها با هر آپدیت می‌پرند | `DATA_DIR` ست نشده یا `/data` نیست | `DATA_DIR=/data` را ست کن و اپ را ری‌استارت کن |
| اپ بالا نمی‌آید و خطای `SECRET_KEY` می‌دهد | کلید ست نشده، کوتاه یا placeholder است | مقدار تصادفی ۶۴ کاراکتری را در Environment تنظیم کن و برای restartها ثابت نگه دار |
| صفحهٔ قدیمی می‌ماند | build جدید نکردی | `python3 scripts/build.py` → commit → push (Actions دوباره ایمیج می‌سازد) |
| فونت‌ها لود نمی‌شوند | `assets/` در ایمیج نیست | `Dockerfile` باید `COPY assets/ ./assets/` داشته باشد |
| اپ می‌خوابد (idle) | طبق مستندات Altare اپ‌ها ۲۴/۷ هستند؛ ولی اگر خوابید | یک بازدید ساده هرچند وقت یک‌بار یا پلن بالاتر |

### دیدن لاگ بدون پنل

```bash
# اگر altr CLI را نصب کردی
curl -fsSL https://altare.gg/install.sh | sh
altr login
altr logs play-the-game --since 30m
```

---

# 🔄 آپدیت بعدی

```bash
# ۱. روی سیستم محلی
cd ptg-live
# ... تغییر در src/ ...
python3 scripts/build.py

# ۲. commit و push
git add -A && git commit -m "fix: ..." && git push

# ۳. Actions خودش ایمیج جدید می‌سازد (۲-۴ دقیقه)
# ۴. در Altare: تب Deployments → Deploy (یا اگر auto-update روشن است، خودکار)
```

> دیتابیس در `/data` می‌ماند، پس آپدیت **هیچ داده‌ای را از بین نمی‌برد**.

---

# 🔒 بعد از اولین اجرا — ۴ کار امنیتی

1. **رمز ادمین را امن نگه دار** — رمز در دیتابیس فقط به‌صورت hash است و قابل بازیابی نیست؛ برای reset، `ADMIN_PASSWORD` را در Secrets تنظیم کن یا اسکریپت reset را با همان دیتابیس اجرا کن
2. **`SECRET_KEY` را ثابت نگه دار** — اگر عوض شود همه لاگ‌اوت می‌شوند
3. **`DATA_DIR=/data` را چک کن** — لاگ باید `db=/data/ptg.sqlite3` بدهد
4. **بکاپ** — از پنل ادمین → نتایج → CSV/اکسل را دوره‌ای بردار. برای بکاپ کامل از دکمهٔ بکاپ پنل یا روش SQLite بخش استقرار استفاده کن.

---

## ✅ جمع‌بندی — ۵ خط

```bash
# ۱) محلی
cd PLAY-THE-GAME-v9 && python3 scripts/build.py

# ۲) به GitHub
git init && git add -A && git commit -m "v9" && git branch -M main
git remote add origin https://github.com/<username>/play-the-game.git && git push -u origin main

# ۳) فایل .github/workflows/docker.yml را اضافه کن → push → Actions سبز شو
# ۴) Packages → ایمیج را Public کن
# ۵) Altare → Create app → Docker image → Port 8000 / Data folder /data / SECRET_KEY → Create
```
