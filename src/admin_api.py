# -*- coding: utf-8 -*-
"""
API و صفحهٔ پنل ادمین — همهٔ مدیریت سایت از اینجا.

قابلیت‌ها:
  • انتخاب یک یا چند بازی به ترتیب، همراه زبان/سطح/زمان/شیلد/جایزه/مرحله
  • زمان‌بندی خودکار مرحله با ساعت تهران و بازهٔ بازبودن تا ۳۰ روز
  • باز/بسته‌کردن دستی + شمارش معکوس واقعی روی صفحهٔ اول
  • مدیریت بازیکن‌ها: مسدود/آزاد، آزادکردن شمارهٔ دانشجویی، بازنشانی رمز، حذف
  • کنترل رتبه: اصلاح امتیاز/برد، حذف نتیجهٔ تکی، پاک‌کردن همهٔ نتایج، CSV و بکاپ
  • دریافت و رسیدگی به پیشنهادها و گزارش باگ‌ها در پنل مدیریت
  • تنظیمات : عنوان سایت، باز/بستهٔ ثبت‌نام، رشته‌های تحصیلی، رمز ادمین
  • گزارش عملیات (audit)
"""
from __future__ import annotations

import csv
import hashlib
import html
import io
import json
import re
import secrets
import time
from pathlib import Path
from urllib.parse import parse_qs

from src import antifraud, auth, state
from src.passwords import hash_password, password_problem, verify_password

SHARED_THEME_CSS = (Path(__file__).resolve().with_name("theme.css")).read_text(encoding="utf-8")
SHARED_MASCOT_JS = (Path(__file__).resolve().with_name("mascot.js")).read_text(encoding="utf-8")

REWARD_TYPES = {
    "recharge_code": "کد شارژ",
    "educational_subscription": "اشتراک آموزشی",
    "ebook": "کتاب الکترونیکی",
    "digital_certificate": "گواهی دیجیتال",
    "special_badge": "نشان ویژه",
    "mentoring_session": "جلسهٔ منتورینگ",
    "discount_code": "کد تخفیف",
    "other": "سایر",
}
REWARD_STATUSES = {"awarded", "redeemed", "expired", "cancelled"}
DELIVERY_STATUSES = {"pending", "delivered"}
REWARD_KINDS = {"win", "occasion", "gift", "other"}
REWARD_ICON_IDS = {"gift", "award", "spark", "target", "birthday", "star", "diamond", "gamepad"}
LEGACY_REWARD_ICON_NAMES = {
    "\U0001f381": "gift", "\U0001f3c6": "award", "\u2728": "spark",
    "\U0001f3af": "target", "\U0001f382": "birthday", "\U0001f31f": "star",
    "\U0001f48e": "diamond", "\U0001f3ae": "gamepad",
}

# ---------------------------------------------------------------- صفحهٔ پنل
def _choice_markup(control_id: str, label: str, options: list[tuple[str, str]], default: str = "") -> str:
    safe_options = html.escape(json.dumps(options, ensure_ascii=False, separators=(",", ":")), quote=True)
    safe_id = html.escape(control_id, quote=True)
    safe_label = html.escape(label, quote=True)
    safe_default = html.escape(default, quote=True)
    return (f'<div id="{safe_id}" class="ptg-admin-choice" data-ptg-choice '
            f'data-label="{safe_label}" data-options="{safe_options}" '
            f'data-value="{safe_default}" data-default-value="{safe_default}"></div>')


