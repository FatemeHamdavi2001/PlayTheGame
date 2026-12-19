# 🎮 PLAY THE GAME

> بازی رقابتی و آموزشی برنامه‌نویسی — ساختهٔ **انجمن علمی علوم کامپیوتر، دانشگاه ملایر**

**PLAY THE GAME** یک وب‌اپلیکیشن آمادهٔ برگزاری مسابقه است: هر شرکت‌کننده ثبت‌نام می‌کند،
در هر مرحله یک یا چند بازی کد را به‌ترتیب انجام می‌دهد و نتیجهٔ هر بازی جداگانه روی سرور
ثبت می‌شود. برگزارکننده از پنل مدیریت داخل همان سایت، بازی‌ها و شرایط مرحله را تعیین
می‌کند؛ امتیاز بازی‌های تکمیل‌شده در جدول مجموعی مسابقه حساب می‌شود.

بدون وابستگی بیرونی اجرا می‌شود: فقط **پایتون** و کتابخانهٔ استاندارد آن. نه `pip`، نه
Node، نه CDN و نه اینترنت هنگام اجرا.

---

## ✨ چه چیزی داخلش هست؟

### ۱۵ چالش، ۴ زبان، ۳ سطح
- ۱۵ بازی مستقل در حوزه‌های الگوریتم، ساختمان داده، نظریهٔ زبان‌ها، گراف، سیستم‌عامل و
  ریاضی/منطق؛ از مرتب‌سازی کد و حدس خروجی تا هافمن، ماشین حالت، پل‌های کونیگزبرگ،
  زمان‌بندی پردازنده و پرسش‌های دانش عمومی علمی.
- چالش‌ها با چهار زبان **JavaScript، Python، C++ و Java** و سه سطح دشواری ارائه می‌شوند.

### حساب کاربری و پروفایل
- ثبت‌نام یک‌باره با مشخصات دانشجویی و ورود بعدی با نام کاربری و رمز عبور.
- پنل کاربر: بیش از ۶۰ آواتار بازی‌محور، انتخاب فوری و ذخیره‌شوندهٔ تم، آمار شخصی، نشان‌های
  فقط بازی‌های برده‌شده، هدیه‌های ادمین، ویرایش اطلاعات و تغییر رمز عبور.
- اعضای واردشده می‌توانند پیشنهاد یا گزارش باگ بفرستند؛ پیام‌ها در صندوق بازخورد پنل مدیریت
  قابل دسته‌بندی، رسیدگی و حذف هستند.

### پنل برگزارکننده
- ورود از همان صفحهٔ ورود سایت با نام کاربری `admin` و رمز فعلی مدیریت؛ پنل در همان صفحه باز می‌شود.
- انتخاب و مرتب‌سازی یک تا ۱۵ بازی برای هر مرحله، همراه زبان، سطح، مدت زمان، شیلد و پاداش زمانی.
- ثبت و مدیریت هدیهٔ شخصی برای بازیکن‌ها، در کنار مسدودسازی، بازنشانی رمز و حذف حساب.
- کنترل رتبه‌بندی: ویرایش امتیاز/وضعیت برد، حذف نتیجهٔ تکی یا پاک‌کردن همهٔ نتیجه‌ها بدون حذف حساب‌ها؛ به‌علاوه CSV و بکاپ.
- پاک‌سازی گروهی شرکت‌کنندگان فقط پس از بستن مسابقه و با تأیید نوشتاری؛ حساب‌ها، نتایج، دورها، پرچم‌ها، هدایا و بازخوردها پاک می‌شوند، اما تنظیمات، رمز ادمین و گزارش فعالیت مدیر حفظ می‌شوند.
- بازی‌ها به‌ترتیب انتخاب‌شده اجرا می‌شوند و نتیجهٔ هر بازی بلافاصله جداگانه ذخیره می‌شود.
- نتیجه میان برد، باخت، پایان زمان، خروج و پایان اختیاری بدون برد/باخت تمایز می‌گذارد؛
  با خروج، امتیاز جزئی بازی فعلی و نتیجهٔ بازی‌های قبلی حفظ می‌شود.