ADMIN_HTML = r'''<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#f3f5f7" id="ptg-theme-color">
<script>
(() => {
  const themes = ["candy-robot", "mint-playground", "lavender-dream", "sky-quest", "peach-soda", "forest-buddy", "midnight-mascot", "royal-game", "galaxy-violet", "night-emerald", "charcoal-rose"];
  const darkThemes = new Set(["midnight-mascot", "galaxy-violet", "night-emerald", "charcoal-rose"]);
  const themeColors = { "midnight-mascot": "#111827", "galaxy-violet": "#18152b", "night-emerald": "#102522", "charcoal-rose": "#211c23" };
  const legacy = { brand: "candy-robot", violet: "lavender-dream", ocean: "sky-quest", mint: "mint-playground", sunset: "peach-soda" };
  let theme = "candy-robot";
  try {
    const saved = localStorage.getItem("ptg.theme");
    if (themes.includes(saved)) theme = saved;
    else if (legacy[saved]) theme = legacy[saved];
    else if (localStorage.getItem("ptg.appearance") === "dark") theme = "midnight-mascot";
  } catch {}
  const root = document.documentElement;
  root.dataset.ptgTheme = theme;
  root.dataset.ptgAppearance = darkThemes.has(theme) ? "dark" : "light";
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.content = themeColors[theme] || "#fff8fc";
})();
</script>
<style id="ptg-shared-theme-css">__PTG_SHARED_THEME_CSS__</style>
<title>پنل مدیریت — PLAY THE GAME</title>
<link rel="stylesheet" href="/admin.css">
<link rel="stylesheet" href="/choice-control.css">
</head>
<body class="admin-page">
<div id="ptg-admin-root">
<section id="admin-login" class="admin-login" aria-labelledby="admin-login-title" hidden>
  <form id="admin-login-form" class="admin-login-card" autocomplete="on">
    <div class="mark sm admin-mascot" data-ptg-mascot-slot data-ptg-mascot-class="ptg-admin-robot" data-ptg-mascot-pose="wave" data-ptg-mascot-prop="badge" data-ptg-mascot-section="admin-login" aria-hidden="true"></div>
    <div class="admin-access-toolbar"><p class="admin-kicker">ADMIN ACCESS</p></div>
    <h1 id="admin-login-title">ورود برگزارکننده</h1>
    <p class="hint">این درگاه فقط برای مدیریت مسابقه است؛ صفحهٔ بازیکنان جدا می‌ماند.</p>
    <label for="admin-login-password">رمز عبور ادمین</label>
    <input id="admin-login-password" name="password" type="password" autocomplete="current-password" dir="ltr" required>
    <p id="admin-login-status" role="status" aria-live="polite"></p>
    <button class="btn primary" type="submit">ورود به پنل مدیریت</button>
    <footer class="ptg-site-footer"><span><b>PLAY THE GAME</b></span><span>انجمن علمی علوم کامپیوتر · دانشگاه ملایر</span></footer>
  </form>
</section>
<section id="panel" class="panel" hidden>
  <header class="topbar">
    <div class="brand">
      <div class="mark sm admin-mascot" data-ptg-mascot-slot data-ptg-mascot-class="ptg-admin-robot" data-ptg-mascot-pose="present" data-ptg-mascot-prop="trophy" data-ptg-mascot-section="admin-brand" aria-hidden="true"></div>
      <div><b>PLAY THE GAME</b><span>پنل برگزارکننده</span></div>
    </div>
    <nav class="tabs">
      <button data-tab="dash" class="on">داشبورد</button>
      <button data-tab="stage">مدیریت بازی‌ها</button>
      <button data-tab="players">بازیکن‌ها</button>
      <button data-tab="rewards">جایزه‌ها</button>
      <button data-tab="feedback">بازخوردها</button>
      <button data-tab="results">نتایج</button>
      <button data-tab="anticheat">ضدتقلب</button>
      <button data-tab="settings">تنظیمات</button>
    </nav>
    <div class="acts">
      <div id="admin-tehran-clock" class="admin-clock" role="group" aria-label="تاریخ شمسی و ساعت به وقت تهران" aria-live="off">
        <time id="admin-tehran-date"></time><span class="admin-clock-separator" aria-hidden="true"></span>
        <span class="admin-clock-label">ساعت</span><time id="admin-tehran-time" dir="ltr"></time><span class="admin-clock-zone">تهران</span>
      </div>
      <button id="logout" class="btn danger sm" title="بازگشت به صفحهٔ ورود">خروج از مدیریت</button>
    </div>
  </header>

  <main>
    <!-- داشبورد -->
    <div class="tab on" id="tab-dash">
      <div class="stats" id="stats"></div>
      <div class="grid2">
        <div class="card">
          <div class="card-head"><h2>وضعیت فعلی</h2><span id="state-pill" class="pill">…</span></div>
          <div id="current-info" class="muted">…</div>
        </div>
        <div class="card">
          <div class="card-head"><h2>آخرین فعالیت</h2></div>
          <div id="audit" class="audit"></div>
        </div>
      </div>
    </div>

    <!-- مرحله -->
    <div class="tab" id="tab-stage">
      <div class="card">
        <div class="card-head"><div class="admin-section-title"><span class="admin-kicker">ROUND CONTROL · مسابقهٔ زنده</span><h2>مدیریت بازی‌ها و مسابقه</h2></div></div>
        <div id="save-msg" class="save-status" role="status" aria-live="polite" aria-atomic="true" data-state="idle">در حال دریافت تنظیمات مرحله…</div>
        <div id="stage-editor" hidden>
        <p class="hint">بازی‌های این مرحله را انتخاب کن و با دکمه‌های بالا/پایین ترتیب اجرا را مشخص کن. زبان، سطح، زمان، شیلد و جایزه هم از همین‌جا تنظیم می‌شوند.</p>
        <div class="form-cols">
          <div class="field"><label>عنوان مرحله</label><input id="f-title" maxlength="60" placeholder="مرحلهٔ ۱ — مرتب‌سازی"></div>
          <div class="field"><label>شمارهٔ مرحله</label><input id="f-stage" type="number" min="1" value="1"></div>
          <fieldset class="field game-picker">
            <legend>بازی‌های مرحله و ترتیب اجرا</legend>
            <div id="f-games" class="game-checks" aria-label="انتخاب و ترتیب بازی‌های مرحله"></div>
            <p class="hint">هر بازی را لازم داری انتخاب کن؛ ترتیب انتخابی دقیقاً ترتیب اجرای بازیکن‌هاست. برای تغییر ترکیب، دست‌کم یک بازی نگه دار.</p>
          </fieldset>
          <div class="field"><label for="f-lang">زبان کد</label>@@PTG_CHOICE_f-lang@@</div>
          <div class="field"><label for="f-level">سطح</label>@@PTG_CHOICE_f-level@@</div>
          <div class="field"><label>مدت شمارش معکوس (ثانیه)</label><input id="f-time" type="number" min="10" max="60" value="30"></div>
          <div class="field"><label>تعداد شیلد / خطای مجاز</label><input id="f-shields" type="number" min="0" max="3" value="1"><small class="hint">در بازی‌هایی که پاسخ نادرست را جریمه می‌کنند اعمال می‌شود؛ بعضی بازی‌ها امکان تلاش دوباره دارند و شیلد مصرف نمی‌کنند.</small></div>
          <div class="field"><label>پاداش زمان برای پیشرفت تازه (ثانیه)</label><input id="f-bonus" type="number" min="0" max="6" value="2"><small class="hint">به ازای هر پیشرفت تازه‌ای که سرور تأیید کند؛ زمان کل هر دور حداکثر ۶۰ ثانیه است.</small></div>
        </div>

        <hr>
        <h3>زمان‌بندی</h3>
        <div class="seg" id="sched-seg">
          <button type="button" data-mode="manual" class="on">دستی (همین حالا باز کنم)</button>
          <button type="button" data-mode="auto">خودکار (تاریخ و ساعت تهران)</button>
        </div>
        <div class="form-cols" id="sched-auto" hidden>
          <div class="field"><label for="f-start">شروع به وقت تهران</label><input id="f-start" type="datetime-local" step="60"></div>
          <div class="field"><label for="f-window">مدت بازبودن</label>
            <div class="schedule-duration-control">
              <input id="f-window" type="number" min="1" max="720" step="1" value="24" inputmode="numeric" dir="ltr" aria-label="مقدار مدت بازبودن">
              @@PTG_CHOICE_f-window-unit@@
            </div>
            <small class="hint">۲۴، ۴۸ و ۷۲ ساعت در دسترس است؛ حداکثر بازه ۳۰ روز است.</small>
          </div>
          <p id="f-schedule-preview" class="save-status schedule-window-preview" role="status" aria-live="polite" data-state="idle">زمان شروع و مدت را وارد کن تا پنجرهٔ دقیق مسابقه به وقت تهران نمایش داده شود.</p>
        </div>

        <div class="row">
          <button class="btn primary" id="btn-save">ذخیره</button>
          <button class="btn ghost" id="btn-open">باز کردن الان</button>
          <button class="btn danger" id="btn-close">بستن</button>
        </div>
        <p class="hint">برای مسابقهٔ جدید، شمارهٔ مرحله را افزایش بده. در حالت دستی ابتدا ذخیره کن و سپس «باز کردن الان» را بزن.</p>
        </div>
        <p id="stage-note" class="hint"></p>
      </div>
    </div>

    <!-- بازیکن‌ها -->
    <div class="tab" id="tab-players">
      <div class="card">
        <div class="card-head">
          <h2>بازیکن‌ها</h2>
          <button type="button" id="btn-purge-participants" class="btn danger sm" title="پاک‌سازی حساب‌ها و داده‌های شرکت‌کنندگان؛ تنظیمات و حساب ادمین باقی می‌مانند" disabled>پاک‌سازی کاربران…</button>
          <input id="pl-search" class="search" placeholder="جست‌وجو…">
        </div>
        <p class="hint">برای آماده‌سازی مسابقه، حساب‌ها و داده‌های وابسته را یک‌جا پاک کن؛ جزئیات و تأیید نهایی در پنجرهٔ بعدی نمایش داده می‌شود.</p>
        <p id="participant-purge-access" class="hint" role="status" aria-live="polite">در حال بررسی وضعیت مرحله؛ پاک‌سازی تا تأیید سرور غیرفعال است.</p>
        <div class="table-wrap">
          <table id="pl-table">
            <thead><tr><th>#</th><th>نام</th><th>کاربری</th><th>دانشجویی</th><th>تلفن همراه</th><th>مقطع تحصیلی</th><th>رشته / حوزه</th><th>مسابقه</th><th>بهترین</th><th>جوایز</th><th>عملیات</th></tr></thead>
            <tbody></tbody>
          </table>
        </div>
        <div class="pager" id="players-pager"><button type="button" id="pl-prev" class="btn ghost sm">قبلی</button><span id="pl-pageinfo"></span><button type="button" id="pl-next" class="btn ghost sm">بعدی</button></div>
      </div>
    </div>

    <!-- جایزه‌ها -->
    <div class="tab" id="tab-rewards">
      <div class="grid2">
        <div class="card">
          <div class="card-head"><h2>اهدا و تخصیص جایزه</h2></div>
          <p class="hint">به بازیکن‌های انتخاب‌شده، رتبه‌های اول تا سوم، یا برندهٔ قرعه‌کشی بین ۱۰ نفر اول جایزه بده.</p>
          <form id="reward-award-form">
            <div class="field"><label for="reward-target">روش تخصیص</label>
              @@PTG_CHOICE_reward-target@@
            </div>
            <div class="field" id="reward-stage-wrap" hidden><label for="reward-stage">مرحلهٔ رتبه‌بندی</label>@@PTG_CHOICE_reward-stage@@</div>
            <div class="field" id="reward-rank-wrap" hidden><label for="reward-rank">رتبه</label>
              @@PTG_CHOICE_reward-rank@@
            </div>
            <div id="reward-player-picker-wrap">
              <div class="field"><label for="reward-player-search">جست‌وجوی بازیکن برای اهدا</label><input id="reward-player-search" type="search" autocomplete="off" placeholder="نام، نام کاربری یا شمارهٔ دانشجویی"></div>
              <div class="reward-picker-actions"><button type="button" id="reward-player-select-page" class="btn ghost sm">انتخاب بازیکن‌های این صفحه</button><span id="reward-selected-count" aria-live="polite">۰ بازیکن انتخاب شده</span></div>
              <div id="reward-player-picker" class="reward-player-picker" role="group" aria-label="انتخاب بازیکنان برای دریافت جایزه"><p class="hint">در حال دریافت بازیکن‌ها…</p></div>
              <div class="pager" id="reward-candidates-pager"><button type="button" id="reward-candidates-prev" class="btn ghost sm">قبلی</button><span id="reward-candidates-pageinfo"></span><button type="button" id="reward-candidates-next" class="btn ghost sm">بعدی</button></div>
            </div>
            <div class="form-cols">
              <div class="field"><label for="reward-award-kind">مناسبت</label>@@PTG_CHOICE_reward-award-kind@@</div>
              <div class="field"><label for="reward-award-type">نوع جایزه</label>@@PTG_CHOICE_reward-award-type@@</div>
              <div class="field"><label for="reward-award-title">عنوان جایزه</label><input id="reward-award-title" maxlength="80" required placeholder="مثلاً اشتراک یک‌ماهه"></div>
              <div class="field"><label for="reward-award-value">ارزش، کد یا لینک امن</label><input id="reward-award-value" maxlength="1000" autocomplete="off" placeholder="اختیاری؛ فقط به دریافت‌کننده نمایش داده می‌شود"></div>
              <div class="field"><label for="reward-award-message">پیام همراه</label><textarea id="reward-award-message" maxlength="500" rows="3" placeholder="توضیح کوتاه برای دریافت‌کننده"></textarea></div>
              <div class="field"><label for="reward-award-status">وضعیت جایزه</label>@@PTG_CHOICE_reward-award-status@@</div>
              <div class="field"><label for="reward-award-delivery">وضعیت تحویل</label>@@PTG_CHOICE_reward-award-delivery@@</div>
            </div>
            <p id="reward-award-feedback" class="save-status" role="status" aria-live="polite"></p>
            <button type="submit" id="reward-award-submit" class="btn primary">ثبت جایزه</button>
          </form>
        </div>
        <div class="card">
          <div class="card-head"><h2>تعریف رتبه و قرعه‌کشی</h2></div>
          <p class="hint">رتبه‌ها از مجموع نتایج همان مرحله به‌دست می‌آیند. قرعه‌کشی با انتخاب تصادفی امن از میان حداکثر ۱۰ بازیکن برتر انجام می‌شود.</p>
          <div class="reward-rank-help"><p><b>۱</b> · رتبهٔ اول</p><p><b>۲</b> · رتبهٔ دوم</p><p><b>۳</b> · رتبهٔ سوم</p><p>قرعه‌کشی یک برنده از ۱۰ نفر اول</p></div>
          <p class="hint">روش را از فهرست «روش تخصیص» انتخاب کن؛ سپس مرحله و در صورت نیاز رتبه را مشخص و مشخصات جایزه را ثبت کن.</p>
        </div>
      </div>
      <div class="card">
        <div class="card-head"><h2>فهرست جوایز</h2></div>
        <div class="results-filters" aria-label="جست‌وجو و فیلتر جوایز">
          <label for="admin-rewards-search">جست‌وجو<input id="admin-rewards-search" type="search" autocomplete="off" placeholder="جایزه یا بازیکن"></label>
          <label for="admin-rewards-status-filter">وضعیت جایزه@@PTG_CHOICE_admin-rewards-status-filter@@</label>
          <label for="admin-rewards-delivery-filter">وضعیت تحویل@@PTG_CHOICE_admin-rewards-delivery-filter@@</label>
        </div>
        <div class="table-wrap"><table id="admin-rewards-table"><thead><tr><th>بازیکن</th><th>جایزه / نوع</th><th>ارزش</th><th>وضعیت</th><th>تحویل</th><th>تاریخ اهدا</th><th>عملیات</th></tr></thead><tbody></tbody></table></div>
        <div class="pager" id="admin-rewards-pager"><button type="button" id="admin-rewards-prev" class="btn ghost sm">قبلی</button><span id="admin-rewards-pageinfo"></span><button type="button" id="admin-rewards-next" class="btn ghost sm">بعدی</button></div>
      </div>
    </div>

    <!-- بازخوردها -->
    <div class="tab" id="tab-feedback">
      <div class="card">
        <div class="card-head">
          <div><h2>انتقادها و پیشنهادها</h2><p class="hint">پیام‌های کاربران اینجا مستقیم به برگزارکننده می‌رسند.</p></div>
          @@PTG_CHOICE_feedback-filter@@
        </div>
        <div id="feedback-list" class="feedback-list"><p class="hint">در حال دریافت پیام‌ها…</p></div>
        <div class="pager" id="feedback-pager"><button type="button" id="feedback-prev" class="btn ghost sm">قبلی</button><span id="feedback-pageinfo"></span><button type="button" id="feedback-next" class="btn ghost sm">بعدی</button></div>
      </div>
    </div>

    <!-- نتایج -->
    <div class="tab" id="tab-results">
      <div class="card">
        <div class="card-head">
          <h2>نتایج</h2>
          <button class="btn danger sm" id="btn-clear-results">پاک‌کردن همهٔ نتایج</button>
          <button class="btn ghost sm" id="btn-csv">دریافت CSV</button>
          <button class="btn ghost sm" id="btn-backup" title="دانلود کل دیتابیس — برای پشتیبان‌گیری">دانلود پشتیبان</button>
        </div>
        <div class="results-filters" aria-label="فیلتر نتایج">
          <label for="res-search">جست‌وجوی بازیکن<input id="res-search" type="search" autocomplete="off" placeholder="نام، نام کاربری یا شمارهٔ دانشجویی"></label>
          <label for="res-stage-filter">مرحله
            @@PTG_CHOICE_res-stage-filter@@
          </label>
          <label for="res-flag-filter">پرچم
            @@PTG_CHOICE_res-flag-filter@@
          </label>
        </div>
        <div class="table-wrap">
          <table id="res-table">
            <thead><tr><th>شناسه</th><th>نام</th><th>کاربری</th><th>رشته</th><th>مرحله / بازی</th><th>خط‌ها</th><th>امتیاز</th><th>وضعیت</th><th>زمان باقی‌مانده</th><th>مدت بازی</th><th>پرچم</th><th>عملیات</th></tr></thead>
            <tbody></tbody>
          </table>
        </div>
        <div class="pager" id="results-pager"><button type="button" id="res-prev" class="btn ghost sm">قبلی</button><span id="res-pageinfo"></span><button type="button" id="res-next" class="btn ghost sm">بعدی</button></div>
      </div>
    </div>

    <!-- بازبینی پرچم‌های ضدتقلب -->
    <div class="tab" id="tab-anticheat">
      <div class="card">
        <div class="card-head">
          <div><h2>بررسی نتایج پرچم‌دار</h2><p class="hint">پرچم فقط نشانهٔ نیاز به بررسی است؛ با «تأیید نتیجه» پرچم برداشته می‌شود و خود نتیجه می‌ماند.</p></div>
          <span id="anticheat-count" class="badge flag" role="status" aria-live="polite">در حال دریافت…</span>
        </div>
        <div id="anticheat-list" class="flag-review-list" aria-live="polite"><p class="hint">در حال دریافت نتایج پرچم‌دار…</p></div>
        <div class="pager" id="anticheat-pager" hidden>
          <button type="button" id="anticheat-prev" class="btn ghost sm">قبلی</button>
          <span id="anticheat-pageinfo"></span>
          <button type="button" id="anticheat-next" class="btn ghost sm">بعدی</button>
        </div>
      </div>
    </div>

    <!-- تنظیمات -->
    <div class="tab" id="tab-settings">
      <div class="grid2">
        <div class="card">
          <h2>تنظیمات سایت</h2>
          <div class="field"><label>عنوان سایت</label><input id="s-title" maxlength="80"></div>
          <div class="field"><label>زیرعنوان</label><input id="s-sub" maxlength="160"></div>
          <label class="check"><input id="s-reg" type="checkbox"> ثبت‌نام باز باشد</label>
          <div class="field"><label>رشته‌های تحصیلی (هر خط یکی)</label><textarea id="s-majors" rows="7"></textarea></div>
          <button class="btn primary" id="btn-save-settings">ذخیرهٔ تنظیمات</button>
          <p id="settings-save-status" class="save-status" role="status" aria-live="polite" aria-atomic="true" data-state="idle">پس از دریافت تنظیمات، وضعیت ذخیره اینجا نمایش داده می‌شود.</p>
        </div>
        <div class="card">
          <h2>رمز ادمین</h2>
          <form id="pw-form">
            <div class="field"><label>رمز فعلی</label><input id="pw-old" type="password" dir="ltr"></div>
            <div class="field"><label>رمز جدید</label><input id="pw-new" type="password" dir="ltr"></div>
            <div class="field"><label>تکرار رمز جدید</label><input id="pw-new2" type="password" dir="ltr"></div>
            <button class="btn primary" type="submit">تغییر رمز</button>
          </form>
          <p class="hint">اگر رمز فعلی را نداری، `ADMIN_PASSWORD` را در تنظیمات استقرار عوض کن و سرویس را راه‌اندازی مجدد کن؛ یا اسکریپت بازیابی را روی همان سرور اجرا کن. رمز تازه در فایل خصوصی `admin-password.txt` کنار دیتابیس ذخیره می‌شود؛ پس از تغییر موفق رمز، فایل خودکار حذف می‌شود. دیتابیس پایدار را حذف نکن.</p>
        </div>
      </div>
    </div>
  </main>
  <footer class="ptg-site-footer"><span><b>PLAY THE GAME</b></span><span>انجمن علمی علوم کامپیوتر · دانشگاه ملایر</span></footer>

  <dialog id="result-editor" class="result-editor" aria-labelledby="result-edit-title">
    <form id="result-edit-form">
      <h2 id="result-edit-title">اصلاح نتیجه و رتبه</h2>
      <p id="result-edit-player" class="hint"></p>
      <div class="field"><label for="result-edit-score">امتیاز (۰ تا ۱٬۰۰۰٬۰۰۰)</label><input id="result-edit-score" type="number" min="0" max="1000000" step="1" inputmode="numeric" dir="ltr" required></div>
      <div class="field"><label for="result-edit-outcome">نوع پایان دور</label>@@PTG_CHOICE_result-edit-outcome@@</div>
      <div class="field"><label for="result-edit-reason">دلیل اصلاح (اجباری)</label><textarea id="result-edit-reason" maxlength="300" rows="3" required placeholder="دلیل قابل‌فهم برای سابقهٔ حسابرسی"></textarea></div>
      <p id="result-edit-status" class="save-status" role="status" aria-live="polite"></p>
      <div class="row"><button type="button" id="result-edit-cancel" class="btn ghost">انصراف</button><button type="submit" class="btn primary">ذخیرهٔ رتبه</button></div>
    </form>
  </dialog>
  <dialog id="results-reset-dialog" class="manage-editor purge-editor" aria-labelledby="results-reset-title">
    <div class="manage-head"><div><span class="kicker">RESULT RESET · عملیات برگشت‌ناپذیر</span><h2 id="results-reset-title">پاک‌کردن نتایج مسابقه</h2></div><button type="button" class="manage-close" id="results-reset-close" aria-label="بستن">×</button></div>
    <p id="results-reset-summary" class="purge-warning" role="status"></p>
    <p class="hint">حساب بازیکن‌ها باقی می‌ماند. دورهای پایان‌یافته و پرچم‌های مربوط به نتایج همین محدوده حذف می‌شوند؛ دور فعال دست‌نخورده می‌ماند.</p>
    <form id="results-reset-form">
      <div class="field"><label for="results-reset-stage">محدودهٔ پاک‌سازی</label>@@PTG_CHOICE_results-reset-stage@@</div>
      <div class="field"><label for="results-reset-confirm">برای تأیید، دقیقاً عبارت <b dir="ltr">حذف نتایج</b> را وارد کن</label><input id="results-reset-confirm" type="text" autocomplete="off" spellcheck="false" required></div>
      <p id="results-reset-status" class="save-status" role="status" aria-live="polite"></p>
      <div class="row"><button type="button" id="results-reset-cancel" class="btn ghost">انصراف</button><button type="submit" id="results-reset-submit" class="btn danger" disabled>پاک‌کردن نتایج</button></div>
    </form>
  </dialog>
  <dialog id="reward-edit-dialog" class="manage-editor" aria-labelledby="reward-edit-title">
    <div class="manage-head"><div><span class="kicker">REWARD DETAILS</span><h2 id="reward-edit-title">ویرایش جایزه</h2></div><button type="button" class="manage-close" id="reward-edit-close" aria-label="بستن">×</button></div>
    <p id="reward-edit-recipient" class="hint"></p>
    <form id="reward-edit-form">
      <input id="reward-edit-id" type="hidden">
      <div class="form-cols">
        <div class="field"><label for="reward-edit-kind">مناسبت</label>@@PTG_CHOICE_reward-edit-kind@@</div>
        <div class="field"><label for="reward-edit-type">نوع جایزه</label>@@PTG_CHOICE_reward-edit-type@@</div>
        <div class="field"><label for="reward-edit-title-input">عنوان</label><input id="reward-edit-title-input" maxlength="80" required></div>
        <div class="field"><label for="reward-edit-value">ارزش، کد یا لینک</label><input id="reward-edit-value" maxlength="1000" autocomplete="off"></div>
        <div class="field"><label for="reward-edit-message">پیام</label><textarea id="reward-edit-message" maxlength="500" rows="3"></textarea></div>
        <div class="field"><label for="reward-edit-status">وضعیت جایزه</label>@@PTG_CHOICE_reward-edit-status@@</div>
        <div class="field"><label for="reward-edit-delivery">وضعیت تحویل</label>@@PTG_CHOICE_reward-edit-delivery@@</div>
      </div>
      <p id="reward-edit-feedback" class="save-status" role="status" aria-live="polite"></p>
      <div class="row"><button type="button" id="reward-edit-cancel" class="btn ghost">انصراف</button><button type="submit" class="btn primary">ذخیرهٔ تغییرات</button></div>
    </form>
  </dialog>
  <dialog id="player-rewards-editor" class="manage-editor" aria-labelledby="reward-editor-title">
    <div class="manage-head"><div><span class="kicker">PLAYER REWARDS</span><h2 id="reward-editor-title">هدیه و جایزهٔ بازیکن</h2></div><button type="button" class="manage-close" id="reward-editor-close" aria-label="بستن">×</button></div>
    <p id="reward-editor-player" class="hint"></p>
    <form id="player-reward-form">
      <input id="reward-player-id" type="hidden">
      <div class="form-cols">
        <div class="field"><label for="reward-kind">مناسبت</label>@@PTG_CHOICE_reward-kind@@</div>
        <div class="field"><label for="reward-icon">نشان هدیه</label>@@PTG_CHOICE_reward-icon@@</div>
        <div class="field"><label for="reward-title">عنوان</label><input id="reward-title" maxlength="60" required placeholder="مثلاً قهرمان مرحلهٔ الگوریتم"></div>
        <div class="field"><label for="reward-message">پیام همراه</label><textarea id="reward-message" maxlength="320" rows="3" placeholder="پیام تبریک یا توضیح هدیه"></textarea></div>
      </div>
      <p id="reward-form-status" class="save-status" role="status" aria-live="polite"></p>
      <div class="row"><button type="button" class="btn ghost" id="reward-form-cancel">بستن</button><button type="submit" class="btn primary">ثبت جایزه</button></div>
    </form>
    <hr><h3>جوایز ثبت‌شده</h3><div id="player-rewards-list" class="admin-rewards-list"><p class="hint">در حال بارگیری…</p></div>
    <div class="pager" id="player-rewards-pager" hidden><button type="button" id="player-rewards-prev" class="btn ghost sm">قبلی</button><span id="player-rewards-pageinfo"></span><button type="button" id="player-rewards-next" class="btn ghost sm">بعدی</button></div>
  </dialog>
  <dialog id="player-password-editor" class="manage-editor" aria-labelledby="player-password-title">
    <div class="manage-head"><div><span class="kicker">ACCOUNT ACCESS</span><h2 id="player-password-title">تنظیم رمز تازه</h2></div><button type="button" class="manage-close" id="player-password-close" aria-label="بستن">×</button></div>
    <p id="player-password-name" class="hint"></p>
    <form id="player-password-form">
      <input id="player-password-id" type="hidden">
      <div class="field"><label for="player-password-new">رمز عبور تازه</label><input id="player-password-new" type="password" autocomplete="new-password" dir="ltr" minlength="8" required></div>
      <div class="field"><label for="player-password-confirm">تکرار رمز تازه</label><input id="player-password-confirm" type="password" autocomplete="new-password" dir="ltr" minlength="8" required></div>
      <p id="player-password-status" class="save-status" role="status" aria-live="polite"></p>
      <div class="row"><button type="button" class="btn ghost" id="player-password-cancel">انصراف</button><button type="submit" class="btn primary">ذخیرهٔ رمز</button></div>
    </form>
  </dialog>
  <dialog id="player-purge-dialog" class="manage-editor purge-editor" aria-labelledby="player-purge-title">
    <div class="manage-head"><div><span class="kicker">CONTEST RESET · عملیات برگشت‌ناپذیر</span><h2 id="player-purge-title">پاک‌سازی همهٔ اطلاعات شرکت‌کنندگان</h2></div><button type="button" class="manage-close" id="player-purge-close" aria-label="بستن">×</button></div>
    <p class="purge-warning" role="note">این عملیات اطلاعات را از دیتابیس فعال حذف می‌کند؛ فایل دیتابیس را پاک یا جایگزین نمی‌کند.</p>
    <p>موارد زیر برای همهٔ شرکت‌کنندگان پاک می‌شوند:</p>
    <ul class="purge-items"><li>حساب‌ها و اطلاعات پروفایل</li><li>نتایج، دورهای بازی و پرچم‌های ضدتقلب</li><li>هدایا و جوایز</li><li>همهٔ پیام‌های بازخورد</li></ul>
    <p class="hint">تنظیمات سایت و مرحله، رمز ادمین و گزارش فعالیت ادمین باقی می‌مانند. برای محافظت از مسابقه، ابتدا مرحلهٔ فعال را ببند و پیش از پاک‌سازی از بکاپ بگیر.</p>
    <p id="player-purge-stage-status" class="save-status" role="status" aria-live="polite" hidden></p>
    <form id="player-purge-form">
      <div class="field"><label for="player-purge-confirm">برای تأیید، عبارت <b dir="ltr">حذف همه</b> را وارد کن</label><input id="player-purge-confirm" type="text" autocomplete="off" spellcheck="false" required></div>
      <p id="player-purge-status" class="save-status" role="status" aria-live="polite">تا پیش از تأیید نهایی هیچ داده‌ای تغییر نمی‌کند.</p>
      <div class="row"><button type="button" id="player-purge-cancel" class="btn ghost">انصراف</button><button type="submit" id="player-purge-submit" class="btn danger" disabled>پاک‌سازی اطلاعات</button></div>
    </form>
  </dialog>
</section>
</div>

<script id="ptg-mascot-runtime">__PTG_MASCOT_RUNTIME__</script>
<script src="/choice-control.js"></script>
<script src="/admin.js"></script>
</body>
</html>'''