- رتبه‌بندی مرحله بر اساس مجموع امتیاز بازی‌های انجام‌شده؛ وضعیت و پیشرفت هر بازیکن نمایش داده می‌شود.
- زمان‌بندی دستی یا خودکار با تاریخ و ساعت شروع؛ مدیریت بازیکنان، تنظیمات سایت، نتایج و خروجی CSV.

### تجربهٔ بازی
- تایمر، شیلد برای بخشودن خطا و پاداش زمانی برای خط‌های درست؛ گزینهٔ درست سبز و گزینهٔ نادرست قرمز می‌شود.
- نشان‌های سرعت و دقت در پروفایل، در تمام سابقه و جداگانه برای هر بازی محاسبه می‌شوند؛ سه رکورد سریع‌تر و سه برد کم‌اشتباه‌تر می‌گیرند به‌ترتیب نشان‌های طلایی، نقره‌ای و برنزی؛ بردِ بدون خطا نشان «بی‌خطا» هم دارد.
- جدول افتخار زنده، آمار مشارکت به تفکیک رشتهٔ تحصیلی، صفحهٔ نتیجهٔ متناسب با پایان بازی و
  راهنمای مأموریت هر ۱۵ بازی در صفحهٔ آماده‌سازی.
- نمایش تاریخ شمسی و ساعت زنده به‌وقت تهران در نوار بالای صفحه، با خانوادهٔ فونت محلی «PTG Game».
- طراحی واکنش‌گرا از موبایل تا دسکتاپ، فونت‌های محلی فارسی و کد، و احترام به
  `prefers-reduced-motion`.

### زیرساخت
- امتیاز و ترتیب درست فقط سمت سرور نگهداری و محاسبه می‌شود؛ کلاینت هیچ‌گاه پاسخ را نمی‌بیند.
- رمزها با PBKDF2-SHA256 هش می‌شوند و نشست‌ها با توکن امضاشده مدیریت می‌شوند.
- داده‌ها در یک دیتابیس SQLite با WAL نگه‌داری می‌شوند؛ بکاپ یعنی کپی یک پوشه.

---

## ✅ پیش‌نیازها

| مورد | نسخهٔ پیشنهادی |
|---|---|
| پایتون | ۳٫۱۰ یا بالاتر (تست‌شده روی ۳٫۱۲) |
| مرورگر | نسخهٔ به‌روز کروم، فایرفاکس، سافاری یا اج |
| سیستم | ویندوز، مک یا لینوکس |

هیچ پکیج اضافه‌ای لازم نیست. (برای دیپلوی، Docker هم پشتیبانی می‌شود.)

---

## 🚀 اجرای سریع

### ویندوز
روی **`run.bat`** دابل‌کلیک کنید. اگر پایتون نصب نیست، از
[python.org](https://www.python.org/downloads/) نصب کنید و تیک
**Add Python to PATH** را بزنید.

### مک / لینوکس
```bash
bash run.sh
```

اسکریپت، خروجی بازی را در صورت نیاز می‌سازد، سرور را روی پورت `8000` بالا می‌آورد و
مرورگر را باز می‌کند:

- سایت (بازیکن و برگزارکننده): <http://localhost:8000>
- برای مدیریت، در همین صفحه با نام کاربری `admin` و رمز مدیریت وارد شوید.

آدرس شبکهٔ محلی هم در ترمینال چاپ می‌شود؛ با همان آدرس می‌توانید از گوشی‌های متصل به
همان وای‌فای بازی کنید.

### اجرای دستی
```bash
# فقط پس از تغییر در src/ لازم است
python3 scripts/build.py

SECRET_KEY=یک-کلید-تصادفی-بلند \
ADMIN_PASSWORD=رمز-دلخواه-پنل \
PORT=8000 \
python3 -m src.server
```

> اگر `ADMIN_PASSWORD` را تعیین نکنید، سرور یک رمز تصادفی می‌سازد، یک‌بار در لاگ چاپ می‌کند
> و در فایل خصوصی `DATA_DIR/admin-password.txt` هم نگه می‌دارد (`data/admin-password.txt`
> به‌صورت محلی یا `/data/admin-password.txt` در Docker). با نام کاربری `admin` وارد شوید و
> بعد از تغییر رمز در پنل، فایل موقت را حذف کنید.

اگر رمز فعلی را فراموش کرده‌اید، هش آن قابل بازیابی نیست؛ رمز را باید بازنشانی کنید.
روی سرویس ابری، متغیر محرمانهٔ `ADMIN_PASSWORD` را در تنظیمات همان سرویس تنظیم و برنامه را
restart/redeploy کنید؛ این مقدار در بوت بعدی جایگزین رمز دیتابیس می‌شود. اگر این متغیر را
برای همیشه نگه دارید، هر بوت دوباره همان رمز را اعمال می‌کند.

برای ریست، `python3 reset-admin-password.py` را روی همان میزبانی که دیتابیس فعال است اجرا کنید؛
در ویندوز `reset-admin-password.bat` را بزنید. اسکریپت رمز تازه را در فایل
`DATA_DIR/admin-password.txt` کنار دیتابیس ذخیره می‌کند (محلی: `data/admin-password.txt`؛
Docker: `/data/admin-password.txt`) و این فایل به Git یا ایمیج Docker نمی‌رود. پس از ورود و
تغییر رمز از پنل، فایل موقت خودکار حذف می‌شود. در Docker اسکریپت در `/app/reset-admin-password.py`
قرار دارد؛ مسیر دیتابیس/volume پایدار را حذف نکنید.

---

## ⚙️ تنظیمات

| متغیر محیطی | پیش‌فرض | توضیح |
|---|---|---|
| `SECRET_KEY` | خودکار در `DATA_DIR` | کلید امضای نشست‌ها. اگر ست نشود، یک‌بار ساخته و در `DATA_DIR/.session_key` نگه داشته می‌شود تا نشست‌ها با ری‌استارت باطل نشوند. |
| `ADMIN_PASSWORD` | رمز تصادفی | اگر ست شود، در هر بوت روی پنل اعمال می‌شود. اگر نباشد، رمز تصادفی یک‌بار در لاگ چاپ و در `DATA_DIR/admin-password.txt` ذخیره می‌شود. |
| `DATA_DIR` | `./data` | محل نگه‌داری دیتابیس. در داکر روی `/data` تنظیم شده است. |
| `PORT` | `8000` | پورت شنود سرور. |
| `TRUSTED_PROXY_CIDRS` | خالی (بدون اعتماد به پراکسی) | شبکه‌های IP پراکسی جلویی، جداشده با ویرگول؛ فقط وقتی تنظیم کن که پراکسی هدر `X-Forwarded-For` را خودش بازنویسی کند. |

برای rate limit، `X-Forwarded-For` پیش‌فرض نادیده گرفته می‌شود. پشت پراکسی، فقط CIDR دقیق پراکسی‌های مورداعتماد را تنظیم کن و در همان پراکسی هدر را از IP اتصال بساز/بازنویسی کن؛ هدر ورودی کاربر را بدون پاک‌سازی عبور نده.

---

## 🛠 ساخت خروجی بازی

سورس در `src/` و خروجی نهایی در `public/` قرار دارد. پس از هر تغییر در `src/`، خروجی را
دوباره بسازید:

```bash
python3 scripts/build.py
```

تنظیمات محتوایی از پنل مدیریت ذخیره می‌شوند؛ به‌روزرسانی کد/ظاهر سایت نیاز به ساخت دوبارهٔ
فایل خروجی و سپس restart/redeploy سرویس دارد. سایت به‌صورت ناامن از داخل پنل، خودش را از
Git دریافت یا اجرا نمی‌کند.

---

## 🐳 استقرار

### Docker
```bash
docker build -t play-the-game .
docker run -d -p 8000:8000 \
  -v ptgdata:/data \
  -e SECRET_KEY=$(openssl rand -hex 32) \
  -e ADMIN_PASSWORD=رمز-دلخواه \
  play-the-game
```

- پورت پیش‌فرض: `8000`
- بررسی سلامت: `GET /healthz`
- دادهٔ پایدار: یک دیسک یا والیوم به `/data` وصل کنید؛ همهٔ داده‌ها همان‌جا می‌مانند.

در پیکربندی فعلی، ورک‌فلوی `.github/workflows/docker.yml` با هر push روی `main` یا شاخهٔ
`arena/d6aba160-play-the-game` ایمیج Docker را در GitHub Container Registry می‌سازد و منتشر
می‌کند (`latest` برای `main` و `arena` برای این شاخه). این انتشار به‌تنهایی سرویس زنده را
restart نمی‌کند؛ برای استقرار نسخهٔ جدید، در Altare گزینهٔ Deploy/auto-update را تنظیم کنید
یا طبق راهنمای سرور ایمیج را دستی به‌روز کنید.

### روی سرور لینوکسی
راهنمای گام‌به‌گام برای systemd، Nginx، HTTPS و بکاپ در فایل
[`راهنمای-استقرار-روی-سرور.md`](راهنمای-استقرار-روی-سرور.md) آمده است.

---

## 🧭 راهنماهای پروژه

| فایل | برای چه کسی |
|---|---|
| [`شروع-از-اینجا.txt`](شروع-از-اینجا.txt) | مرور سریع برای اجرای محلی |
| [`راهنمای-اجرا-روی-سیستم.md`](راهنمای-اجرا-روی-سیستم.md) | اجرا روی سیستم شخصی، قدم به قدم |
| [`راهنمای-استقرار-روی-سرور.md`](راهنمای-استقرار-روی-سرور.md) | دیپلوی، دامنه، HTTPS، بکاپ |
| [`راهنمای-Altare-قدم-به-قدم.md`](راهنمای-Altare-قدم-به-قدم.md) | انتشار روی پلتفرم Altare |
| [`راهنمای-GitHub.md`](راهنمای-GitHub.md) | گذاشتن پروژه روی GitHub |

---

## 📄 مجوز

این پروژه برای استفادهٔ انجمن علمی علوم کامپیوتر دانشگاه ملایر توسعه یافته است.
برای استفادهٔ مجدد، با نگه‌دارندگان پروژه تماس بگیرید.

---

<br>

## English

**PLAY THE GAME** is a self-hosted coding-puzzle competition for university events.
Players complete one or more selected games per stage, and every completed or forfeited
game is saved separately. Organizers configure the series in an admin panel embedded in
the same site; the leaderboard ranks players by their combined stage score.

**Highlights**
- 15 independent challenge types across algorithms, data structures, formal languages,
  graphs, operating systems, math and logic, offered in JavaScript, Python, C++ and Java at 3 levels.
- Player profiles offer 60+ game-themed avatars and auto-saved color themes; badges appear only for games won, alongside organizer gifts and editable details.
- Signed-in players can send bug reports, suggestions, or feedback to the organizer inbox.
- Per-game, all-time speed and precision podiums (gold, silver, bronze), plus a no-mistakes badge.
- Organizer panel inside the same site: select 1–15 games per stage, set shared rules,
  manage players and per-player rewards, and export results as CSV.
- Results distinguish wins, losses, timeouts, quits and voluntary finishes without a win/loss.
  Each game is saved immediately, and stage rankings use the combined score.
- A mission guide explains all 15 games during the pre-game setup.
- Server-side scoring and answer validation; PBKDF2-hashed passwords; signed sessions.
- Zero runtime dependencies beyond Python 3.10+ and the standard library, with SQLite storage.

**Quick start**
```bash
bash run.sh                   # or double-click run.bat on Windows
# site (players and organizers): http://localhost:8000
# organizer: sign in on that same page as username `admin` with the admin password
```

**Manual run**
```bash
python3 scripts/build.py
SECRET_KEY=change-me ADMIN_PASSWORD=choose-a-strong-one PORT=8000 python3 -m src.server
```

**Configuration**

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | auto in `DATA_DIR` | Session signing key; generated once and stored if unset |
| `ADMIN_PASSWORD` | random, one-time file | Applied on every boot when set; otherwise a random password is printed once and saved privately as `DATA_DIR/admin-password.txt` |
| `DATA_DIR` | `./data` | SQLite data directory (mounted at `/data` in Docker) |
| `PORT` | `8000` | Listening port |

**Deploy**
```bash
docker build -t play-the-game .
docker run -d -p 8000:8000 -v ptgdata:/data \
  -e SECRET_KEY=$(openssl rand -hex 32) -e ADMIN_PASSWORD=choose-a-strong-one \
  play-the-game
```
Health check: `GET /healthz`.

---

<sub>ساخته‌شده با ❤️ توسط انجمن علمی علوم کامپیوتر · دانشگاه ملایر</sub>