ADMIN_CHOICE_DEFS = {
    "f-lang": ("زبان کد", [("js", "JavaScript"), ("py", "Python"), ("cpp", "C++"), ("java", "Java")], "js"),
    "f-level": ("سطح", [("1", "آسان"), ("2", "متوسط"), ("3", "سخت")], "2"),
    "f-window-unit": ("واحد مدت بازبودن", [("minutes", "دقیقه"), ("hours", "ساعت"), ("days", "روز"), ("seconds", "ثانیه")], "hours"),
    "reward-target": ("روش تخصیص", [("players", "بازیکن‌های انتخاب‌شده"), ("rank", "رتبهٔ مشخص (۱ تا ۳)"), ("raffle", "قرعه‌کشی از ۱۰ نفر اول")], "players"),
    "reward-stage": ("مرحلهٔ رتبه‌بندی", [], ""),
    "reward-rank": ("رتبه", [("1", "رتبهٔ اول"), ("2", "رتبهٔ دوم"), ("3", "رتبهٔ سوم")], "1"),
    "reward-award-kind": ("مناسبت", [("win", "برد مسابقه"), ("occasion", "مناسبت"), ("gift", "هدیه"), ("other", "سایر")], "gift"),
    "reward-award-type": ("نوع جایزه", [("recharge_code", "کد شارژ"), ("educational_subscription", "اشتراک آموزشی"), ("ebook", "کتاب الکترونیکی"), ("digital_certificate", "گواهی دیجیتال"), ("special_badge", "نشان ویژه"), ("mentoring_session", "جلسهٔ منتورینگ"), ("discount_code", "کد تخفیف"), ("other", "سایر")], "recharge_code"),
    "reward-award-status": ("وضعیت جایزه", [("awarded", "اهداشده"), ("redeemed", "استفاده‌شده"), ("expired", "منقضی‌شده"), ("cancelled", "لغوشده")], "awarded"),
    "reward-award-delivery": ("وضعیت تحویل", [("pending", "در انتظار تحویل"), ("delivered", "تحویل‌شده")], "pending"),
    "admin-rewards-status-filter": ("فیلتر وضعیت جایزه", [("", "همه"), ("awarded", "اهداشده"), ("redeemed", "استفاده‌شده"), ("expired", "منقضی‌شده"), ("cancelled", "لغوشده")], ""),
    "admin-rewards-delivery-filter": ("فیلتر وضعیت تحویل", [("", "همه"), ("pending", "در انتظار تحویل"), ("delivered", "تحویل‌شده")], ""),
    "feedback-filter": ("فیلتر وضعیت پیام‌ها", [("", "همهٔ پیام‌ها"), ("new", "جدید"), ("read", "خوانده‌شده"), ("done", "رسیدگی‌شده")], ""),
    "res-stage-filter": ("فیلتر مرحله", [("all", "همهٔ مراحل")], "all"),
    "res-flag-filter": ("پرچم نتیجه", [("all", "همهٔ نتایج"), ("flagged", "پرچم‌دار"), ("unflagged", "بدون پرچم")], "all"),
    "result-edit-outcome": ("نوع پایان دور", [("win", "برد"), ("loss", "باخت"), ("timeout", "اتمام زمان"), ("quit", "خروج بازیکن"), ("partial", "پایان بدون برد/باخت")], "win"),
    "results-reset-stage": ("محدودهٔ پاک‌سازی", [("all", "همهٔ مراحل")], "all"),
    "reward-edit-kind": ("مناسبت", [("win", "برد مسابقه"), ("occasion", "مناسبت"), ("gift", "هدیه"), ("other", "سایر")], "win"),
    "reward-edit-type": ("نوع جایزه", [("recharge_code", "کد شارژ"), ("educational_subscription", "اشتراک آموزشی"), ("ebook", "کتاب الکترونیکی"), ("digital_certificate", "گواهی دیجیتال"), ("special_badge", "نشان ویژه"), ("mentoring_session", "جلسهٔ منتورینگ"), ("discount_code", "کد تخفیف"), ("other", "سایر")], "recharge_code"),
    "reward-edit-status": ("وضعیت جایزه", [("awarded", "اهداشده"), ("redeemed", "استفاده‌شده"), ("expired", "منقضی‌شده"), ("cancelled", "لغوشده")], "awarded"),
    "reward-edit-delivery": ("وضعیت تحویل", [("pending", "در انتظار تحویل"), ("delivered", "تحویل‌شده")], "pending"),
    "reward-kind": ("مناسبت", [("win", "برد مسابقه"), ("occasion", "مناسبت"), ("gift", "هدیه"), ("other", "سایر")], "gift"),
    "reward-icon": ("نشان هدیه", [("gift", "جعبهٔ هدیه"), ("award", "جام"), ("spark", "درخشش"), ("target", "هدف"), ("birthday", "تولد"), ("star", "ستاره"), ("diamond", "الماس"), ("gamepad", "بازی")], "gift"),
}
for _choice_id, (_choice_label, _choice_options, _choice_default) in ADMIN_CHOICE_DEFS.items():
    ADMIN_HTML = ADMIN_HTML.replace(
        f"@@PTG_CHOICE_{_choice_id}@@",
        _choice_markup(_choice_id, _choice_label, _choice_options, _choice_default),
    )
if "@@PTG_CHOICE_" in ADMIN_HTML:
    raise RuntimeError("unexpanded organizer choice-control placeholder")

ADMIN_HTML = ADMIN_HTML.replace("__PTG_SHARED_THEME_CSS__", SHARED_THEME_CSS)
ADMIN_HTML = ADMIN_HTML.replace("__PTG_MASCOT_RUNTIME__", SHARED_MASCOT_JS)

_ADMIN_ASSET_DIR = Path(__file__).resolve().parent
_ADMIN_CSS_URL = "/admin.css?v=" + hashlib.sha256((_ADMIN_ASSET_DIR / "admin.css").read_bytes()).hexdigest()[:12]
_ADMIN_JS_URL = "/admin.js?v=" + hashlib.sha256((_ADMIN_ASSET_DIR / "admin.js").read_bytes()).hexdigest()[:12]
ADMIN_HTML = ADMIN_HTML.replace('href="/admin.css"', f'href="{_ADMIN_CSS_URL}"')
ADMIN_HTML = ADMIN_HTML.replace('src="/admin.js"', f'src="{_ADMIN_JS_URL}"')


def panel_fragment() -> str:
    """HTML پنل برای قراردادن در همان صفحهٔ سایت، نه یک سایت جداگانه."""
    start = ADMIN_HTML.index('<section id="panel"')
    marker = '\n</section>\n</div>\n\n<script id="ptg-mascot-runtime">'
    end = ADMIN_HTML.index(marker, start) + len('\n</section>')
    return ADMIN_HTML[start:end]


# ---------------------------------------------------------------- API
def _ip(h) -> str:
    # Keep audit log identities consistent with the server's trusted-proxy policy.
    getter = getattr(h, "_ip", None)
    if callable(getter):
        return getter() or "?"
    return (h.client_address[0] if getattr(h, "client_address", None) else "?")


def _json_body(h) -> dict:
    # H caches the request body so rate-limit identity checks and the route
    # handler consume exactly the same bytes. Keep a fallback for test doubles.
    reader = getattr(h, "_body", None)
    if callable(reader):
        value = reader()
        return value if isinstance(value, dict) else {}
    try:
        n = int(h.headers.get("Content-Length") or 0)
        if n <= 0 or n > 64_000:
            return {}
        v = json.loads(h.rfile.read(n).decode())
        return v if isinstance(v, dict) else {}
    except Exception:
        return {}


def _safe_str(v, n=120) -> str:
    s = str(v or "").replace("<", "").replace(">", "").strip()
    return s[:n]


def _strict_int(value) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        digits = text[1:] if text[:1] in ("+", "-") else text
        if 0 < len(text) <= 20 and digits.isdecimal():
            return int(text)
    return None


def _bounded_page(page: int, total: int, page_size: int) -> int:
    """Clamp stale or malicious page numbers to a representable real offset."""
    size = max(1, int(page_size))
    pages = max(1, (max(0, int(total)) + size - 1) // size)
    return max(1, min(int(page), pages))


# ---------------- وضعیت مرحله ----------------
def configured_games(cfg: dict | None = None) -> list[str]:
    cfg = cfg or state.get_active()
    known = _mode_list()
    raw = cfg.get("games")
    if not isinstance(raw, list) or not raw:
        raw = [cfg.get("mode") or "sort"]
    games = list(dict.fromkeys(str(mode) for mode in raw if str(mode) in known))
    return games or ["sort"]


def stage_view(*, include_progress: bool = False) -> dict:
    cfg = state.get_active()
    games = configured_games(cfg)
    stage_number = max(1, int(cfg.get("stage") or 1))
    view = {
        "mode": games[0], "games": games, "lang": cfg.get("lang", "js"),
        "level": max(1, min(3, int(cfg.get("level") or 2))),
        "time": max(10, min(antifraud.MAX_ROUND_DURATION_S, int(cfg.get("time") or 30))),
        "shields": max(0, min(3, int(cfg.get("shields", 1)))),
        "bonus": max(0, min(6, int(cfg.get("bonus", 2)))),
        "stage": stage_number, "title": cfg.get("title", ""),
        "open": int(cfg.get("open") or 0),
        "start_at": int(cfg.get("start_at") or 0),
        "end_at": int(cfg.get("end_at") or 0),
        "auto": int(cfg.get("auto") or 0),
        "now": int(time.time()),
    }
    if include_progress:
        view["progress"] = state.stage_progress_counts(stage_number)
    return view


def stage_effective(*, include_progress: bool = False) -> dict:
    """
    وضعیت مؤثر با زمان‌بندی:
      • اگر auto و start_at در آینده → بسته ولی «به‌زودی»
      • اگر auto و بین start و end → باز
      • اگر auto و بعد از end → بسته
      • اگر دستی → همان open
    """
    v = stage_view(include_progress=include_progress)
    now = v["now"]
    if v["auto"] and v["start_at"]:
        if now < v["start_at"]:
            v["state"] = "soon"
        elif v["end_at"] and now >= v["end_at"]:
            v["state"] = "closed"
            v["open"] = 0
        else:
            v["state"] = "open"
            v["open"] = 1
    else:
        v["state"] = "open" if v["open"] else "closed"
    v["starts_in"] = max(0, v["start_at"] - now) if v["state"] == "soon" else 0
    return v


def _stage_has_opened(stage_number: int, now: int) -> bool:
    """Read the active stage's existing lifecycle audit without changing stage controls."""
    history = state.recent_audit(1000)
    current_stage = 1
    has_opened = False
    scheduled_start = 0

    for event in reversed(history):
        action = str(event.get("action") or "")
        event_at = int(event.get("at") or 0)
        if action == "stage_save":
            try:
                saved = json.loads(event.get("detail") or "")
                saved_stage = max(1, int(saved.get("stage") or 1))
            except (AttributeError, TypeError, ValueError, json.JSONDecodeError):
                continue
            if saved_stage != current_stage:
                current_stage = saved_stage
                has_opened = False
                scheduled_start = 0
            if scheduled_start and scheduled_start <= event_at:
                has_opened = True
            try:
                auto = int(saved.get("auto") or 0)
                start_at = int(saved.get("start_at") or 0)
                is_open = int(saved.get("open") or 0) == 1
            except (TypeError, ValueError):
                auto = start_at = 0
                is_open = False
            if auto and start_at:
                scheduled_start = start_at
                if start_at <= event_at:
                    has_opened = True
            else:
                scheduled_start = 0
                if is_open:
                    has_opened = True
        elif action == "stage_open":
            has_opened = True
            scheduled_start = 0
        elif action == "stage_close":
            if scheduled_start and scheduled_start <= event_at:
                has_opened = True
            scheduled_start = 0

    if scheduled_start and scheduled_start <= now:
        has_opened = True
    return current_stage == int(stage_number) and has_opened


def stage_public() -> dict:
    """نسخهٔ عمومی (بدون هیچ داده‌ای که بتواند تقلب را آسان کند)."""
    v = stage_effective()
    from src.puzzles import MODE_NAMES
    names = [MODE_NAMES.get(mode, mode) for mode in v["games"]]
    finished = v["state"] == "closed" and _stage_has_opened(v["stage"], v["now"])
    return {
        "stage": v["stage"], "title": v["title"] or f"مرحلهٔ {v['stage']}",
        "mode": v["mode"], "games": v["games"], "games_names": names,
        "mode_name": names[0], "lang": v["lang"], "level": v["level"], "time": v["time"],
        "shields": v["shields"], "bonus": v["bonus"],
        "open": 1 if v["state"] == "open" else 0,
        "state": v["state"], "finished": finished, "starts_in": v["starts_in"],
        "start_at": v["start_at"], "end_at": v["end_at"], "now": v["now"],
    }


# ---------------- ادمین ----------------
def admin_auth_version() -> str:
    """Opaque password-derived version used to revoke all previously issued admin sessions."""
    current_hash = state.get_setting("admin_password_hash") or ""
    return hashlib.sha256(current_hash.encode("utf-8")).hexdigest()


def admin_login(h, ok_valid, body=None) -> None:
    if body is None:
        body = _json_body(h)
    pw = str(body.get("password") or "")
    with state.connect() as con:
        valid = ok_valid(con, verify_password, pw)
    if not valid:
        state.audit("admin", "login_failed", f"ip={_ip(h)}")
        time.sleep(0.4)
        return h._fail("نام کاربری یا رمز عبور اشتباه است", 401)
    token = auth.sign({"kind": "admin", "pv": admin_auth_version()}, 8 * 3600)
    state.audit("admin", "login", _ip(h))
    return h._json({"ok": True, "role": "admin", "token": token, "ttl": 8 * 3600})


def admin_page(h) -> None:
    return h._send(200, ADMIN_HTML.encode("utf-8"), "text/html; charset=utf-8")


def panel(h) -> None:
    return h._send(200, panel_fragment().encode("utf-8"), "text/html; charset=utf-8")


def _audit_view(event: dict) -> dict:
    """Translate stored audit identifiers/details into a readable, safe summary."""
    from src.puzzles import MODE_NAMES
    action = str(event.get("action") or "")
    detail = str(event.get("detail") or "")
    labels = {
        "login": "ورود ادمین", "login_failed": "تلاش ناموفق برای ورود ادمین",
        "login_blocked": "ورود مسدودشده", "stage_save": "ذخیرهٔ تنظیمات مرحله",
        "stage_open": "بازکردن مرحله", "stage_close": "بستن مرحله",
        "player_block": "مسدودکردن بازیکن", "player_unblock": "آزادکردن بازیکن",
        "player_release_sid": "آزادکردن شمارهٔ دانشجویی", "player_delete": "حذف بازیکن",
        "player_reset_password": "بازنشانی رمز بازیکن", "result_flag": "پرچم‌گذاری نتیجه",
        "result_unflag": "تأیید نتیجه (برداشتن پرچم)", "result_delete": "حذف نتیجه",
        "result_update": "اصلاح نتیجه", "results_reset": "پاک‌کردن نتایج",
        "participants_reset": "پاک‌سازی داده‌های شرکت‌کنندگان", "settings_save": "ذخیرهٔ تنظیمات سایت",
        "password_change": "تغییر رمز ادمین", "reward_create": "ثبت جایزه",
        "reward_update": "ویرایش جایزه", "reward_delete": "حذف جایزه",
        "reward_bulk_award": "اهدای گروهی جایزه", "reward_rank_award": "اهدای رتبه‌ای جایزه",
        "reward_raffle_award": "اهدای جایزه با قرعه‌کشی",
        "feedback_delete": "حذف پیام بازخورد", "feedback_status": "به‌روزرسانی بازخورد",
        "feedback_submit": "دریافت بازخورد", "player_password_change": "تغییر رمز بازیکن",
        "player_password_reset": "بازنشانی رمز بازیکن",
    }
    label = labels.get(action, "فعالیت سامانه")
    summary = ""
    try:
        parsed = json.loads(detail)
    except (TypeError, ValueError):
        parsed = None
    if action == "stage_save" and isinstance(parsed, dict):
        games = parsed.get("games") or [parsed.get("mode", "sort")]
        names = [MODE_NAMES.get(str(game), str(game)) for game in games if game]
        summary = f"مرحلهٔ {int(parsed.get('stage') or 1)} · {'، '.join(names)}"
    elif action in ("result_flag", "result_unflag", "result_delete") and isinstance(parsed, dict):
        score_id = parsed.get("score_id", "—")
        name = str(parsed.get("player_name") or "").strip()
        player_id = parsed.get("player_id")
        player = f"بازیکن «{name}»" if name else (f"بازیکن #{player_id}" if player_id else "بازیکن")
        username = str(parsed.get("username") or "").strip()
        if username:
            player += f" (@{username})"
        summary = f"{player} · نتیجهٔ #{score_id}"
        stage = _strict_int(parsed.get("stage")) or 0
        if stage > 0:
            summary += f" · مرحلهٔ {stage}"
        mode = str(parsed.get("mode") or "")
        if mode:
            summary += f" · {MODE_NAMES.get(mode, mode)}"
        if "score" in parsed:
            summary += f" · امتیاز {_strict_int(parsed.get('score')) or 0}"
        if action == "result_flag" and parsed.get("reason"):
            summary += f" · {str(parsed['reason'])[:100]}"
        elif action == "result_unflag" and "flags_removed" in parsed:
            summary += f" · {_strict_int(parsed.get('flags_removed')) or 0} پرچم برداشته شد · نتیجه حفظ شد"
    elif action == "result_update" and isinstance(parsed, dict):
        summary = f"نتیجهٔ #{parsed.get('score_id', '—')} · {str(parsed.get('reason') or '')[:180]}"
    elif action in ("participants_reset", "results_reset"):
        pairs = dict(re.findall(r"([a-z_]+)=([0-9]+)", detail))
        if action == "results_reset":
            summary = f"{pairs.get('scores', '0')} نتیجه پاک شد"
            if pairs.get("stage"):
                summary += f" · مرحلهٔ {pairs['stage']}"
        else:
            summary = (f"{pairs.get('players', '0')} حساب · {pairs.get('scores', '0')} نتیجه "
                       f"· {pairs.get('practice_results', '0')} تمرین پاک شد")
    elif action == "player_block" and isinstance(parsed, dict):
        player_id = parsed.get("player_id", "—")
        name = str(parsed.get("player_name") or "").strip()
        username = str(parsed.get("username") or "").strip()
        summary = f"بازیکن «{name}»" if name else f"بازیکن #{player_id}"
        if username:
            summary += f" (@{username})"
        result = parsed.get("result")
        if isinstance(result, dict):
            summary += f" · نتیجهٔ #{result.get('score_id', '—')}"
            stage = _strict_int(result.get("stage")) or 0
            if stage > 0:
                summary += f" · مرحلهٔ {stage}"
            mode = str(result.get("mode") or "")
            if mode:
                summary += f" · {MODE_NAMES.get(mode, mode)}"
            if "score" in result:
                summary += f" · امتیاز {_strict_int(result.get('score')) or 0}"
    elif action.startswith("player_"):
        match = re.search(r"pid=([0-9]+)", detail)
        summary = f"بازیکن #{match.group(1)}" if match else "حساب بازیکن"
    elif action.startswith("result_"):
        match = re.search(r"score_id=([0-9]+)", detail)
        summary = f"نتیجهٔ #{match.group(1)}" if match else "نتیجهٔ مسابقه"
        if action == "result_flag":
            reason = re.search(r"reason=(.+)$", detail)
            if reason:
                summary += f" · {reason.group(1)[:120]}"
    elif action.startswith("reward_"):
        reward_id = re.search(r"reward_id=([0-9]+)", detail)
        player_id = re.search(r"pid=([0-9]+)", detail)
        if reward_id:
            summary = f"جایزهٔ #{reward_id.group(1)}"
        if player_id:
            summary += (" · " if summary else "") + f"بازیکن #{player_id.group(1)}"
        if not summary and isinstance(parsed, dict):
            summary = str(parsed.get("title") or "جایزه")[:120]
    elif action == "feedback_status":
        feedback_id = re.search(r"feedback_id=([0-9]+)", detail)
        statuses = {"new": "جدید", "read": "خوانده‌شده", "done": "رسیدگی‌شده"}
        status = re.search(r"status=([a-z]+)", detail)
        summary = f"پیام #{feedback_id.group(1)}" if feedback_id else "پیام بازخورد"
        if status:
            summary += f" · {statuses.get(status.group(1), status.group(1))}"
    elif action == "settings_save":
        summary = "عنوان، زیرعنوان، ثبت‌نام یا رشته‌ها به‌روزرسانی شد"
    elif action == "login_failed":
        username = re.search(r"username=([^;]*)", detail)
        summary = f"نام کاربری: {username.group(1)}" if username else "ورود ناموفق"
    elif action in ("login", "login_blocked", "stage_open", "stage_close", "password_change"):
        summary = ""
    else:
        summary = "جزئیات ثبت شد" if detail else ""
    # Keep the existing API fields intact for clients that inspect audit IDs or
    # need raw, password-free details. The UI can use the translated fields.
    return {"id": event.get("id"), "at": int(event.get("at") or 0),
            "actor": "ادمین" if event.get("actor") == "admin" else "سامانه",
            "action": action, "detail": detail,
            "action_label": label, "detail_summary": summary}


def overview(h) -> None:
    v = stage_effective(include_progress=True)
    with state.connect() as con:
        contests = int(con.execute("SELECT COUNT(DISTINCT stage_key) FROM rounds WHERE stage_key <> ''").fetchone()[0])
    stats = {
        "players": state.count_players(),
        "participants": state.count_score_players(),
        "contests": contests,
        "results": state.count_scores(),
        "attempts": state.count_scores(),
        # Dashboard counter must match the anti-cheat list (one count per flagged result, not per flag event).
        "flags": state.count_scores(flagged=True),
        "new_feedback": state.count_feedback("new"),
    }
    top = state.top_scores(10)
    return h._json({
        "ok": True,
        "stats": stats,
        "stage": v,
        "audit": [_audit_view(row) for row in state.recent_audit(30)],
        "top": top,
        "modes": {k: v2 for k, v2 in _mode_list().items()},
        "now": int(time.time()),
    })


def _mode_list() -> dict:
    from src.puzzles import MODE_NAMES
    return dict(MODE_NAMES)


def stage_save(h) -> None:
    b = _json_body(h)
    from src.antifraud import MODES
    current = state.get_active()
    requested = b.get("games")
    if requested is None:
        requested = [b["mode"]] if "mode" in b else configured_games(current)
    if not isinstance(requested, list) or not requested:
        return h._fail("حداقل یک بازی برای مرحله انتخاب کن", 400)
    if any(not isinstance(mode, str) or mode not in MODES for mode in requested):
        return h._fail("یکی از بازی‌های انتخاب‌شده نامعتبر است", 400)
    games = list(dict.fromkeys(requested))
    if len(games) != len(requested):
        return h._fail("هر بازی را فقط یک‌بار انتخاب کن", 400)
    if "mode" in b and b["mode"] != games[0]:
        return h._fail("بازی آغازین باید با نخستین بازیِ فهرست هماهنگ باشد", 400)
    if "lang" in b and b["lang"] not in ("js", "py", "cpp", "java"):
        return h._fail("زبان نامعتبر", 400)
    try:
        level = int(b.get("level", current.get("level", 2)))
        if level not in (1, 2, 3):
            raise ValueError
        seconds = int(b.get("time", current.get("time", 30)))
        if not (10 <= seconds <= antifraud.MAX_ROUND_DURATION_S):
            return h._fail("مدت باید بین ۱۰ تا ۶۰ ثانیه باشد", 400)
        shields = int(b.get("shields", current.get("shields", 1)))
        if not (0 <= shields <= 3):
            return h._fail("شیلد باید بین ۰ تا ۳ باشد", 400)
        bonus = int(b.get("bonus", current.get("bonus", 2)))
        if not (0 <= bonus <= 6):
            return h._fail("جایزه باید بین ۰ تا ۶ ثانیه باشد", 400)
        stage = max(1, int(b.get("stage", current.get("stage", 1))))
    except (TypeError, ValueError):
        return h._fail("عدد نامعتبر", 400)

    updates = {"mode": games[0], "games": games}
    if "lang" in b:
        updates["lang"] = b["lang"]
    for key, value in (("level", level), ("time", seconds), ("shields", shields),
                       ("bonus", bonus), ("stage", stage)):
        if key in b:
            updates[key] = value
    if "title" in b:
        updates["title"] = _safe_str(b.get("title"), 60) or f"مرحلهٔ {stage}"
    elif "stage" in b:
        updates["title"] = f"مرحلهٔ {stage}"
    if "open" in b:
        updates["open"] = 1 if str(b.get("open") or "0").strip().lower() in ("1", "true", "on") else 0

    if "auto" in b:
        raw_auto = str(b.get("auto") or "0").strip().lower()
        if raw_auto in ("1", "true", "on"):
            auto = 1
        elif raw_auto in ("0", "false", "off", ""):
            auto = 0
        else:
            return h._fail("حالت زمان‌بندی نامعتبر است", 400)
        updates["auto"] = auto
        if auto:
            start_at = _strict_int(b.get("start_at"))
            if start_at is None or start_at <= 0:
                return h._fail("برای زمان‌بندی خودکار، تاریخ و ساعت شروع را به وقت تهران وارد کن", 400)

            has_window_value = "window_value" in b or "window_unit" in b
            if "end_at" in b and ("window_min" in b or has_window_value):
                return h._fail("برای مدت مسابقه فقط یک روش زمان‌بندی بفرست", 400)
            if "end_at" in b:
                end_at = _strict_int(b.get("end_at"))
                if end_at is None:
                    return h._fail("زمان پایان مسابقه را مشخص کن", 400)
                duration = end_at - start_at
            elif has_window_value:
                value = _strict_int(b.get("window_value"))
                unit = str(b.get("window_unit") or "").strip().lower()
                unit_seconds = {"seconds": 1, "minutes": 60, "hours": 3600, "days": 86400}
                if value is None or unit not in unit_seconds:
                    return h._fail("مدت یا واحد باز بودن نامعتبر است", 400)
                if value <= 0:
                    return h._fail("زمان پایان باید پس از زمان شروع باشد", 400)
                duration = value * unit_seconds[unit]
                end_at = start_at + duration
            elif "window_min" in b:
                window_min = _strict_int(b.get("window_min"))
                if window_min is None:
                    return h._fail("مدت باز بودن نامعتبر است", 400)
                if window_min <= 0:
                    return h._fail("زمان پایان باید پس از زمان شروع باشد", 400)
                duration = window_min * 60
                end_at = start_at + duration
            else:
                return h._fail("مدت باز بودن را مشخص کن", 400)

            current_auto = _strict_int(current.get("auto")) or 0
            current_start = _strict_int(current.get("start_at")) or 0
            current_end = _strict_int(current.get("end_at")) or 0
            legacy_open_unchanged = (
                current_auto == 1 and current_start == start_at and current_end == 0
                and "end_at" in b and end_at == 0 and duration <= 0
            )
            if not legacy_open_unchanged and duration <= 0:
                return h._fail("زمان پایان باید پس از زمان شروع باشد", 400)
            if not legacy_open_unchanged and duration > state.MAX_STAGE_WINDOW_SECONDS:
                return h._fail("مدت مسابقه نمی‌تواند بیشتر از ۳۰ روز باشد", 400)

            same_saved_window = (
                current_auto == 1 and current_start == start_at and current_end == end_at
            )
            if start_at <= int(time.time()) and not (same_saved_window or legacy_open_unchanged):
                return h._fail("زمان شروع نمی‌تواند در گذشته باشد؛ زمان آینده‌ای انتخاب کن", 400)
            updates["start_at"] = start_at
            updates["end_at"] = end_at
        else:
            updates["start_at"] = 0
            updates["end_at"] = 0

    saved, save_error = state.save_active_stage(
        updates, stage=stage, games=games,
        confirm_progress_change=b.get("confirm_progress_change") is True,
    )
    if save_error:
        return h._fail(save_error, 409)
    state.audit("admin", "stage_save", json.dumps(saved, ensure_ascii=False))
    return h._json({"ok": True, "stage": stage_effective(include_progress=True), "saved": True})


def stage_action(h, action: str) -> None:
    if action == "open":
        state.set_active({"open": 1, "auto": 0, "start_at": 0, "end_at": 0})
        state.audit("admin", "stage_open", _ip(h))
        return h._json({"ok": True, "stage": stage_effective()})
    if action == "close":
        state.set_active({"open": 0, "auto": 0})
        state.audit("admin", "stage_close", _ip(h))
        return h._json({"ok": True, "stage": stage_effective()})
    return h._fail("عملیات نامعتبر", 404)


def players_list(h, qs: dict) -> None:
    search = (qs.get("search") or [""])[0].strip()[:100]
    try:
        page = max(1, int((qs.get("page") or ["1"])[0]))
        page_size = max(1, min(100, int((qs.get("page_size") or ["50"])[0])))
    except (TypeError, ValueError):
        return h._fail("پارامتر صفحه‌بندی نامعتبر است", 400)
    total = state.count_players(search)
    page = _bounded_page(page, total, page_size)
    rows = state.list_players(search, page_size, (page - 1) * page_size)
    return h._json({"ok": True, "players": rows, "total": total,
                    "page": page, "page_size": page_size})


def player_action(h) -> None:
    b = _json_body(h)
    pid = _strict_int(b.get("player_id"))
    if pid is None or not 1 <= pid <= 9_223_372_036_854_775_807:
        return h._fail("شناسهٔ بازیکن نامعتبر", 400)
    row = state.get_player(pid)
    if not row:
        return h._fail("بازیکن پیدا نشد", 404)
    action = str(b.get("action") or "")
    review_context = None
    raw_review_score_id = b.get("review_score_id")
    if action == "block" and raw_review_score_id not in (None, ""):
        review_score_id = _strict_int(raw_review_score_id)
        if review_score_id is None or not 1 <= review_score_id <= 9_223_372_036_854_775_807:
            return h._fail("شناسهٔ نتیجه برای مسدودسازی نامعتبر است", 400)
        review_context = state.score_review_context(review_score_id)
        if not review_context or int(review_context.get("player_id") or 0) != pid:
            return h._fail("نتیجه به این بازیکن تعلق ندارد یا دیگر در دسترس نیست", 409)
    if action == "block":
        state.set_blocked(pid, 1)
    elif action == "unblock":
        state.set_blocked(pid, 0)
    elif action == "release_sid":
        state.release_student_id(pid)
    elif action == "delete":
        state.delete_player(pid)
    elif action == "reset_password":
        pw = str(b.get("new_password") or "")
        err = password_problem(pw)
        if err:
            return h._fail(err, 400)
        state.set_password(pid, hash_password(pw))
    else:
        return h._fail("عملیات نامعتبر", 400)
    if action == "block":
        audit_detail = {
            "player_id": pid,
            "player_name": str(row.get("name") or ""),
            "username": str(row.get("username") or ""),
        }
        if review_context:
            audit_detail["result"] = {
                "score_id": int(review_context["id"]),
                "stage": int(review_context.get("stage") or 0),
                "mode": str(review_context.get("mode") or ""),
                "score": int(review_context.get("score") or 0),
                "created_at": int(review_context.get("created_at") or 0),
            }
        detail = json.dumps(audit_detail, ensure_ascii=False, separators=(",", ":"))
    else:
        detail = f"pid={pid}"
    state.audit("admin", f"player_{action}", detail)
    return h._json({"ok": True})


def player_rewards(h, qs: dict) -> None:
    pid = _strict_int((qs.get("player_id") or [""])[0])
    if pid is None or not 1 <= pid <= 9_223_372_036_854_775_807:
        return h._fail("شناسهٔ بازیکن نامعتبر است", 400)
    try:
        page = max(1, int((qs.get("page") or ["1"])[0]))
        page_size = max(1, min(100, int((qs.get("page_size") or ["50"])[0])))
    except (TypeError, ValueError):
        return h._fail("پارامتر صفحه‌بندی جوایز نامعتبر است", 400)
    player = state.get_player(pid)
    if not player:
        return h._fail("بازیکن پیدا نشد", 404)
    total = state.count_player_rewards(pid)
    page = _bounded_page(page, total, page_size)
    rewards = state.list_player_rewards(pid, page_size, (page - 1) * page_size)
    return h._json({"ok": True, "player": {"id": pid, "name": player.get("name", "")},
                    "rewards": rewards, "total": total, "page": page, "page_size": page_size})


def _reward_fields(body: dict) -> dict | None:
    kind = str(body.get("kind") or "gift")
    reward_type = str(body.get("reward_type") or "other")
    status = str(body.get("status") or "awarded")
    delivery_status = str(body.get("delivery_status") or "pending")
    if kind not in REWARD_KINDS or reward_type not in REWARD_TYPES:
        return None
    if status not in REWARD_STATUSES or delivery_status not in DELIVERY_STATUSES:
        return None
    title = _safe_str(body.get("title"), 80)
    if len(title) < 2:
        return None
    raw_value = str(body.get("value") or "").replace("\x00", "").strip()
    if len(raw_value) > 1000:
        return None
    message = _safe_str(body.get("message"), 500)
    raw_icon = str(body.get("emoji") or body.get("icon") or "gift").strip()
    icon_id = raw_icon if raw_icon in REWARD_ICON_IDS else LEGACY_REWARD_ICON_NAMES.get(raw_icon, "gift")
    return {"kind": kind, "reward_type": reward_type, "title": title, "value": raw_value,
            "message": message, "emoji": icon_id, "status": status,
            "delivery_status": delivery_status}


def _reward_target(h, body: dict, fields: dict, target: str) -> dict | None:
    stage = _strict_int(body.get("stage"))
    if stage is None or stage < 1:
        h._fail("مرحلهٔ رتبه‌بندی نامعتبر است", 400)
        return None
    rankings = state.stage_rankings(stage, 10)
    if not rankings:
        h._fail("برای این مرحله نتیجهٔ رتبه‌بندی‌شده‌ای وجود ندارد", 404)
        return None
    if target == "rank":
        rank = _strict_int(body.get("rank"))
        if rank not in (1, 2, 3):
            h._fail("رتبه باید اول، دوم یا سوم باشد", 400)
            return None
        if len(rankings) < rank:
            h._fail("بازیکنی با این رتبه در مرحله پیدا نشد", 404)
            return None
        winner = rankings[rank - 1]
        source = "rank"
    elif target == "raffle":
        winner = secrets.choice(rankings[:10])
        rank = rankings.index(winner) + 1
        source = "raffle"
    else:
        h._fail("روش تخصیص جایزه نامعتبر است", 400)
        return None
    reward_id = state.add_player_reward(
        int(winner["player_id"]), **fields, created_by="admin",
        award_stage=stage, award_rank=rank, source=source,
    )
    if not reward_id:
        h._fail("بازیکن برنده دیگر در دسترس نیست", 404)
        return None
    return {"reward_id": reward_id, "player_id": int(winner["player_id"]),
            "player_name": winner["name"], "rank": rank, "stage": stage,
            "pool_size": min(10, len(rankings)), "source": source}


def player_reward_action(h) -> None:
    body = _json_body(h)
    action = str(body.get("action") or "create")
    if action == "delete":
        reward_id = _strict_int(body.get("reward_id"))
        pid = _strict_int(body.get("player_id"))
        if (reward_id is None or not 1 <= reward_id <= 9_223_372_036_854_775_807
                or pid is None or not 1 <= pid <= 9_223_372_036_854_775_807):
            return h._fail("شناسهٔ هدیه نامعتبر است", 400)
        deleted = state.delete_player_reward(reward_id, pid)
        if not deleted:
            return h._fail("هدیه پیدا نشد", 404)
        state.audit("admin", "reward_delete", f"reward_id={reward_id}; pid={pid}")
        return h._json({"ok": True, "deleted": reward_id})
    if action not in ("create", "update"):
        return h._fail("عملیات نامعتبر است", 400)
    fields = _reward_fields(body)
    if fields is None:
        return h._fail("مشخصات جایزه نامعتبر است؛ عنوان، نوع و وضعیت‌ها را بررسی کن", 400)

    if action == "update":
        reward_id = _strict_int(body.get("reward_id"))
        pid = _strict_int(body.get("player_id")) if body.get("player_id") is not None else None
        if reward_id is None or reward_id < 1:
            return h._fail("شناسهٔ جایزه نامعتبر است", 400)
        updated = state.update_player_reward(reward_id, fields, pid)
        if not updated:
            return h._fail("جایزه پیدا نشد", 404)
        state.audit("admin", "reward_update", f"reward_id={reward_id}; pid={updated['player_id']}; type={fields['reward_type']}; status={fields['status']}; delivery={fields['delivery_status']}")
        return h._json({"ok": True, "reward": updated})

    pid = _strict_int(body.get("player_id"))
    if pid is None or not 1 <= pid <= 9_223_372_036_854_775_807:
        return h._fail("شناسهٔ بازیکن نامعتبر است", 400)
    reward_id = state.add_player_reward(pid, **fields, created_by="admin")
    if not reward_id:
        return h._fail("بازیکن پیدا نشد", 404)
    state.audit("admin", "reward_create", f"reward_id={reward_id}; pid={pid}; type={fields['reward_type']}")
    return h._json({"ok": True, "reward_id": reward_id,
                    "rewards": state.list_player_rewards(pid)})


def rewards_list(h, qs: dict) -> None:
    search = str((qs.get("search") or [""])[0]).strip()[:100]
    status = str((qs.get("status") or [""])[0]).strip()
    delivery = str((qs.get("delivery_status") or [""])[0]).strip()
    if status and status not in REWARD_STATUSES:
        return h._fail("فیلتر وضعیت جایزه نامعتبر است", 400)
    if delivery and delivery not in DELIVERY_STATUSES:
        return h._fail("فیلتر وضعیت تحویل نامعتبر است", 400)
    try:
        page = max(1, int((qs.get("page") or ["1"])[0]))
        page_size = max(1, min(100, int((qs.get("page_size") or ["50"])[0])))
    except (TypeError, ValueError):
        return h._fail("پارامتر صفحه‌بندی جوایز نامعتبر است", 400)
    total = state.count_rewards(search, status or None, delivery or None)
    page = _bounded_page(page, total, page_size)
    rows = state.list_rewards(search, status or None, delivery or None,
                              page_size, (page - 1) * page_size)
    return h._json({"ok": True, "rewards": rows, "total": total,
                    "page": page, "page_size": page_size, "types": REWARD_TYPES})


def rewards_action(h) -> None:
    body = _json_body(h)
    action = str(body.get("action") or "bulk_award")
    if action == "delete":
        reward_id = _strict_int(body.get("reward_id"))
        if reward_id is None or reward_id < 1:
            return h._fail("شناسهٔ جایزه نامعتبر است", 400)
        deleted = state.delete_player_reward(reward_id)
        if not deleted:
            return h._fail("جایزه پیدا نشد", 404)
        state.audit("admin", "reward_delete", f"reward_id={reward_id}; pid={deleted['player_id']}")
        return h._json({"ok": True, "deleted": reward_id})

    if action == "update":
        reward_id = _strict_int(body.get("reward_id"))
        if reward_id is None or reward_id < 1:
            return h._fail("شناسهٔ جایزه نامعتبر است", 400)
        fields = _reward_fields(body)
        if fields is None:
            return h._fail("مشخصات جایزه نامعتبر است؛ عنوان، نوع و وضعیت‌ها را بررسی کن", 400)
        updated = state.update_player_reward(reward_id, fields)
        if not updated:
            return h._fail("جایزه پیدا نشد", 404)
        state.audit("admin", "reward_update", f"reward_id={reward_id}; pid={updated['player_id']}; type={fields['reward_type']}; status={fields['status']}; delivery={fields['delivery_status']}")
        return h._json({"ok": True, "reward": updated})

    fields = _reward_fields(body)
    if fields is None:
        return h._fail("مشخصات جایزه نامعتبر است؛ عنوان، نوع و وضعیت‌ها را بررسی کن", 400)
    if action == "bulk_award":
        raw_ids = body.get("player_ids")
        if not isinstance(raw_ids, list) or not 1 <= len(raw_ids) <= 250:
            return h._fail("برای اهدای گروهی، از ۱ تا ۲۵۰ بازیکن انتخاب کن", 400)
        ids = [_strict_int(pid) for pid in raw_ids]
        if any(pid is None or pid < 1 for pid in ids):
            return h._fail("فهرست بازیکنان نامعتبر است", 400)
        ids = list(dict.fromkeys(ids))
        reward_ids = state.bulk_add_player_rewards(ids, **fields, created_by="admin", source="bulk")
        if reward_ids is None:
            return h._fail("یک یا چند بازیکن دیگر در دسترس نیستند؛ هیچ جایزه‌ای ثبت نشد", 404)
        state.audit("admin", "reward_bulk_award", f"count={len(reward_ids)}; type={fields['reward_type']}; title={fields['title'][:80]}")
        return h._json({"ok": True, "reward_ids": reward_ids, "count": len(reward_ids)})

    if action in ("rank_award", "raffle"):
        target = "raffle" if action == "raffle" else str(body.get("target") or "rank")
        chosen = _reward_target(h, body, fields, target)
        if not chosen:
            return None
        audit_action = "reward_rank_award" if target == "rank" else "reward_raffle_award"
        state.audit("admin", audit_action,
                    f"reward_id={chosen['reward_id']}; pid={chosen['player_id']}; stage={chosen['stage']}; rank={chosen['rank']}; pool={chosen['pool_size']}")
        return h._json({"ok": True, **chosen})
    return h._fail("عملیات جایزه نامعتبر است", 400)


def feedback_list(h, qs: dict) -> None:
    try:
        page = max(1, int((qs.get("page") or ["1"])[0]))
        page_size = max(1, min(100, int((qs.get("page_size") or ["50"])[0])))
    except (TypeError, ValueError):
        return h._fail("پارامتر صفحه‌بندی نامعتبر است", 400)
    status = (qs.get("status") or [""])[0].strip()
    if status not in ("", "new", "read", "done"):
        return h._fail("فیلتر وضعیت نامعتبر است", 400)
    filtered = status or None
    total = state.count_feedback(filtered)
    page = _bounded_page(page, total, page_size)
    rows = state.list_feedback(page_size, (page - 1) * page_size, filtered)
    return h._json({"ok": True, "rows": rows, "total": total,
                    "page": page, "page_size": page_size})


def feedback_action(h) -> None:
    body = _json_body(h)
    feedback_id = _strict_int(body.get("feedback_id"))
    if feedback_id is None or not 1 <= feedback_id <= 9_223_372_036_854_775_807:
        return h._fail("شناسهٔ پیام نامعتبر است", 400)
    action = str(body.get("action") or "")
    if action == "delete":
        if not state.delete_feedback(feedback_id):
            return h._fail("پیام پیدا نشد", 404)
        state.audit("admin", "feedback_delete", f"feedback_id={feedback_id}")
        return h._json({"ok": True, "deleted": feedback_id})
    if action == "status":
        status = str(body.get("status") or "")
        if status not in ("new", "read", "done"):
            return h._fail("وضعیت پیام نامعتبر است", 400)
        if not state.set_feedback_status(feedback_id, status):
            return h._fail("پیام پیدا نشد", 404)
        state.audit("admin", "feedback_status", f"feedback_id={feedback_id}; status={status}")
        return h._json({"ok": True, "status": status})
    return h._fail("عملیات نامعتبر است", 400)


def _result_audit_detail(context: dict | None, *, score_id: int, **extra) -> str:
    context = context or {}
    payload = {
        "score_id": int(context.get("id") or score_id),
        "player_id": context.get("player_id"),
        "player_name": str(context.get("name") or ""),
        "username": str(context.get("username") or ""),
        "stage": int(context.get("stage") or 0),
        "mode": str(context.get("mode") or ""),
        "score": int(context.get("score") or 0),
        "created_at": int(context.get("created_at") or 0),
    }
    payload.update(extra)
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def results(h, qs: dict) -> None:
    try:
        page = max(1, int((qs.get("page") or ["1"])[0]))
        page_size = max(1, min(100, int((qs.get("page_size") or ["50"])[0])))
    except (TypeError, ValueError):
        return h._fail("پارامتر صفحه‌بندی نامعتبر است", 400)
    raw_stage = str((qs.get("stage") or ["all"])[0]).strip().lower()
    if raw_stage in ("", "all"):
        stage = None
    else:
        stage = _strict_int(raw_stage)
        if stage is None or not 0 <= stage <= 9_223_372_036_854_775_807:
            return h._fail("فیلتر مرحله نامعتبر است", 400)
    flag_filter = str((qs.get("flag") or ["all"])[0]).strip().lower()
    if flag_filter not in ("", "all", "flagged", "unflagged"):
        return h._fail("فیلتر پرچم نامعتبر است", 400)
    flagged = True if flag_filter == "flagged" else False if flag_filter == "unflagged" else None
    search = str((qs.get("search") or [""])[0]).strip()[:100]
    total = state.count_scores(stage=stage, flagged=flagged, search=search)
    page = _bounded_page(page, total, page_size)
    rows = state.all_scores(page_size, (page - 1) * page_size,
                            stage=stage, flagged=flagged, search=search)
    stages = state.score_stages()
    return h._json({"ok": True, "rows": rows, "total": total,
                    "reset_total": state.count_scores(stage=stage),
                    "all_total": state.count_scores(),
                    "page": page, "page_size": page_size, "stages": stages})


def result_action(h) -> None:
    body = _json_body(h)
    score_id = _strict_int(body.get("score_id"))
    if score_id is None or not 1 <= score_id <= 9_223_372_036_854_775_807:
        return h._fail("شناسهٔ نتیجه نامعتبر است", 400)
    action = str(body.get("action") or "delete")
    if action == "flag":
        reason = _safe_str(body.get("reason"), 120)
        detail = _safe_str(body.get("detail"), 300)
        if len(reason) < 2:
            return h._fail("دلیل پرچم را وارد کن", 400)
        context = state.score_review_context(score_id)
        flag_id = state.add_flag(reason, detail, score_id=score_id)
        if not flag_id:
            return h._fail("نتیجه پیدا نشد", 404)
        state.audit("admin", "result_flag", _result_audit_detail(context, score_id=score_id, reason=reason))
        return h._json({"ok": True, "flag_id": flag_id, "score_id": score_id})
    if action == "unflag":
        context = state.score_review_context(score_id)
        deleted = state.delete_score_flags(score_id)
        if deleted is None:
            return h._fail("نتیجه پیدا نشد", 404)
        state.audit("admin", "result_unflag",
                    _result_audit_detail(context, score_id=score_id, flags_removed=deleted))
        return h._json({"ok": True, "deleted": deleted, "score_id": score_id})
    if action == "delete":
        deleted = state.delete_score(score_id)
        if not deleted:
            return h._fail("نتیجه پیدا نشد", 404)
        state.audit("admin", "result_delete", _result_audit_detail(deleted, score_id=score_id))
        return h._json({"ok": True, "deleted": score_id})
    if action == "update":
        score = _strict_int(body.get("score"))
        win = _strict_int(body.get("win"))
        if score is None or win is None:
            return h._fail("امتیاز یا وضعیت برد نامعتبر است", 400)
        if not 0 <= score <= 1_000_000:
            return h._fail("امتیاز باید بین ۰ تا ۱٬۰۰۰٬۰۰۰ باشد", 400)
        if win not in (0, 1):
            return h._fail("وضعیت برد باید برد یا بدون برد باشد", 400)
        outcome = str(body.get("outcome") or ("win" if win else "partial"))
        if outcome not in ("win", "loss", "timeout", "quit", "partial"):
            return h._fail("نوع پایان دور نامعتبر است", 400)
        if (outcome == "win") != bool(win):
            return h._fail("وضعیت برد با نوع پایان دور هماهنگ نیست", 400)
        reason = _safe_str(body.get("reason"), 300)
        # Preserve compatibility with older authenticated admin clients while
        # recording a meaningful reason for every correction.
        if not reason:
            reason = "اصلاح دستی ادمین"
        elif len(reason) < 5:
            return h._fail("برای حسابرسی، دلیل اصلاح را دست‌کم ۵ نویسه بنویس", 400)
        updated = state.update_score(score_id, score, win, outcome)
        if not updated:
            return h._fail("نتیجه پیدا نشد", 404)
        state.audit("admin", "result_update", json.dumps({
            "score_id": score_id, "old_score": updated["score"], "new_score": score,
            "old_outcome": updated["outcome"], "new_outcome": outcome, "reason": reason,
        }, ensure_ascii=False))
        return h._json({"ok": True, "updated": score_id, "score": score, "win": win, "outcome": outcome})
    return h._fail("عملیات نامعتبر", 400)


def results_reset(h) -> None:
    body = _json_body(h)
    confirmation = body.get("confirmation")
    if confirmation != "حذف نتایج":
        return h._fail("برای تأیید، عبارت «حذف نتایج» را وارد کن", 400)
    raw_stage = body.get("stage")
    stage = None if raw_stage in (None, "", "all") else _strict_int(raw_stage)
    if raw_stage not in (None, "", "all") and (stage is None or stage < 0):
        return h._fail("محدودهٔ مرحله نامعتبر است", 400)
    deleted = state.delete_all_scores(stage)
    state.audit("admin", "results_reset", f"scores={deleted}; stage={stage if stage is not None else 'all'}")
    return h._json({"ok": True, "deleted": deleted, "stage": stage})


def participants_reset(h) -> None:
    body = _json_body(h)
    if body.get("confirmation") != "حذف همه":
        return h._fail("برای تأیید، عبارت «حذف همه» را وارد کن", 400)

    deleted = state.delete_all_participant_data()
    if deleted is None:
        return h._fail("برای پاک‌سازی، ابتدا مسابقهٔ فعال را ببند", 409)
    detail = "; ".join(f"{key}={value}" for key, value in deleted.items())
    state.audit("admin", "participants_reset", detail)
    return h._json({"ok": True, "deleted": deleted})


_CSV_FORMULA_PREFIX = re.compile(r"^[\s\x00-\x1f\ufeff]*[=+\-@]")


def _csv_safe_cell(value):
    """Prevent spreadsheet formulas while retaining normal numeric CSV values."""
    if isinstance(value, str) and _CSV_FORMULA_PREFIX.match(value):
        return "'" + value
    return value


def results_csv(h) -> None:
    rows = state.all_scores(limit=None)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "name", "username", "student_id", "major",
                "stage", "mode", "lang", "level", "lines", "score", "win", "outcome",
                "time_left_seconds", "duration_ms", "flag", "created_at"])
    for r in rows:
        cells = [r.get("id", ""), r.get("name", ""), r.get("username", ""), r.get("student_id", ""),
                 r.get("major", ""), r.get("stage", ""), r.get("mode", ""), r.get("lang", ""),
                 r.get("level", ""), r.get("lines", ""), r.get("score", ""), r.get("win", ""),
                 r.get("outcome", ""), r.get("time_left", ""), r.get("duration_ms", ""), r.get("flag", ""),
                 time.strftime("%Y-%m-%d %H:%M", time.localtime(r.get("created_at") or 0))]
        w.writerow([_csv_safe_cell(value) for value in cells])
    return h._send(200, buf.getvalue().encode("utf-8-sig"), "text/csv; charset=utf-8")


def settings_get(h) -> None:
    s = state.get_settings()
    return h._json({"ok": True, "settings": s})


def settings_save(h) -> None:
    b = _json_body(h)
    updates: dict[str, str] = {}
    if "site_title" in b:
        title = _safe_str(b.get("site_title"), 80)
        if not title:
            return h._fail("عنوان سایت نمی‌تواند خالی باشد", 400)
        updates["site_title"] = title
    if "site_subtitle" in b:
        updates["site_subtitle"] = _safe_str(b.get("site_subtitle"), 160)
    if "registration_open" in b:
        value = b["registration_open"]
        updates["registration_open"] = "1" if str(value) in ("1", "true", "on", "True") else "0"
    if "majors" in b:
        if not isinstance(b["majors"], list):
            return h._fail("فهرست رشته‌ها باید آرایه باشد", 400)
        vals = []
        for raw in b["majors"]:
            value = _safe_str(raw, 40)
            if value and value not in vals:
                vals.append(value)
        if not vals:
            return h._fail("دست‌کم یک رشته برای ثبت‌نام لازم است", 400)
        updates["majors"] = json.dumps(vals[:20], ensure_ascii=False)
    for key, value in updates.items():
        state.set_setting(key, value)
    state.audit("admin", "settings_save", json.dumps(list(updates.keys())))
    return h._json({"ok": True, "settings": state.get_settings()})


def password_change(h) -> None:
    b = _json_body(h)
    old = str(b.get("old_password") or "")
    new = str(b.get("new_password") or "")
    with state.connect() as con:
        if not verify_password(old, _admin_hash(con)):
            return h._fail("رمز فعلی اشتباه است", 401)
    err = password_problem(new)
    if err:
        return h._fail(err, 400)
    with state.connect() as con:
        con.execute(
            "INSERT INTO settings(key,value,updated_at) VALUES ('admin_password_hash',?,strftime('%s','now')) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (hash_password(new),),
        )
    try:
        (state.DATA_DIR / "admin-password.txt").unlink(missing_ok=True)
    except OSError:
        pass
    state.audit("admin", "password_change", _ip(h))
    return h._json({"ok": True})


def _admin_hash(con) -> str:
    row = con.execute("SELECT value FROM settings WHERE key='admin_password_hash'").fetchone()
    return row["value"] if row else ""
