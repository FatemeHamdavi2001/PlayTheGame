(() => {
/* ============================================================
   پنل مدیریت PLAY THE GAME — منطق کامل
   ============================================================ */
'use strict';

const adminRoot = () => document.getElementById('ptg-admin-root') || document;
const $ = (s, r) => (r || adminRoot()).querySelector(s);
const $$ = (s, r) => [...(r || adminRoot()).querySelectorAll(s)];
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = (n) => {
  const value = n == null || n === '' ? 0 : Number(n);
  return Number.isFinite(value) ? value.toLocaleString('fa-IR') : '—';
};
const statFmt = (n) => esc(fmt(n)).replace(/۰/g, '<span class="stat-zero">۰</span>');
const formatDuration = (value) => {
  if (value == null || (typeof value === 'string' && !value.trim())) return '—';
  const milliseconds = Number(value);
  if (!Number.isFinite(milliseconds) || milliseconds < 0) return '—';
  return `${(milliseconds / 1000).toLocaleString('fa-IR', { maximumFractionDigits: 1 })} ثانیه`;
};
const num = (n, suffix = '') => `<span style="font-family:var(--f-body);font-variant-numeric:tabular-nums">${fmt(n)}${suffix}</span>`;
const pad = (n) => String(n).padStart(2, '0');
const THEME_KEY = 'ptg.theme';
const ADMIN_THEMES = [
  ['candy-robot', 'Candy Robot'], ['mint-playground', 'Mint Playground'],
  ['lavender-dream', 'Lavender Dream'], ['sky-quest', 'Sky Quest'],
  ['peach-soda', 'Peach Soda'], ['forest-buddy', 'Forest Buddy'],
  ['midnight-mascot', 'Midnight Mascot'], ['royal-game', 'Royal Game'],
];
const ADMIN_THEME_IDS = new Set(ADMIN_THEMES.map(([id]) => id));
const ADMIN_THEME_ALIASES = { brand: 'candy-robot', violet: 'lavender-dream', ocean: 'sky-quest', mint: 'mint-playground', sunset: 'peach-soda' };
const ADMIN_ICONS = {
  palette: '<path d="M12 3a9 9 0 1 0 0 18h1.2a1.8 1.8 0 0 0 1.2-3.1 1.6 1.6 0 0 1 1.1-2.8H18a3 3 0 0 0 3-3C21 7 17 3 12 3Z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10" cy="7.5" r="1"/><circle cx="15" cy="7.5" r="1"/><circle cx="17" cy="11" r="1"/>',
  eye: '<path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6-10-6-10-6Z"/><circle cx="12" cy="12" r="2.5"/>',
  eyeOff: '<path d="m3 3 18 18M10.6 6.2A10.9 10.9 0 0 1 12 6c6.5 0 10 6 10 6a17 17 0 0 1-3.1 3.7M6.2 6.2C3.5 7.8 2 12 2 12s3.5 6 10 6c1.2 0 2.3-.2 3.3-.6"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
  gift: '<path d="M3 10h18v11H3zM2 6h20v4H2zM12 6v15m0-15H8.8a2.3 2.3 0 1 1 2.3-2.3V6Zm0 0h3.2a2.3 2.3 0 1 0-2.3-2.3V6Z"/>',
  award: '<circle cx="12" cy="8" r="5"/><path d="m8.5 12-1 9 4.5-2.5 4.5 2.5-1-9"/>',
  target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
  spark: '<path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Zm7 12 .9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15Z"/>',
  star: '<path d="m12 3 2.7 5.5 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1-4.4-4.3 6.1-.9L12 3Z"/>',
  diamond: '<path d="M6 3h12l4 7-10 11L2 10l4-7Z"/><path d="M2 10h20M6 3l3 7 3 11 3-11 3-7"/>',
  cake: '<path d="M4 11h16v10H4zM3 21h18M7 11V8m5 3V6m5 5V8"/><path d="M4 8a3 3 0 0 1 5-2 3 3 0 0 1 6 0 3 3 0 0 1 5 2c0 2-2 3-4 3H8c-2 0-4-1-4-3Z"/>',
  gamepad: '<path d="M7 9h10a4 4 0 0 1 3.8 5.2l-1 3.4a2 2 0 0 1-3.2 1l-2.2-1.7h-4.8l-2.2 1.7a2 2 0 0 1-3.2-1l-1-3.4A4 4 0 0 1 7 9Z"/><path d="M8 12v4m-2-2h4m6-1h.01M18 15h.01"/>',
};
const adminIcon = (name) => `<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">${ADMIN_ICONS[name] || ADMIN_ICONS.gift}</svg>`;
const normalizeAdminTheme = (value) => {
  const theme = String(value || '');
  return ADMIN_THEME_IDS.has(theme) ? theme : (ADMIN_THEME_ALIASES[theme] || 'candy-robot');
};
function adminTheme() {
  try { const saved = localStorage.getItem(THEME_KEY); if (saved) return normalizeAdminTheme(saved); } catch {}
  return normalizeAdminTheme(document.documentElement.dataset.ptgTheme);
}
function applyAdminTheme(theme, persist = true) {
  const selected = normalizeAdminTheme(theme);
  const appearance = selected === 'midnight-mascot' ? 'dark' : 'light';
  document.documentElement.dataset.ptgTheme = selected;
  document.documentElement.dataset.ptgAppearance = appearance;
  if (document.body) {
    document.body.dataset.ptgTheme = selected;
    document.body.dataset.ptgAppearance = appearance;
  }
  if (persist) {
    try { localStorage.setItem(THEME_KEY, selected); localStorage.setItem('ptg.appearance', appearance); } catch {}
  }
  $$('[data-ptg-theme-select]').forEach((select) => { select.value = selected; });
  const meta = $('meta[name="theme-color"]');
  if (meta) meta.content = selected === 'midnight-mascot' ? '#111827' : '#fff8fc';
  return selected;
}
function createAdminThemeControl() {
  const label = document.createElement('label');
  label.className = 'ptg-theme-picker';
  label.innerHTML = `${adminIcon('palette')}<span class="ptg-theme-label">تم</span><span class="ptg-theme-swatch" aria-hidden="true"></span>`;
  const select = document.createElement('select');
  select.dataset.ptgThemeSelect = 'true';
  select.setAttribute('aria-label', 'انتخاب یکی از هشت تم رنگی');
  select.title = 'رنگ‌بندی همهٔ بخش‌های سایت';
  select.dir = 'ltr';
  select.replaceChildren(...ADMIN_THEMES.map(([id, name]) => new Option(name, id)));
  select.value = adminTheme();
  label.append(select);
  return label;
}
function mountAdminThemeControls() {
  $$('.ptg-theme-slot').forEach((slot) => slot.replaceChildren(createAdminThemeControl()));
}
applyAdminTheme(adminTheme(), false);
mountAdminThemeControls();
document.addEventListener('change', (event) => {
  const select = event.target.closest?.('[data-ptg-theme-select]');
  if (select) applyAdminTheme(select.value);
});
let passwordVisibilitySequence = 0;
function installAdminPasswordVisibility(root = document) {
  root.querySelectorAll?.('input[type="password"]').forEach((input) => {
    if (input.dataset.ptgPasswordVisibility === 'ready') return;
    input.dataset.ptgPasswordVisibility = 'ready';
    if (!input.id) input.id = `ptg-admin-password-${++passwordVisibilitySequence}`;
    const wrapper = document.createElement('span');
    wrapper.className = 'ptg-password-control';
    wrapper.dir = 'ltr';
    input.parentNode.insertBefore(wrapper, input);
    wrapper.append(input);
    const toggle = document.createElement('button');
    toggle.type = 'button'; toggle.className = 'ptg-password-toggle';
    toggle.setAttribute('aria-controls', input.id);
    toggle.setAttribute('aria-pressed', 'false');
    toggle.setAttribute('aria-label', 'نمایش رمز عبور');
    toggle.title = 'نمایش رمز عبور'; toggle.innerHTML = adminIcon('eye');
    toggle.addEventListener('click', () => {
      const visible = input.type === 'password';
      input.type = visible ? 'text' : 'password';
      toggle.setAttribute('aria-pressed', String(visible));
      toggle.setAttribute('aria-label', visible ? 'پنهان کردن رمز عبور' : 'نمایش رمز عبور');
      toggle.title = visible ? 'پنهان کردن رمز عبور' : 'نمایش رمز عبور';
      toggle.innerHTML = adminIcon(visible ? 'eyeOff' : 'eye');
      input.focus({ preventScroll: true });
    });
    wrapper.append(toggle);
  });
}
installAdminPasswordVisibility(document);
if (document.body && window.MutationObserver) {
  new MutationObserver((records) => records.forEach((record) => record.addedNodes.forEach((node) => {
    if (node.nodeType === Node.ELEMENT_NODE) installAdminPasswordVisibility(node);
  }))).observe(document.body, { childList: true, subtree: true });
}
function adminRewardIcon(value) {
  const named = { gift: 'gift', award: 'award', spark: 'spark', target: 'target', birthday: 'cake', star: 'star', diamond: 'diamond', gamepad: 'gamepad' };
  const legacy = new Map([
    ["\u{1F381}", 'gift'], ["\u{1F3C6}", 'award'], ["\u{2728}", 'spark'],
    ["\u{1F3AF}", 'target'], ["\u{1F382}", 'star'], ["\u{1F31F}", 'star'],
    ["\u{1F48E}", 'diamond'], ["\u{1F3AE}", 'gamepad'],
  ]);
  const key = String(value || '');
  return adminIcon(named[key] || legacy.get(key) || 'gift');
}
const ADMIN_TIME_ZONE = 'Asia/Tehran';
const adminDateTimeFormat = new Intl.DateTimeFormat('fa-IR', {
  calendar: 'persian', timeZone: ADMIN_TIME_ZONE, year: 'numeric', month: '2-digit', day: '2-digit',
  hour: '2-digit', minute: '2-digit', hourCycle: 'h23', timeZoneName: 'short',
});
function dateTime(value) {
  const timestamp = Number(value || 0);
  return timestamp > 0 ? adminDateTimeFormat.format(new Date(timestamp * 1000)) : '—';
}
function scheduleDateTime(value) {
  const timestamp = Number(value || 0);
  if (!Number.isFinite(timestamp) || timestamp <= 0) return '—';
  const options = {
    calendar: 'persian', timeZone: ADMIN_TIME_ZONE, weekday: 'long',
    day: 'numeric', month: 'long', year: 'numeric',
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  };
  if (Math.trunc(timestamp) % 60 !== 0) options.second = '2-digit';
  return new Intl.DateTimeFormat('fa-IR', options).format(new Date(timestamp * 1000));
}
const adminClockDateFormat = new Intl.DateTimeFormat('fa-IR', {
  calendar: 'persian', timeZone: ADMIN_TIME_ZONE, weekday: 'long',
  year: 'numeric', month: 'long', day: 'numeric',
});
const adminClockTimeFormat = new Intl.DateTimeFormat('fa-IR', {
  timeZone: ADMIN_TIME_ZONE, hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
});
function paintAdminClock() {
  const date = document.getElementById('admin-tehran-date');
  const time = document.getElementById('admin-tehran-time');
  if (!date || !time) return;
  const now = new Date();
  const iso = now.toISOString();
  date.textContent = adminClockDateFormat.format(now);
  time.textContent = adminClockTimeFormat.format(now);
  date.dateTime = time.dateTime = iso;
}
paintAdminClock();
window.setInterval(paintAdminClock, 30_000);
function tehranDateTimeInput(value) {
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone: ADMIN_TIME_ZONE, year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  }).formatToParts(new Date(Number(value || 0) * 1000));
  const p = Object.fromEntries(parts.map(({ type, value: part }) => [type, part]));
  return `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}`;
}
function tehranInputToUnix(value) {
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})$/.exec(String(value || ''));
  if (!match) return null;
  const target = Date.UTC(+match[1], +match[2] - 1, +match[3], +match[4], +match[5]);
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone: ADMIN_TIME_ZONE, year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
  }).formatToParts(new Date(target));
  const p = Object.fromEntries(parts.map(({ type, value: part }) => [type, part]));
  const represented = Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour, +p.minute, +p.second);
  return Math.floor((target - (represented - target)) / 1000);
}
function standaloneAdminDialog(kind, message, value = '', options = {}) {
  let dialog = document.getElementById('ptg-admin-action-dialog');
  if (!dialog) {
    dialog = document.createElement('dialog');
    dialog.id = 'ptg-admin-action-dialog';
    dialog.className = 'admin-confirm-dialog';
    dialog.setAttribute('aria-labelledby', 'ptg-admin-action-title');
    dialog.setAttribute('aria-describedby', 'ptg-admin-action-message');
    dialog.innerHTML = `<form class="admin-confirm-card" novalidate>
      <span class="admin-confirm-kicker">PLAY THE GAME · پنل برگزارکننده</span>
      <h2 id="ptg-admin-action-title">تأیید عملیات</h2>
      <p id="ptg-admin-action-message"></p>
      <input id="ptg-admin-action-input" class="admin-confirm-input" type="text" autocomplete="off" hidden>
      <div class="admin-confirm-buttons">
        <button type="button" id="ptg-admin-action-cancel" class="btn ghost">انصراف</button>
        <button type="submit" id="ptg-admin-action-accept" class="btn danger">تأیید</button>
      </div>
    </form>`;
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog && dialog.open) dialog.close('cancel');
    });
    dialog.addEventListener('cancel', (event) => {
      event.preventDefault();
      if (dialog.open) dialog.close('cancel');
    });
    dialog.querySelector('form').addEventListener('submit', (event) => {
      event.preventDefault();
      if (dialog.open) dialog.close('accept');
    });
    dialog.querySelector('#ptg-admin-action-cancel').addEventListener('click', () => {
      if (dialog.open) dialog.close('cancel');
    });
    document.body.appendChild(dialog);
  }
  if (dialog.open) return Promise.resolve(kind === 'prompt' ? null : false);
  const input = dialog.querySelector('#ptg-admin-action-input');
  const accept = dialog.querySelector('#ptg-admin-action-accept');
  dialog.querySelector('#ptg-admin-action-title').textContent = options.title ||
    (kind === 'prompt' ? 'ورود اطلاعات' : 'تأیید عملیات');
  dialog.querySelector('#ptg-admin-action-message').textContent = String(message || '');
  input.hidden = kind !== 'prompt';
  input.value = kind === 'prompt' ? String(value ?? '') : '';
  input.setAttribute('aria-label', options.inputLabel || 'متن');
  dialog.querySelector('#ptg-admin-action-cancel').textContent = options.cancelText || 'انصراف';
  accept.textContent = options.acceptText || (kind === 'prompt' ? 'ثبت' : 'تأیید');
  return new Promise((resolve) => {
    dialog.addEventListener('close', () => {
      resolve(kind === 'prompt' ? (dialog.returnValue === 'accept' ? input.value : null)
        : dialog.returnValue === 'accept');
    }, { once: true });
    dialog.showModal();
    requestAnimationFrame(() => (kind === 'prompt' ? input : accept).focus());
  });
}

const askConfirmation = (message, options) => window.PTGDialog?.confirm
  ? window.PTGDialog.confirm(message, options)
  : standaloneAdminDialog('confirm', message, '', options);
const askPrompt = (message, value, options) => window.PTGDialog?.prompt
  ? window.PTGDialog.prompt(message, value, options)
  : standaloneAdminDialog('prompt', message, value, options);

function inlineSaveStatus(id, state, message) {
  const el = $('#' + id);
  if (!el) return;
  el.dataset.state = state;
  el.textContent = message;
}

function savedAtLabel() {
  return dateTime(Date.now() / 1000);
}

function selectedStageGames() {
  const picker = $('#f-games');
  const selected = new Set($$('input[type="checkbox"]', picker).filter((input) => input.checked).map((input) => input.value));
  return GAME_ORDER.filter((mode) => selected.has(mode));
}

const RESULT_AFFECTING_STAGE_FIELDS = [
  'games', 'time', 'shields', 'bonus', 'lang', 'level', 'auto', 'start_at', 'end_at',
];
const MAX_STAGE_WINDOW_SECONDS = 30 * 24 * 60 * 60;
const STAGE_SCHEDULE_UNITS = Object.freeze({
  seconds: { seconds: 1, max: MAX_STAGE_WINDOW_SECONDS, label: 'ثانیه' },
  minutes: { seconds: 60, max: MAX_STAGE_WINDOW_SECONDS / 60, label: 'دقیقه' },
  hours: { seconds: 60 * 60, max: MAX_STAGE_WINDOW_SECONDS / 3600, label: 'ساعت' },
  days: { seconds: 24 * 60 * 60, max: 30, label: 'روز' },
});
function stageDurationFromSeconds(value) {
  const seconds = Number(value);
  if (!Number.isSafeInteger(seconds) || seconds <= 0) return { value: '', unit: 'hours' };
  if (seconds % STAGE_SCHEDULE_UNITS.days.seconds === 0) {
    return { value: String(seconds / STAGE_SCHEDULE_UNITS.days.seconds), unit: 'days' };
  }
  if (seconds % STAGE_SCHEDULE_UNITS.hours.seconds === 0) {
    return { value: String(seconds / STAGE_SCHEDULE_UNITS.hours.seconds), unit: 'hours' };
  }
  if (seconds % STAGE_SCHEDULE_UNITS.minutes.seconds === 0) {
    return { value: String(seconds / STAGE_SCHEDULE_UNITS.minutes.seconds), unit: 'minutes' };
  }
  return { value: String(seconds), unit: 'seconds' };
}
function setStageWindowBounds() {
  const input = $('#f-window');
  const unit = $('#f-window-unit')?.value || 'hours';
  if (!input) return;
  input.max = String(STAGE_SCHEDULE_UNITS[unit]?.max || STAGE_SCHEDULE_UNITS.hours.max);
}
function stageResultsWouldBeAffected(saved, next) {
  return Number(saved?.stage) === Number(next?.stage)
    && RESULT_AFFECTING_STAGE_FIELDS.some((field) => JSON.stringify(saved?.[field]) !== JSON.stringify(next?.[field]));
}

function stageFormBody() {
  const games = selectedStageGames();
  const body = {
    title: $('#f-title')?.value.trim() || '',
    stage: +($('#f-stage')?.value || 0) || 1,
    games,
    mode: games[0] || '',
    lang: $('#f-lang')?.value || 'js',
    level: +($('#f-level')?.value || 0),
    time: +($('#f-time')?.value || 0),
    shields: +($('#f-shields')?.value || 0),
    bonus: +($('#f-bonus')?.value || 0),
    auto: SCHED === 'auto' ? 1 : 0,
  };
  if (SCHED === 'auto') {
    const startInput = $('#f-start');
    const durationInput = $('#f-window');
    const unitInput = $('#f-window-unit');
    const startValue = startInput?.value || '';
    const durationValue = durationInput?.value.trim() || '';
    const durationUnit = unitInput?.value || 'hours';
    const originalStartValue = startInput?.dataset.originalValue || '';
    const originalDurationValue = durationInput?.dataset.originalValue || '';
    const originalDurationUnit = durationInput?.dataset.originalUnit || '';
    const unchanged = startValue === originalStartValue
      && durationValue === originalDurationValue && durationUnit === originalDurationUnit;
    const originalStartAt = Number(startInput?.dataset.originalEpoch || 0);
    const originalEndAt = Number(durationInput?.dataset.originalEndEpoch || 0);
    const sameStart = startValue === originalStartValue && originalStartAt > 0;
    const startAt = sameStart ? originalStartAt : (startValue ? tehranInputToUnix(startValue) : null);
    const sameDuration = durationValue === originalDurationValue && durationUnit === originalDurationUnit;
    const originalDurationSeconds = Number(durationInput?.dataset.originalSeconds || 0);
    const unit = STAGE_SCHEDULE_UNITS[durationUnit];
    const numericValue = /^-?\d+$/.test(durationValue) ? Number(durationValue) : NaN;
    const durationSeconds = sameDuration
      ? originalDurationSeconds
      : (Number.isSafeInteger(numericValue) && unit ? numericValue * unit.seconds : null);
    body.start_at = startAt;
    body.end_at = unchanged && originalStartAt > 0
      ? originalEndAt
      : (startAt != null && durationSeconds != null ? startAt + durationSeconds : null);
  }
  return body;
}

function stageScheduleMatchesSaved(formBody, savedForm = null) {
  const saved = savedForm || (STAGE_SAVED_FORM ? JSON.parse(STAGE_SAVED_FORM) : null);
  return Number(saved?.auto) === 1
    && Number(saved?.start_at) === Number(formBody?.start_at)
    && Number(saved?.end_at) === Number(formBody?.end_at);
}

function validateStageSchedule(formBody, savedForm = null) {
  if (SCHED !== 'auto') return '';
  const saved = savedForm || (STAGE_SAVED_FORM ? JSON.parse(STAGE_SAVED_FORM) : null);
  const unchanged = stageScheduleMatchesSaved(formBody, saved);
  const startAt = Number(formBody?.start_at);
  const endAt = Number(formBody?.end_at);
  if (!Number.isSafeInteger(startAt) || startAt <= 0) {
    return 'برای زمان‌بندی خودکار، تاریخ و ساعت شروع را به وقت تهران وارد کن.';
  }
  if (unchanged && endAt === 0) return '';
  if (!Number.isSafeInteger(endAt) || endAt <= startAt) {
    return 'زمان پایان باید پس از زمان شروع باشد.';
  }
  if (endAt - startAt > MAX_STAGE_WINDOW_SECONDS && !unchanged) {
    return 'مدت مسابقه نمی‌تواند بیشتر از ۳۰ روز باشد.';
  }
  if (startAt <= Math.floor(Date.now() / 1000) && !unchanged) {
    return 'زمان شروع نمی‌تواند در گذشته باشد؛ زمان آینده‌ای انتخاب کن.';
  }
  return '';
}

function updateSchedulePreview() {
  const preview = $('#f-schedule-preview');
  if (!preview) return;
  if (SCHED !== 'auto') {
    preview.dataset.state = 'idle';
    preview.textContent = 'در حالت دستی، مرحله تا زمان بستن دستی باز می‌ماند.';
    return;
  }
  const formBody = stageFormBody();
  const validation = validateStageSchedule(formBody);
  if (validation) {
    preview.dataset.state = 'error';
    preview.textContent = validation;
    return;
  }
  if (Number(formBody.end_at) === 0) {
    preview.dataset.state = 'idle';
    preview.textContent = 'این زمان‌بندی قدیمی پایان ثبت‌شده ندارد؛ برای زمان‌بندی تازه، مدت را وارد کن.';
    return;
  }
  const value = Number($('#f-window')?.value);
  const unit = STAGE_SCHEDULE_UNITS[$('#f-window-unit')?.value || 'hours'];
  const durationLabel = Number.isSafeInteger(value) && unit
    ? `${fmt(value)} ${unit.label}` : `${fmt(Number(formBody.end_at) - Number(formBody.start_at))} ثانیه`;
  preview.dataset.state = 'success';
  preview.textContent = `بازهٔ مسابقه به وقت تهران — شروع: ${scheduleDateTime(formBody.start_at)} · پایان: ${scheduleDateTime(formBody.end_at)} · مدت: ${durationLabel}.`;
}

function settingsFormBody() {
  return {
    site_title: $('#s-title')?.value || '',
    site_subtitle: $('#s-sub')?.value || '',
    registration_open: $('#s-reg')?.checked ? '1' : '0',
    majors: ($('#s-majors')?.value || '').split('\n').map((value) => value.trim()).filter(Boolean),
  };
}

function updateStageSaveStatus() {
  if (STAGE_SAVED_FORM === null) return;
  const dirty = JSON.stringify(stageFormBody()) !== STAGE_SAVED_FORM;
  inlineSaveStatus('save-msg', dirty ? 'dirty' : 'success', dirty
    ? 'تغییرات ذخیره‌نشده — برای اعمال آن‌ها «ذخیره» را بزن.'
    : 'همهٔ تغییرات ذخیره شده‌اند.');
}

function updateSettingsSaveStatus() {
  if (SETTINGS_SAVED_FORM === null) return;
  const dirty = JSON.stringify(settingsFormBody()) !== SETTINGS_SAVED_FORM;
  inlineSaveStatus('settings-save-status', dirty ? 'dirty' : 'success', dirty
    ? 'تغییرات ذخیره‌نشده — برای اعمال آن‌ها «ذخیرهٔ تنظیمات» را بزن.'
    : 'همهٔ تغییرات ذخیره شده‌اند.');
}

let TOKEN = sessionStorage.getItem('ptg.admin') || '';
let OVERVIEW = null;
let SCHED = 'manual';
let PLAYER_PAGE = 1;
let FEEDBACK_PAGE = 1;
let RESULT_PAGE = 1;
let ANTICHEAT_PAGE = 1;
let ANTICHEAT_REQUEST_ID = 0;
let RESULTS_META = null;
let RESULTS_RESET_REQUEST_ID = 0;
let RESULT_EDIT_ID = null;
let REWARD_PLAYER_ID = null;
let REWARD_PLAYER_NAME = '';
let REWARD_PAGE = 1;
let REWARD_REQUEST_ID = 0;
let ADMIN_REWARDS_PAGE = 1;
let ADMIN_REWARDS_REQUEST_ID = 0;
let REWARD_CANDIDATES_PAGE = 1;
let REWARD_CANDIDATES_REQUEST_ID = 0;
let REWARD_STAGE_REQUEST_ID = 0;
let REWARD_CANDIDATE_SEARCH_TIMER = 0;
let REWARD_LIST_SEARCH_TIMER = 0;
let REWARD_SELECTED_PLAYERS = new Set();
let REWARD_CANDIDATES = [];
let ADMIN_REWARDS_BY_ID = new Map();
let PLAYER_REQUEST_ID = 0;
let FEEDBACK_REQUEST_ID = 0;
let RESULT_REQUEST_ID = 0;
let RESULT_SEARCH_TIMER = 0;
let DASH_REQUEST_ID = 0;
let PASSWORD_PLAYER_ID = null;
let GAME_ORDER = [];
let STAGE_PROGRESS = { results: 0, rounds: 0, active_rounds: 0 };
let STAGE_SAVED_FORM = null;
let PURGE_STATE_KNOWN = false;
let PURGE_CONTEST_OPEN = true;
let PURGE_STATUS_ERROR = '';
let PURGE_STATUS_TIMER = null;
let STAGE_EDIT_VERSION = 0;
let STAGE_REQUEST_ID = 0;
const STAGE_TOUCHED_FIELDS = new Set();
let SETTINGS_SAVED_FORM = null;
let STAGE_COUNTDOWN_TIMER = null;
let STAGE_RECHECKING = false;
let STAGE_RECHECK_AFTER = 0;
const PAGE_SIZE = 50;
const REWARD_PAGE_SIZE = 50;
const ADMIN_REWARDS_PAGE_SIZE = 50;
const REWARD_CANDIDATES_PAGE_SIZE = 20;
const REWARD_TYPE_NAMES = {
  recharge_code: 'کد شارژ', educational_subscription: 'اشتراک آموزشی', ebook: 'کتاب الکترونیکی',
  digital_certificate: 'گواهی دیجیتال', special_badge: 'نشان ویژه', mentoring_session: 'جلسهٔ منتورینگ',
  discount_code: 'کد تخفیف', other: 'سایر',
};
const REWARD_STATUS_NAMES = { awarded: 'اهداشده', redeemed: 'استفاده‌شده', expired: 'منقضی‌شده', cancelled: 'لغوشده' };
const REWARD_DELIVERY_NAMES = { pending: 'در انتظار تحویل', delivered: 'تحویل‌شده' };

/* ---------- API ---------- */
async function api(path, body, method) {
  const h = { 'Content-Type': 'application/json' };
  if (TOKEN) h.Authorization = 'Bearer ' + TOKEN;
  let res;
  try {
    res = await fetch(path, {
      method: method || (body === undefined ? 'GET' : 'POST'),
      headers: h, body: body === undefined ? undefined : JSON.stringify(body), cache: 'no-store',
    });
  } catch { throw new Error('اتصال به سرور قطع است'); }
  const ctype = res.headers.get('Content-Type') || '';
  if (ctype.includes('csv') || ctype.includes('sqlite')) return res.blob();
  let d = {};
  try { d = await res.json(); } catch {}
  if (!res.ok) {
    if (res.status === 403 && TOKEN && !path.includes('/login')) logout();
    throw Object.assign(new Error(d.error || 'خطای ' + res.status), { status: res.status });
  }
  return d;
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  anchor.rel = 'noopener';
  anchor.style.position = 'fixed';
  anchor.style.left = '-10000px';
  anchor.style.top = '0';
  document.body.appendChild(anchor);
  try {
    anchor.click();
  } catch (error) {
    anchor.remove();
    URL.revokeObjectURL(url);
    throw error;
  }
  // Safari/iOS may consume the object URL after click returns; keep it alive long
  // enough for the browser's download handoff, then release both resources.
  window.setTimeout(() => {
    anchor.remove();
    URL.revokeObjectURL(url);
  }, 60_000);
}

/* ---------- توست ---------- */
function toast(msg, kind = '') {
  let box = $('#toasts');
  if (!box) { box = document.createElement('div'); box.id = 'toasts'; adminRoot().appendChild(box); }
  const el = document.createElement('div');
  el.className = 'toast ' + kind;
  el.textContent = msg;
  box.appendChild(el);
  setTimeout(() => { el.style.opacity = '0'; el.style.transition = 'opacity .3s'; setTimeout(() => el.remove(), 320); }, 3200);
}

/* ---------- ورود/خروج ---------- */
function logout() {
  TOKEN = '';
  sessionStorage.removeItem('ptg.admin');
  location.replace('/admin');
}

function showAdminLogin(message = '') {
  const login = $('#admin-login');
  if (!login) return logout();
  $('#panel').hidden = true;
  login.hidden = false;
  const form = $('#admin-login-form');
  const password = $('#admin-login-password');
  const status = $('#admin-login-status');
  if (message) status.textContent = message;
  form.onsubmit = async (event) => {
    event.preventDefault();
    const submit = $('button[type="submit"]', form);
    submit.disabled = true;
    status.textContent = 'در حال بررسی رمز…';
    try {
      const result = await api('/api/admin/login', { password: password.value });
      if (!result?.token) throw new Error('نشست مدیریت از سرور دریافت نشد.');
      TOKEN = String(result.token);
      sessionStorage.setItem('ptg.admin', TOKEN);
      password.value = '';
      login.hidden = true;
      status.textContent = '';
      const root = adminRoot();
      if (root.dataset) root.dataset.mounted = '0';
      document.body.dataset.mounted = '0';
      await window.PTGAdminMount();
    } catch (error) {
      status.textContent = error.message || 'ورود انجام نشد؛ رمز را بررسی کن.';
      password.focus();
    } finally { submit.disabled = false; }
  };
  requestAnimationFrame(() => password.focus());
}
function showTab(tab) {
  $$('.tab').forEach((t) => t.classList.toggle('on', t.id === 'tab-' + tab));
  $$('.tabs button').forEach((b) => b.classList.toggle('on', b.dataset.tab === tab));
  if (tab === 'dash') loadDash();
  if (tab === 'stage') loadStage();
  if (tab === 'players') loadPlayers();
  if (tab === 'rewards') { loadAdminRewards(); loadRewardCandidates(); }
  if (tab === 'feedback') loadFeedback();
  if (tab === 'results') loadResults();
  if (tab === 'anticheat') loadAnticheat();
  if (tab === 'settings') loadSettings();
}

function paintGameOrder() {
  const picker = $('#f-games');
  if (!picker) return;
  const rows = $$('.game-option', picker);
  const selected = new Set($$('input[type="checkbox"]', picker).filter((input) => input.checked).map((input) => input.value));
  GAME_ORDER = GAME_ORDER.filter((mode, index, order) => selected.has(mode) && order.indexOf(mode) === index);
  const rowsByMode = new Map(rows.map((row) => [row.dataset.mode, row]));
  const selectedRows = GAME_ORDER.map((mode) => rowsByMode.get(mode)).filter(Boolean);
  const selectedModes = new Set(GAME_ORDER);
  const orderedRows = [...selectedRows, ...rows.filter((row) => !selectedModes.has(row.dataset.mode))];
  if (orderedRows.some((row, index) => row !== rows[index])) {
    const fragment = document.createDocumentFragment();
    orderedRows.forEach((row) => fragment.appendChild(row));
    picker.appendChild(fragment);
  }
  orderedRows.forEach((row) => {
    const index = GAME_ORDER.indexOf(row.dataset.mode);
    const rank = $('.game-order-number', row);
    if (rank) rank.textContent = index < 0 ? '—' : `#${fmt(index + 1)}`;
    row.classList.toggle('not-selected', index < 0);
    const up = $('[data-game-move="up"]', row);
    const down = $('[data-game-move="down"]', row);
    if (up) up.disabled = index <= 0;
    if (down) down.disabled = index < 0 || index >= GAME_ORDER.length - 1;
  });
}

/* ============================================================
   داشبورد
   ============================================================ */
function updatePurgeSubmit() {
  const input = $('#player-purge-confirm');
  const submit = $('#player-purge-submit');
  if (!input || !submit) return;
  const exactPhrase = input.value === 'حذف همه';
  submit.disabled = !PURGE_STATE_KNOWN || PURGE_CONTEST_OPEN || !exactPhrase;
}

function renderPurgeAvailabilityNotice() {
  const dialog = $('#player-purge-dialog');
  const notice = $('#player-purge-stage-status');
  const blocked = !PURGE_STATE_KNOWN || PURGE_CONTEST_OPEN;
  if (!notice) return;
  notice.hidden = !dialog?.open || !blocked;
  if (dialog?.open && blocked) inlineSaveStatus('player-purge-stage-status', 'error', PURGE_STATE_KNOWN
    ? 'مرحلهٔ مسابقه باز است؛ تا زمانی که آن را ببندی، ورود عبارت هم پاک‌سازی را فعال نمی‌کند.'
    : `وضعیت مرحله از سرور تأیید نشد${PURGE_STATUS_ERROR ? `: ${PURGE_STATUS_ERROR}` : ''}؛ برای جلوگیری از آسیب، پاک‌سازی قفل ماند.`);
}

function applyPurgeAvailability(stage, error = '') {
  PURGE_STATE_KNOWN = !!stage && typeof stage === 'object';
  PURGE_CONTEST_OPEN = PURGE_STATE_KNOWN
    ? stage.state === 'open' || Number(stage.open) === 1
    : true;
  PURGE_STATUS_ERROR = PURGE_STATE_KNOWN ? '' : String(error?.message || error || '');
  const blocked = !PURGE_STATE_KNOWN || PURGE_CONTEST_OPEN;
  const trigger = $('#btn-purge-participants');
  const input = $('#player-purge-confirm');
  const accessHint = $('#participant-purge-access');
  if (trigger) {
    trigger.disabled = blocked;
    trigger.title = blocked
      ? (PURGE_STATE_KNOWN ? 'پاک‌سازی تا بسته‌شدن مرحلهٔ فعال غیرفعال است.' : 'وضعیت مرحله از سرور تأیید نشده؛ پاک‌سازی امن غیرفعال ماند.')
      : 'مرحله بسته است؛ برای پاک‌سازی عبارت دقیق را وارد کن.';
  }
  if (input) input.disabled = blocked;
  if (accessHint) accessHint.textContent = !PURGE_STATE_KNOWN
    ? 'وضعیت مرحله از سرور تأیید نشده؛ پاک‌سازی برای ایمنی غیرفعال است.'
    : PURGE_CONTEST_OPEN
      ? 'مرحلهٔ فعال باز است؛ پاک‌سازی هم در پنل و هم در سرور قفل می‌ماند تا مرحله بسته شود.'
      : 'مرحله بسته است؛ پاک‌سازی فقط پس از واردکردن دقیق عبارت تأیید فعال می‌شود.';
  renderPurgeAvailabilityNotice();
  updatePurgeSubmit();
}

async function refreshPurgeAvailability() {
  try {
    const data = await api('/api/admin/active');
    if (!data?.stage) throw new Error('وضعیت مرحله در پاسخ سرور موجود نیست');
    applyPurgeAvailability(data.stage);
    return PURGE_STATE_KNOWN && !PURGE_CONTEST_OPEN;
  } catch (error) {
    applyPurgeAvailability(null, error);
    return false;
  }
}

async function loadDash() {
  const requestId = ++DASH_REQUEST_ID;
  $('#dash-top')?.remove();
  let d;
  try { d = await api('/api/admin/overview'); }
  catch (e) { if (requestId === DASH_REQUEST_ID) toast(e.message, 'err'); return; }
  if (requestId !== DASH_REQUEST_ID) return;
  OVERVIEW = d;
  const s = d.stats;
  $('#stats').innerHTML = `
    <div class="stat"><b>${statFmt(s.players)}</b><span>بازیکن ثبت‌نام‌شده</span></div>
    <div class="stat"><b>${statFmt(s.participants)}</b><span>شرکت‌کنندهٔ مسابقه</span></div>
    <div class="stat"><b>${statFmt(s.results)}</b><span>نتیجهٔ ثبت‌شده</span></div>
    <button type="button" class="stat stat-action" id="stat-flags" aria-label="باز کردن فهرست بررسی پرچم‌های ضدتقلب" aria-controls="tab-anticheat">
      <b>${statFmt(s.flags)}</b><span>پرچم ضدتقلب · بازبینی</span>
    </button>
    <div class="stat"><b>${statFmt(s.new_feedback)}</b><span>بازخورد جدید</span></div>`;
  $('#stat-flags').onclick = () => showTab('anticheat');

  const st = d.stage;
  applyPurgeAvailability(st);
  const names = { open: 'باز', closed: 'بسته', soon: 'به‌زودی' };
  $('#state-pill').textContent = names[st.state] || st.state;
  $('#state-pill').className = 'pill' + (st.state === 'open' ? '' : st.state === 'soon' ? ' soon' : ' off');
  const levelName = { 1: 'آسان', 2: 'متوسط', 3: 'سخت' }[st.level] || st.level;
  const scheduleDetails = Number(st.auto) === 1 && Number(st.start_at) > 0
    ? `<span>شروع: <b style="color:var(--txt)">${esc(scheduleDateTime(st.start_at))} به وقت تهران</b></span>
       <span>پایان: <b style="color:var(--txt)">${Number(st.end_at) > 0 ? `${esc(scheduleDateTime(st.end_at))} به وقت تهران` : 'برای این زمان‌بندی پایان ثبت نشده'}</b></span>`
    : '<span>زمان‌بندی: <b style="color:var(--txt)">دستی — باز یا بسته‌کردن با برگزارکننده است</b></span>';
  $('#current-info').innerHTML = `
    <div style="font-family:var(--f-title);font-size:1.3rem;color:var(--txt);margin-bottom:8px">${esc(st.title || 'مرحلهٔ ' + st.stage)}</div>
    <div style="display:flex;gap:16px;flex-wrap:wrap;font-size:.82rem;line-height:1.8">
      <span>بازی‌ها: <b style="color:var(--txt)">${esc((st.games || [st.mode]).map((m) => (OVERVIEW.modes || {})[m] || m).join('، '))}</b></span>
      <span>سطح: <b style="color:var(--txt)">${esc(levelName)}</b></span>
      <span>زمان: <b style="color:var(--txt)">${num(st.time, ' ثانیه')}</b></span>
      <span>شیلد: <b style="color:var(--txt)">${num(st.shields)}</b></span>
      <span>جایزه: <b style="color:var(--txt)">${num(st.bonus, ' ثانیه')}</b></span>
      ${scheduleDetails}
    </div>`;
  $('#audit').innerHTML = (d.audit || []).slice(0, 14).map((a) =>
    `<div class="audit-item"><time class="t" datetime="${new Date(a.at * 1000).toISOString()}">${esc(dateTime(a.at))}</time>` +
    `<span class="a">${esc(a.action_label || a.action)}</span><span class="d">${esc(a.detail_summary || a.detail || '')}</span></div>`
  ).join('') || '<div class="hint">هنوز فعالیتی نیست</div>';

  // Rebuild the all-time leaders card on every successful response, including empty resets.
  const card = document.createElement('div');
  card.className = 'card';
  card.id = 'dash-top';
  card.innerHTML = `<div class="card-head"><h2>برترین‌های همهٔ مراحل</h2></div>` + (d.top?.length
    ? `<div class="table-wrap"><table><thead><tr><th>#</th><th>نام</th><th>بازی</th><th>خط‌ها</th><th>امتیاز</th></tr></thead><tbody>
      ${d.top.map((r, i) => `<tr><td class="num">${fmt(i + 1)}</td><td>${esc(r.name)}</td>
        <td>${esc((OVERVIEW.modes || {})[r.mode] || r.mode)}</td><td class="num" data-label="خطوط">${esc(r.lines)}</td>
        <td class="num" data-label="امتیاز" style="color:var(--cyan)">${fmt(r.score)}</td></tr>`).join('')}
      </tbody></table></div>`
    : '<p class="hint">هنوز نتیجه‌ای برای نمایش در جدول برترین‌ها ثبت نشده است.</p>');
  $('#tab-dash').appendChild(card);
}

/* ============================================================
   مرحله
   ============================================================ */
function stageBodyFromServer(stage) {
  const games = Array.isArray(stage.games) && stage.games.length
    ? stage.games.map(String) : [String(stage.mode || 'sort')];
  const body = {
    title: String(stage.title || '').trim() || `مرحلهٔ ${Number(stage.stage) || 1}`,
    stage: Math.max(1, Number(stage.stage) || 1),
    games,
    mode: games[0] || 'sort',
    lang: stage.lang || 'js',
    level: Number(stage.level) || 2,
    time: Number(stage.time) || 30,
    shields: Number(stage.shields) || 0,
    bonus: Number(stage.bonus) || 0,
    auto: Number(stage.auto) ? 1 : 0,
  };
  if (body.auto) {
    body.start_at = Number(stage.start_at) || 0;
    body.end_at = Number(stage.end_at) || 0;
  }
  return body;
}

function applyStageScheduleForm(stage) {
  const startInput = $('#f-start');
  const durationInput = $('#f-window');
  const unitInput = $('#f-window-unit');
  const automatic = Number(stage.auto) === 1;
  const startAt = automatic ? Number(stage.start_at) || 0 : 0;
  const endAt = automatic ? Number(stage.end_at) || 0 : 0;
  const durationSeconds = startAt > 0 && endAt > startAt ? endAt - startAt : 0;
  const parts = stageDurationFromSeconds(durationSeconds);
  startInput.value = startAt > 0 ? tehranDateTimeInput(startAt) : '';
  if (durationSeconds > 0) {
    durationInput.value = parts.value;
    unitInput.value = parts.unit;
  } else if (automatic && startAt > 0) {
    durationInput.value = '';
    unitInput.value = 'hours';
  } else {
    durationInput.value = '24';
    unitInput.value = 'hours';
  }
  startInput.dataset.originalValue = startInput.value;
  startInput.dataset.originalEpoch = String(startAt);
  durationInput.dataset.originalValue = durationInput.value;
  durationInput.dataset.originalUnit = unitInput.value;
  durationInput.dataset.originalSeconds = String(durationSeconds || (automatic && startAt > 0 ? 0 : 24 * 3600));
  durationInput.dataset.originalEndEpoch = String(endAt);
  setStageWindowBounds();
}

function paintStageNote(stage) {
  const note = $('#stage-note');
  if (!note) return;
  if (STAGE_COUNTDOWN_TIMER) clearInterval(STAGE_COUNTDOWN_TIMER);
  STAGE_COUNTDOWN_TIMER = null;
  if (stage.state === 'soon' && Number(stage.start_at) > 0) {
    const serverOffsetMs = Number(stage.now) > 0 ? Number(stage.now) * 1000 - Date.now() : 0;
    const tick = () => {
      const remaining = Math.max(0, Math.ceil(Number(stage.start_at) - (Date.now() + serverOffsetMs) / 1000));
      if (remaining > 0) {
        note.innerHTML = `مرحله به‌صورت خودکار در <b>${fmt(Math.floor(remaining / 60))} دقیقه و ${fmt(remaining % 60)} ثانیه</b> باز می‌شود.`;
        return;
      }
      note.textContent = 'زمان شروع رسیده؛ در حال بررسی وضعیت از سرور…';
      if (STAGE_RECHECKING || Date.now() < STAGE_RECHECK_AFTER) return;
      STAGE_RECHECKING = true;
      STAGE_RECHECK_AFTER = Date.now() + 5000;
      api('/api/admin/active').then((latest) => {
        if (latest?.stage) paintStageNote(latest.stage);
      }).catch(() => {
        note.textContent = 'زمان شروع رسیده اما تأیید سرور دریافت نشد؛ دوباره تلاش می‌شود.';
      }).finally(() => { STAGE_RECHECKING = false; });
    };
    tick();
    STAGE_COUNTDOWN_TIMER = setInterval(tick, 1000);
  } else if (stage.state === 'open') {
    const closing = Number(stage.auto) === 1 && Number(stage.end_at) > 0
      ? ` پایان زمان‌بندی‌شده: ${scheduleDateTime(stage.end_at)} به وقت تهران.` : '';
    note.textContent = `مرحله باز است — بازیکن‌ها می‌توانند بازی کنند.${closing}`;
  } else {
    note.textContent = 'مرحله بسته است.';
  }
}

function applyStageForm(stage) {
  const picker = $('#f-games');
  const available = new Set($$('input[type="checkbox"]', picker).map((input) => input.value));
  const configured = Array.isArray(stage.games) && stage.games.length ? stage.games.map(String) : [String(stage.mode || 'sort')];
  GAME_ORDER = [...new Set(configured.filter((mode) => available.has(mode)))];
  $$('input[type="checkbox"]', picker).forEach((input) => { input.checked = GAME_ORDER.includes(input.value); });
  paintGameOrder();
  STAGE_PROGRESS = {
    results: Number(stage.progress?.results || 0), rounds: Number(stage.progress?.rounds || 0),
    active_rounds: Number(stage.progress?.active_rounds || 0),
  };
  $('#f-title').value = stage.title || '';
  $('#f-stage').value = stage.stage;
  $('#f-lang').value = stage.lang;
  $('#f-level').value = stage.level;
  $('#f-time').value = stage.time;
  $('#f-shields').value = stage.shields;
  $('#f-bonus').value = stage.bonus;
  SCHED = Number(stage.auto) ? 'auto' : 'manual';
  $$('#sched-seg button').forEach((button) => button.classList.toggle('on', button.dataset.mode === SCHED));
  $('#sched-auto').hidden = SCHED !== 'auto';
  applyStageScheduleForm(stage);
  $('#stage-editor').hidden = false;
  applyPurgeAvailability(stage);
  paintStageNote(stage);
  updateSchedulePreview();
}

function markStageEdited(eventOrField) {
  const target = eventOrField?.target;
  const gameInput = target?.matches?.('#f-games input[type="checkbox"]') ? target : null;
  if (gameInput) {
    if (gameInput.checked && !GAME_ORDER.includes(gameInput.value)) GAME_ORDER.push(gameInput.value);
    if (!gameInput.checked) GAME_ORDER = GAME_ORDER.filter((mode) => mode !== gameInput.value);
    paintGameOrder();
  }
  const field = typeof eventOrField === 'string' ? eventOrField
    : target?.closest?.('#f-games') ? 'f-games' : target?.id || '';
  if (field) STAGE_TOUCHED_FIELDS.add(field);
  if (field === 'f-window-unit') setStageWindowBounds();
  STAGE_EDIT_VERSION++;
  updateStageSaveStatus();
  updateSchedulePreview();
}

function captureStageDraft() {
  const ids = ['f-title', 'f-stage', 'f-lang', 'f-level', 'f-time', 'f-shields', 'f-bonus', 'f-start', 'f-window', 'f-window-unit'];
  const values = Object.fromEntries(ids.map((id) => [id, $('#' + id)?.value ?? '']));
  return {
    touched: new Set(STAGE_TOUCHED_FIELDS), values, sched: SCHED,
    games: selectedStageGames(), gameOrder: [...GAME_ORDER],
  };
}

function restoreStageDraft(draft) {
  for (const field of draft.touched) {
    if (field === 'schedule') {
      SCHED = draft.sched;
      $$('#sched-seg button').forEach((button) => button.classList.toggle('on', button.dataset.mode === SCHED));
      $('#sched-auto').hidden = SCHED !== 'auto';
    } else if (field === 'f-games') {
      const selected = new Set(draft.games);
      const picker = $('#f-games');
      $$('input[type="checkbox"]', picker).forEach((input) => { input.checked = selected.has(input.value); });
      GAME_ORDER = draft.gameOrder.filter((mode) => selected.has(mode));
      paintGameOrder();
    } else if (Object.prototype.hasOwnProperty.call(draft.values, field)) {
      $('#' + field).value = draft.values[field];
    }
  }
}

async function loadStage() {
  if (STAGE_SAVED_FORM !== null && JSON.stringify(stageFormBody()) !== STAGE_SAVED_FORM) {
    ++STAGE_REQUEST_ID; // invalidate any older response that might overwrite this draft
    updateStageSaveStatus();
    return; // keep an unsaved draft intact when the admin switches tabs
  }
  const requestId = ++STAGE_REQUEST_ID;
  const editVersion = STAGE_EDIT_VERSION;
  let d;
  try { d = await api('/api/admin/active'); }
  catch (e) {
    if (requestId !== STAGE_REQUEST_ID) return;
    inlineSaveStatus('save-msg', 'error', `بارگیری تنظیمات مرحله ناموفق بود: ${e.message}`);
    toast(e.message, 'err');
    return;
  }
  if (requestId !== STAGE_REQUEST_ID) return;
  const s = d.stage;
  let modes;
  try { modes = OVERVIEW?.modes || (await api('/api/admin/overview')).modes || {}; }
  catch (e) {
    if (requestId === STAGE_REQUEST_ID) {
      inlineSaveStatus('save-msg', 'error', `دریافت فهرست بازی‌ها ناموفق بود: ${e.message}`);
      toast(e.message, 'err');
    }
    return;
  }
  if (requestId !== STAGE_REQUEST_ID) return;
  const draft = editVersion !== STAGE_EDIT_VERSION ? captureStageDraft() : null;
  const picker = $('#f-games');
  if (!picker.dataset.ready) {
    picker.innerHTML = Object.entries(modes).map(([mode, name]) => `
      <div class="game-option not-selected" data-mode="${esc(mode)}" role="listitem">
        <span class="game-order-number" aria-hidden="true">—</span>
        <label class="game-choice"><input type="checkbox" value="${esc(mode)}" aria-label="انتخاب ${esc(name || mode)}">
          <span>${esc(name || mode)}</span></label>
        <span class="game-order-controls" role="group" aria-label="ترتیب ${esc(name || mode)}">
          <button type="button" class="game-move" data-game-move="up" aria-label="بالا بردن ${esc(name || mode)}" disabled>↑</button>
          <button type="button" class="game-move" data-game-move="down" aria-label="پایین بردن ${esc(name || mode)}" disabled>↓</button>
        </span>
      </div>`).join('');
    picker.setAttribute('role', 'list');
    picker.dataset.ready = '1';
  }
  applyStageForm(s);
  if (draft) restoreStageDraft(draft);
  STAGE_SAVED_FORM = JSON.stringify(stageBodyFromServer(s));
  STAGE_TOUCHED_FIELDS.clear();
  setStageWindowBounds();
  updateSchedulePreview();
  if (JSON.stringify(stageFormBody()) !== STAGE_SAVED_FORM) updateStageSaveStatus();
  else inlineSaveStatus('save-msg', 'success', 'تنظیمات مرحله از سرور بارگیری شد؛ همهٔ تغییرات ذخیره شده‌اند.');
}

async function saveStage() {
  if (STAGE_SAVED_FORM === null) {
    inlineSaveStatus('save-msg', 'error', 'ابتدا باید تنظیمات مرحله از سرور بارگیری شوند.');
    return toast('بارگیری تنظیمات مرحله هنوز کامل نشده است', 'err');
  }
  const formBody = stageFormBody();
  if (!formBody.games.length) {
    inlineSaveStatus('save-msg', 'error', 'حداقل یک بازی انتخاب کن؛ تغییرات هنوز ذخیره نشده‌اند.');
    return toast('حداقل یک بازی برای مسابقه انتخاب کن', 'err');
  }
  const savedForm = JSON.parse(STAGE_SAVED_FORM);
  const scheduleError = validateStageSchedule(formBody, savedForm);
  if (scheduleError) {
    const preview = $('#f-schedule-preview');
    if (preview) { preview.dataset.state = 'error'; preview.textContent = scheduleError; }
    inlineSaveStatus('save-msg', 'error', `${scheduleError} تغییرات ذخیره نشده‌اند.`);
    if (scheduleError.includes('شروع')) $('#f-start')?.focus();
    else $('#f-window')?.focus();
    return toast(scheduleError, 'err');
  }
  let confirmProgressChange = false;
  if (stageResultsWouldBeAffected(savedForm, formBody) && Number(STAGE_PROGRESS.results) > 0) {
    const accepted = await askConfirmation(
      `برای مرحلهٔ ${fmt(savedForm.stage || formBody.stage)} تاکنون ${fmt(STAGE_PROGRESS.results)} نتیجه ثبت شده است. تغییر بازی‌ها یا ترتیب آن‌ها، زمان، تعداد شیلد، پاداش زمانی، زبان، سطح دشواری یا بازهٔ زمان‌بندی و ساعت شروع و پایان ممکن است نتایج این مرحله را ناعادلانه یا ناسازگار کند. اگر با آگاهی از این اثر می‌خواهی ادامه بدهی، «تأیید و ذخیره» را بزن؛ با «لغو تغییر» هیچ تنظیمی ذخیره نمی‌شود.`,
      { title: 'تأیید تغییر تنظیمات مرحله', acceptText: 'تأیید و ذخیره', cancelText: 'لغو تغییر', tone: 'danger' },
    );
    if (!accepted) {
      updateStageSaveStatus();
      return;
    }
    confirmProgressChange = true;
  }
  const body = { ...formBody, confirm_progress_change: confirmProgressChange };
  ++STAGE_REQUEST_ID; // a pending GET must never replace the form while this save is in flight
  const button = $('#btn-save');
  const restingLabel = button.textContent;
  let savedLabel = false;
  button.disabled = true;
  button.textContent = 'در حال ذخیره…';
  inlineSaveStatus('save-msg', 'saving', 'در حال ذخیرهٔ تنظیمات مرحله در سرور…');
  try {
    const submittedForm = JSON.stringify(formBody);
    const saved = await api('/api/admin/active', body);
    const canonicalStage = saved?.stage;
    if (!canonicalStage) throw new Error('پاسخ معتبر مرحله از سرور دریافت نشد');
    const canonicalForm = stageBodyFromServer(canonicalStage);
    STAGE_PROGRESS = {
      results: Number(canonicalStage.progress?.results || 0), rounds: Number(canonicalStage.progress?.rounds || 0),
      active_rounds: Number(canonicalStage.progress?.active_rounds || 0),
    };
    STAGE_SAVED_FORM = JSON.stringify(canonicalForm);
    STAGE_TOUCHED_FIELDS.clear();
    if (JSON.stringify(stageFormBody()) === submittedForm) applyStageForm(canonicalStage);
    button.textContent = 'ذخیره شد';
    savedLabel = true;
    if (JSON.stringify(stageFormBody()) === STAGE_SAVED_FORM) {
      inlineSaveStatus('save-msg', 'success', `تنظیمات مرحلهٔ تأییدشدهٔ سرور در ساعت ${savedAtLabel()} ذخیره شد.`);
    } else {
      inlineSaveStatus('save-msg', 'dirty', 'نسخهٔ تأییدشدهٔ سرور ذخیره شد؛ تغییرات تازه هنوز ذخیره نشده‌اند.');
    }
    toast('تنظیمات مرحله ذخیره شد', 'ok');
    loadDash();
  } catch (e) {
    inlineSaveStatus('save-msg', 'error', `ذخیرهٔ مرحله ناموفق بود: ${e.message} · تغییراتت باقی مانده‌اند.`);
    toast(e.message, 'err');
  } finally {
    button.disabled = false;
    if (savedLabel) setTimeout(() => { if (button.textContent === 'ذخیره شد') button.textContent = restingLabel; }, 2400);
    else button.textContent = restingLabel;
  }
}

async function stageAction(act) {
  if (STAGE_SAVED_FORM !== null && JSON.stringify(stageFormBody()) !== STAGE_SAVED_FORM) {
    inlineSaveStatus('save-msg', 'dirty', 'ابتدا تغییرات ذخیره‌نشده را ذخیره کن، سپس وضعیت مرحله را عوض کن.');
    toast('ابتدا تغییرات ذخیره‌نشدهٔ مرحله را ذخیره کن', 'err');
    return;
  }
  ++STAGE_REQUEST_ID;
  inlineSaveStatus('save-msg', 'saving', 'در حال به‌روزرسانی وضعیت مسابقه…');
  try {
    await api('/api/admin/' + act, {});
    toast(act === 'open' ? 'مرحله باز شد' : 'مرحله بسته شد', 'ok');
    await loadStage();
    loadDash();
  } catch (e) {
    inlineSaveStatus('save-msg', 'error', `به‌روزرسانی وضعیت مرحله ناموفق بود: ${e.message}`);
    toast(e.message, 'err');
  }
}

/* ============================================================
   بازیکن‌ها
   ============================================================ */
async function loadPlayers() {
  const requestId = ++PLAYER_REQUEST_ID;
  const q = $('#pl-search').value.trim();
  const requestedPage = PLAYER_PAGE;
  const params = new URLSearchParams({ page: String(requestedPage), page_size: String(PAGE_SIZE) });
  if (q) params.set('search', q);
  const d = await api('/api/admin/players?' + params.toString())
    .catch((e) => { if (requestId === PLAYER_REQUEST_ID) toast(e.message, 'err'); return null; });
  if (requestId !== PLAYER_REQUEST_ID || requestedPage !== PLAYER_PAGE || q !== $('#pl-search').value.trim()) return;
  const tb = $('#pl-table tbody');
  if (!d) {
    tb.innerHTML = `<tr><td colspan="9" class="hint" style="text-align:center;padding:20px">بارگیری بازیکن‌ها ناموفق بود؛ دوباره تلاش کن.</td></tr>`;
    return;
  }
  const pages = Math.max(1, Math.ceil((d.total || 0) / d.page_size));
  if (requestedPage > pages) { PLAYER_PAGE = pages; return loadPlayers(); }
  $('#pl-pageinfo').textContent = `صفحهٔ ${fmt(requestedPage)} از ${fmt(pages)} · ${fmt(d.total)} بازیکن`;
  $('#pl-prev').disabled = requestedPage <= 1;
  $('#pl-next').disabled = requestedPage >= pages;
  if (!d.players.length) { tb.innerHTML = `<tr><td colspan="9" class="hint" style="text-align:center;padding:20px">موردی با این جست‌وجو پیدا نشد.</td></tr>`; return; }
  tb.innerHTML = d.players.map((p, i) => `
    <tr>
      <td class="num" data-label="#">${fmt((PLAYER_PAGE - 1) * PAGE_SIZE + i + 1)}</td>
      <td data-label="نام"><b>${esc(p.name)}</b>${p.blocked ? ' <span class="badge flag">مسدود</span>' : ''}</td>
      <td data-label="کاربری" style="direction:ltr;text-align:right;font-family:var(--f-code);font-size:.8rem">${esc(p.username) || '—'}</td>
      <td class="num" data-label="شماره دانشجویی">${esc(p.student_id) || '—'}</td>
      <td data-label="رشته">${esc(p.major) || '—'}</td>
      <td class="num" data-label="بازی‌ها">${fmt(p.plays)}</td>
      <td class="num" data-label="بهترین" style="color:var(--cyan)">${fmt(p.best)}</td>
      <td class="num" data-label="جوایز">${fmt(p.rewards)}</td>
      <td class="ops">
        <button class="btn primary sm" data-player-rewards="${p.id}" data-player-name="${esc(p.name)}">هدیه</button>
        <button class="btn ghost sm" data-player-password="${p.id}" data-player-name="${esc(p.name)}">رمز تازه</button>
        ${p.blocked
          ? `<button class="btn ghost sm" data-pact="unblock" data-pid="${p.id}" data-pname="${esc(p.name)}">آزاد</button>`
          : `<button class="btn ghost sm" data-pact="block" data-pid="${p.id}" data-pname="${esc(p.name)}" data-pusername="${esc(p.username || '')}">مسدود</button>`}
        ${p.student_id ? `<button class="btn ghost sm" data-pact="release_sid" data-pid="${p.id}" data-pname="${esc(p.name)}" title="اگر شماره اشتباه ثبت شده">آزادسازی شماره</button>` : ''}
        <button class="btn danger sm" data-pact="delete" data-pid="${p.id}" data-pname="${esc(p.name)}">حذف</button>
      </td>
    </tr>`).join('');
}

async function loadPlayerRewards() {
  if (!REWARD_PLAYER_ID) return;
  const requestId = ++REWARD_REQUEST_ID;
  const playerId = REWARD_PLAYER_ID;
  const page = REWARD_PAGE;
  const modal = $('#player-rewards-editor');
  const list = $('#player-rewards-list');
  const pager = $('#player-rewards-pager');
  list.innerHTML = '<p class="hint">در حال دریافت جوایز…</p>';
  try {
    const data = await api(`/api/admin/player-rewards?player_id=${encodeURIComponent(playerId)}&page=${page}&page_size=${REWARD_PAGE_SIZE}`);
    if (requestId !== REWARD_REQUEST_ID || playerId !== REWARD_PLAYER_ID || !modal.open) return;
    const pages = Math.max(1, Math.ceil(Number(data.total || 0) / Number(data.page_size || REWARD_PAGE_SIZE)));
    if (page > pages) { REWARD_PAGE = pages; return loadPlayerRewards(); }
    $('#player-rewards-pageinfo').textContent = `صفحهٔ ${fmt(page)} از ${fmt(pages)} · ${fmt(data.total || 0)} جایزه`;
    $('#player-rewards-prev').disabled = page <= 1;
    $('#player-rewards-next').disabled = page >= pages;
    pager.hidden = Number(data.total || 0) <= REWARD_PAGE_SIZE;
    const kindNames = { win: 'برد مسابقه', occasion: 'مناسبت', gift: 'هدیه', other: 'سایر' };
    if (!data.rewards?.length) {
      list.innerHTML = '<p class="hint">هنوز جایزه‌ای ثبت نشده است.</p>';
      return;
    }
    list.innerHTML = data.rewards.map((reward) => {
      const date = dateTime(reward.created_at);
      const value = reward.value ? `<p class="reward-secret"><b>ارزش / کد:</b> <code dir="auto">${esc(reward.value)}</code></p>` : '';
      const details = `${kindNames[reward.kind] || 'جایزه'} · ${REWARD_TYPE_NAMES[reward.reward_type] || 'سایر'} · ${REWARD_STATUS_NAMES[reward.status] || reward.status} · ${REWARD_DELIVERY_NAMES[reward.delivery_status] || reward.delivery_status}`;
      return `<article class="admin-reward-row"><span class="admin-reward-icon">${adminRewardIcon(reward.emoji)}</span>
        <div class="admin-reward-copy"><b>${esc(reward.title)}</b><p>${esc(reward.message || '')}</p>${value}
        <small>${esc(details)} · ${esc(date)}</small></div>
        <button type="button" class="btn danger sm" data-reward-delete="${Number(reward.id)}" aria-label="حذف جایزهٔ ${esc(reward.title)}">حذف</button></article>`;
    }).join('');
  } catch (error) {
    if (requestId !== REWARD_REQUEST_ID || playerId !== REWARD_PLAYER_ID || !modal.open) return;
    $('#player-rewards-pageinfo').textContent = '';
    pager.hidden = true;
    list.innerHTML = `<p class="hint">بارگیری جوایز ناموفق بود: ${esc(error.message)}</p><button type="button" id="player-rewards-retry" class="btn ghost sm">تلاش دوباره</button>`;
  }
}

function openPlayerRewards(playerId, playerName) {
  REWARD_PLAYER_ID = Number(playerId);
  REWARD_PLAYER_NAME = String(playerName || 'بازیکن');
  REWARD_PAGE = 1;
  ++REWARD_REQUEST_ID;
  $('#reward-player-id').value = String(REWARD_PLAYER_ID);
  $('#reward-editor-player').textContent = `${playerName} · #${fmt(REWARD_PLAYER_ID)}`;
  $('#player-reward-form').reset();
  $('#reward-player-id').value = String(REWARD_PLAYER_ID);
  inlineSaveStatus('reward-form-status', 'idle', 'برای برد، تولد یا هر مناسبت دلخواه جایزه ثبت کن.');
  $('#player-rewards-list').innerHTML = '<p class="hint">در حال دریافت جوایز…</p>';
  $('#player-rewards-pager').hidden = true;
  $('#player-rewards-pageinfo').textContent = '';
  const modal = $('#player-rewards-editor');
  if (!modal.open) modal.showModal();
  loadPlayerRewards();
}

function openPlayerPassword(playerId, playerName) {
  PASSWORD_PLAYER_ID = Number(playerId);
  $('#player-password-id').value = String(PASSWORD_PLAYER_ID);
  $('#player-password-name').textContent = `${playerName} · #${fmt(PASSWORD_PLAYER_ID)}`;
  $('#player-password-form').reset();
  $('#player-password-id').value = String(PASSWORD_PLAYER_ID);
  inlineSaveStatus('player-password-status', 'idle', 'پس از ذخیره، رمز تازه را از راه امن به بازیکن بده.');
  $('#player-password-editor').showModal();
  $('#player-password-new').focus();
}

function renderRewardSelectionCount() {
  const count = REWARD_SELECTED_PLAYERS.size;
  $('#reward-selected-count').textContent = `${fmt(count)} بازیکن انتخاب شده`;
  $('#reward-player-select-page').disabled = REWARD_CANDIDATES.length === 0;
  const allSelected = REWARD_CANDIDATES.length > 0
    && REWARD_CANDIDATES.every((player) => REWARD_SELECTED_PLAYERS.has(Number(player.id)));
  $('#reward-player-select-page').textContent = allSelected ? 'لغو انتخاب بازیکنان این صفحه' : 'انتخاب بازیکنان این صفحه';
}

async function loadRewardCandidates() {
  const requestId = ++REWARD_CANDIDATES_REQUEST_ID;
  const page = REWARD_CANDIDATES_PAGE;
  const query = ($('#reward-player-search')?.value || '').trim();
  const params = new URLSearchParams({ page: String(page), page_size: String(REWARD_CANDIDATES_PAGE_SIZE) });
  if (query) params.set('search', query);
  const list = $('#reward-player-picker');
  REWARD_CANDIDATES = [];
  renderRewardSelectionCount();
  list.innerHTML = '<p class="hint">در حال دریافت بازیکن‌ها…</p>';
  try {
    const data = await api('/api/admin/players?' + params.toString());
    if (requestId !== REWARD_CANDIDATES_REQUEST_ID || page !== REWARD_CANDIDATES_PAGE
        || query !== ($('#reward-player-search')?.value || '').trim()) return;
    const pages = Math.max(1, Math.ceil(Number(data.total || 0) / Number(data.page_size || REWARD_CANDIDATES_PAGE_SIZE)));
    if (page > pages) { REWARD_CANDIDATES_PAGE = pages; return loadRewardCandidates(); }
    REWARD_CANDIDATES = data.players || [];
    $('#reward-candidates-pageinfo').textContent = `صفحهٔ ${fmt(page)} از ${fmt(pages)} · ${fmt(data.total || 0)} بازیکن`;
    $('#reward-candidates-prev').disabled = page <= 1;
    $('#reward-candidates-next').disabled = page >= pages;
    $('#reward-candidates-pager').hidden = Number(data.total || 0) <= REWARD_CANDIDATES_PAGE_SIZE;
    if (!REWARD_CANDIDATES.length) {
      list.innerHTML = '<p class="hint">بازیکنی با این جست‌وجو پیدا نشد.</p>';
    } else {
      list.innerHTML = REWARD_CANDIDATES.map((player) => {
        const id = Number(player.id);
        const selected = REWARD_SELECTED_PLAYERS.has(id) ? ' checked' : '';
        const details = [player.username ? `@${player.username}` : '', player.student_id || ''].filter(Boolean).join(' · ');
        return `<label class="reward-player-option"><input type="checkbox" data-reward-player-id="${id}"${selected}>` +
          `<span><b>${esc(player.name || 'بازیکن')}</b><small>${esc(details || `شناسهٔ ${fmt(id)}`)}</small></span>` +
          `<span class="reward-player-check" aria-hidden="true"></span></label>`;
      }).join('');
    }
    renderRewardSelectionCount();
  } catch (error) {
    if (requestId !== REWARD_CANDIDATES_REQUEST_ID) return;
    REWARD_CANDIDATES = [];
    list.innerHTML = `<p class="hint">دریافت بازیکن‌ها ناموفق بود: ${esc(error.message)}</p><button type="button" id="reward-candidates-retry" class="btn ghost sm">تلاش دوباره</button>`;
    renderRewardSelectionCount();
  }
}

async function loadAdminRewards() {
  const requestId = ++ADMIN_REWARDS_REQUEST_ID;
  const page = ADMIN_REWARDS_PAGE;
  const search = ($('#admin-rewards-search')?.value || '').trim();
  const status = $('#admin-rewards-status-filter')?.value || '';
  const delivery = $('#admin-rewards-delivery-filter')?.value || '';
  const params = new URLSearchParams({ page: String(page), page_size: String(ADMIN_REWARDS_PAGE_SIZE) });
  if (search) params.set('search', search);
  if (status) params.set('status', status);
  if (delivery) params.set('delivery_status', delivery);
  const tbody = $('#admin-rewards-table tbody');
  try {
    const data = await api('/api/admin/rewards?' + params.toString());
    if (requestId !== ADMIN_REWARDS_REQUEST_ID || page !== ADMIN_REWARDS_PAGE
        || search !== ($('#admin-rewards-search')?.value || '').trim()
        || status !== ($('#admin-rewards-status-filter')?.value || '')
        || delivery !== ($('#admin-rewards-delivery-filter')?.value || '')) return;
    const pages = Math.max(1, Math.ceil(Number(data.total || 0) / Number(data.page_size || ADMIN_REWARDS_PAGE_SIZE)));
    if (page > pages) { ADMIN_REWARDS_PAGE = pages; return loadAdminRewards(); }
    $('#admin-rewards-pageinfo').textContent = `صفحهٔ ${fmt(page)} از ${fmt(pages)} · ${fmt(data.total || 0)} جایزه`;
    $('#admin-rewards-prev').disabled = page <= 1;
    $('#admin-rewards-next').disabled = page >= pages;
    $('#admin-rewards-pager').hidden = Number(data.total || 0) <= ADMIN_REWARDS_PAGE_SIZE;
    ADMIN_REWARDS_BY_ID = new Map((data.rewards || []).map((reward) => [Number(reward.id), reward]));
    if (!data.rewards?.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="hint" style="text-align:center;padding:20px">جایزه‌ای با این فیلتر پیدا نشد.</td></tr>';
      return;
    }
    const kindNames = { win: 'برد مسابقه', occasion: 'مناسبت', gift: 'هدیه', other: 'سایر' };
    tbody.innerHTML = data.rewards.map((reward) => {
      const recipient = `${esc(reward.player_name || 'بازیکن')} <small>${esc(reward.username ? `@${reward.username}` : `#${reward.player_id}`)}</small>`;
      const rank = reward.award_stage ? `<small>مرحلهٔ ${fmt(reward.award_stage)} · رتبهٔ ${fmt(reward.award_rank || 0)}</small>` : '';
      const statusTone = reward.status === 'redeemed' ? 'ok' : reward.status === 'cancelled' || reward.status === 'expired' ? 'neutral' : 'flag';
      const deliveryTone = reward.delivery_status === 'delivered' ? 'ok' : 'neutral';
      return `<tr><td data-label="بازیکن">${recipient}</td>` +
        `<td data-label="جایزه / نوع"><b>${esc(reward.title)}</b><small>${esc(kindNames[reward.kind] || 'جایزه')} · ${esc(REWARD_TYPE_NAMES[reward.reward_type] || 'سایر')}</small>${rank}</td>` +
        `<td data-label="ارزش">${reward.value ? `<code class="reward-value" dir="auto">${esc(reward.value)}</code>` : '—'}</td>` +
        `<td data-label="وضعیت"><span class="badge ${statusTone}">${esc(REWARD_STATUS_NAMES[reward.status] || reward.status)}</span></td>` +
        `<td data-label="تحویل"><span class="badge ${deliveryTone}">${esc(REWARD_DELIVERY_NAMES[reward.delivery_status] || reward.delivery_status)}</span></td>` +
        `<td data-label="تاریخ اهدا">${esc(dateTime(reward.created_at))}</td>` +
        `<td class="ops"><button type="button" class="btn ghost sm" data-admin-reward-edit="${Number(reward.id)}">ویرایش</button>` +
        `<button type="button" class="btn danger sm" data-admin-reward-delete="${Number(reward.id)}">حذف</button></td></tr>`;
    }).join('');
  } catch (error) {
    if (requestId !== ADMIN_REWARDS_REQUEST_ID) return;
    tbody.innerHTML = `<tr><td colspan="7" class="hint" style="text-align:center;padding:20px">دریافت فهرست جوایز ناموفق بود: ${esc(error.message)}</td></tr>`;
    $('#admin-rewards-pageinfo').textContent = '';
  }
}

async function loadRewardStages() {
  const requestId = ++REWARD_STAGE_REQUEST_ID;
  const select = $('#reward-stage');
  const previous = select.value;
  select.innerHTML = '<option value="">در حال دریافت مرحله‌ها…</option>';
  try {
    const data = await api('/api/admin/results?page=1&page_size=1');
    if (requestId !== REWARD_STAGE_REQUEST_ID) return;
    const stages = (data.stages || []).map(Number).filter((stage) => stage > 0);
    if (!stages.length) {
      select.innerHTML = '<option value="">هنوز نتیجه‌ای ثبت نشده</option>';
      return;
    }
    select.replaceChildren(...stages.map((stage) => new Option(`مرحلهٔ ${fmt(stage)}`, String(stage))));
    if (stages.includes(Number(previous))) select.value = previous;
  } catch (error) {
    if (requestId !== REWARD_STAGE_REQUEST_ID) return;
    select.innerHTML = '<option value="">دریافت مرحله‌ها ناموفق بود</option>';
    inlineSaveStatus('reward-award-feedback', 'error', `فهرست مرحله‌ها دریافت نشد: ${error.message}`);
  }
}

function updateRewardTarget() {
  const target = $('#reward-target').value;
  $('#reward-player-picker-wrap').hidden = target !== 'players';
  $('#reward-stage-wrap').hidden = target === 'players';
  $('#reward-rank-wrap').hidden = target !== 'rank';
  if (target !== 'players') loadRewardStages();
  else ++REWARD_STAGE_REQUEST_ID;
}

function openRewardEdit(reward) {
  if (!reward) return;
  $('#reward-edit-id').value = String(reward.id);
  $('#reward-edit-kind').value = reward.kind || 'gift';
  $('#reward-edit-type').value = reward.reward_type || 'other';
  $('#reward-edit-title-input').value = reward.title || '';
  $('#reward-edit-value').value = reward.value || '';
  $('#reward-edit-message').value = reward.message || '';
  $('#reward-edit-status').value = reward.status || 'awarded';
  $('#reward-edit-delivery').value = reward.delivery_status || 'pending';
  $('#reward-edit-recipient').textContent = `${reward.player_name || 'بازیکن'} · #${fmt(reward.player_id)}`;
  inlineSaveStatus('reward-edit-feedback', 'idle', 'وضعیت تحویل و جزئیات جایزه در همین فهرست به‌روز می‌شوند.');
  $('#reward-edit-dialog').showModal();
  $('#reward-edit-title-input').focus();
}

/* ============================================================
   بازخوردهای کاربران
   ============================================================ */
async function loadFeedback() {
  const requestId = ++FEEDBACK_REQUEST_ID;
  const requestedPage = FEEDBACK_PAGE;
  const status = $('#feedback-filter').value;
  const params = new URLSearchParams({ page: String(requestedPage), page_size: String(PAGE_SIZE) });
  if (status) params.set('status', status);
  const d = await api('/api/admin/feedback?' + params.toString()).catch((e) => {
    if (requestId === FEEDBACK_REQUEST_ID) toast(e.message, 'err');
    return null;
  });
  if (requestId !== FEEDBACK_REQUEST_ID || requestedPage !== FEEDBACK_PAGE || status !== $('#feedback-filter').value || !d) return;
  const list = $('#feedback-list');
  const pages = Math.max(1, Math.ceil((d.total || 0) / d.page_size));
  if (requestedPage > pages) { FEEDBACK_PAGE = pages; return loadFeedback(); }
  $('#feedback-pageinfo').textContent = `صفحهٔ ${fmt(requestedPage)} از ${fmt(pages)} · ${fmt(d.total)} پیام`;
  $('#feedback-prev').disabled = requestedPage <= 1;
  $('#feedback-next').disabled = requestedPage >= pages;
  if (!d.rows.length) { list.innerHTML = '<p class="hint">هنوز پیامی ثبت نشده است.</p>'; return; }
  const kinds = { bug: 'گزارش باگ', idea: 'پیشنهاد', other: 'پیام دیگر' };
  const statuses = { new: 'جدید', read: 'خوانده‌شده', done: 'رسیدگی‌شده' };
  list.innerHTML = d.rows.map((row) => {
    const timestamp = new Date(Number(row.created_at) * 1000).toLocaleString('fa-IR', { dateStyle: 'short', timeStyle: 'short' });
    const actions = row.status === 'new'
      ? `<button class="btn ghost sm" data-feedback-action="status" data-feedback-status="read" data-feedback-id="${row.id}">خوانده شد</button><button class="btn primary sm" data-feedback-action="status" data-feedback-status="done" data-feedback-id="${row.id}">رسیدگی شد</button>`
      : row.status === 'read'
        ? `<button class="btn ghost sm" data-feedback-action="status" data-feedback-status="new" data-feedback-id="${row.id}">بازگشایی</button><button class="btn primary sm" data-feedback-action="status" data-feedback-status="done" data-feedback-id="${row.id}">رسیدگی شد</button>`
        : `<button class="btn ghost sm" data-feedback-action="status" data-feedback-status="new" data-feedback-id="${row.id}">بازگشایی</button>`;
    return `<article class="feedback-card ${esc(row.status)}">
      <header><div class="feedback-meta"><span class="badge ${row.kind === 'bug' ? 'flag' : row.kind === 'idea' ? 'ok' : 'neutral'}">${esc(kinds[row.kind] || 'پیام')}</span><b>${esc(row.sender_name || 'ناشناس')}</b><time>${esc(timestamp)}</time></div><span class="badge neutral">${esc(statuses[row.status] || row.status)}</span></header>
      <p class="feedback-message">${esc(row.message)}</p>
      <footer>${actions}<button class="btn danger sm" data-feedback-action="delete" data-feedback-id="${row.id}" data-feedback-name="${esc(row.sender_name || 'ناشناس')}">حذف</button></footer>
    </article>`;
  }).join('');
}

/* ============================================================
   نتایج
   ============================================================ */
async function loadResults() {
  const requestId = ++RESULT_REQUEST_ID;
  const requestedPage = RESULT_PAGE;
  const stageFilter = $('#res-stage-filter');
  const flagFilter = $('#res-flag-filter');
  const requestedStage = stageFilter?.value || 'all';
  const requestedFlag = flagFilter?.value || 'all';
  const requestedSearch = ($('#res-search')?.value || '').trim();
  const params = new URLSearchParams({ page: String(requestedPage), page_size: String(PAGE_SIZE), flag: requestedFlag });
  if (requestedStage !== 'all') params.set('stage', requestedStage);
  if (requestedSearch) params.set('search', requestedSearch);
  const d = await api('/api/admin/results?' + params.toString()).catch((e) => {
    if (requestId === RESULT_REQUEST_ID) toast(e.message, 'err');
    return null;
  });
  if (requestId !== RESULT_REQUEST_ID || requestedPage !== RESULT_PAGE
      || requestedStage !== (stageFilter?.value || 'all')
      || requestedFlag !== (flagFilter?.value || 'all')
      || requestedSearch !== ($('#res-search')?.value || '').trim() || !d) return;
  RESULTS_META = {
    stages: Array.isArray(d.stages) ? d.stages.map(Number) : [],
    resetTotal: Number(d.reset_total || 0), allTotal: Number(d.all_total || 0),
  };
  const availableStages = Array.isArray(d.stages) ? d.stages.map(Number) : [];
  if (stageFilter) {
    const selectedStillExists = requestedStage === 'all' || availableStages.includes(Number(requestedStage));
    stageFilter.replaceChildren(new Option('همهٔ مراحل', 'all'), ...availableStages.map((stage) =>
      new Option(stage > 0 ? `مرحلهٔ ${fmt(stage)}` : 'داده‌های قدیمی / بدون مرحله', String(stage))));
    stageFilter.value = selectedStillExists ? requestedStage : 'all';
    if (!selectedStillExists) { RESULT_PAGE = 1; return loadResults(); }
  }
  const tb = $('#res-table tbody');
  const pages = Math.max(1, Math.ceil((d.total || 0) / d.page_size));
  if (requestedPage > pages) { RESULT_PAGE = pages; return loadResults(); }
  $('#res-pageinfo').textContent = `صفحهٔ ${fmt(requestedPage)} از ${fmt(pages)} · ${fmt(d.total)} نتیجه`;
  $('#res-prev').disabled = requestedPage <= 1;
  $('#res-next').disabled = requestedPage >= pages;
  if (!d.rows.length) { tb.innerHTML = `<tr><td colspan="12" class="hint" style="text-align:center;padding:20px">هنوز نتیجه‌ای ثبت نشده</td></tr>`; return; }
  tb.innerHTML = d.rows.map((r) => {
    const gameName = (OVERVIEW?.modes || {})[r.mode] || r.mode || 'بازی نامشخص';
    const stageLabel = Number(r.stage) > 0 ? `مرحلهٔ ${fmt(r.stage)}` : 'مرحلهٔ نامشخص';
    const resultContext = `${stageLabel} · ${gameName} · امتیاز ${fmt(r.score)} · پایان ${dateTime(r.created_at)}`;
    return `
    <tr>
      <td class="num" data-label="شناسه">${fmt(r.id)}</td>
      <td data-label="نام"><b>${esc(r.name)}</b></td>
      <td data-label="کاربری" style="direction:ltr;text-align:right;font-family:var(--f-code);font-size:.8rem">${esc(r.username) || '—'}</td>
      <td data-label="رشته">${esc(r.major) || '—'}</td>
      <td data-label="مرحله / بازی">${esc(stageLabel)} · ${esc(gameName)}</td>
      <td class="num" data-label="خطوط">${esc(r.lines)}</td>
      <td class="num" data-label="امتیاز" style="color:var(--cyan)">${fmt(r.score)}</td>
      <td data-label="وضعیت">${(() => {
        const outcome = r.outcome || (Number(r.win) ? 'win' : 'partial');
        const labels = { win: ['برد', 'ok'], loss: ['باخت', 'flag'], timeout: ['اتمام زمان', 'neutral'], quit: ['خروج بازیکن', 'neutral'], partial: ['پایان بدون برد/باخت', 'neutral'] };
        const [label, tone] = labels[outcome] || labels.partial;
        return `<span class="badge ${tone}">${label}</span>`;
      })()}</td>
      <td class="num" data-label="زمان باقی‌مانده">${r.time_left == null ? '—' : num(r.time_left, ' ثانیه')}</td>
      <td class="num" data-label="مدت بازی">${formatDuration(r.duration_ms)}</td>
      <td data-label="پرچم">${r.flag ? `<span class="badge flag" title="${esc(r.flag)}">تقلب</span>` : '<span class="badge ok">سالم</span>'}</td>
      <td class="ops"><button class="btn ghost sm" data-result-action="edit" data-result-id="${r.id}" data-result-score="${r.score}" data-result-win="${Number(r.win) ? 1 : 0}" data-result-outcome="${esc(r.outcome || (Number(r.win) ? 'win' : 'partial'))}" data-result-name="${esc(r.name)}">ویرایش نتیجه</button><button class="btn ghost sm" data-result-action="${r.flag ? 'unflag' : 'flag'}" data-result-id="${r.id}" data-result-name="${esc(r.name)}" data-result-context="${esc(resultContext)}">${r.flag ? 'رفع پرچم' : 'پرچم‌گذاری'}</button><button class="btn danger sm" data-result-action="delete" data-result-id="${r.id}" data-result-name="${esc(r.name)}" data-result-context="${esc(resultContext)}">حذف</button></td>
    </tr>`;
  }).join('');
}

/* ============================================================
   بازبینی ضدتقلب
   ============================================================ */
async function loadAnticheat() {
  const requestId = ++ANTICHEAT_REQUEST_ID;
  const requestedPage = ANTICHEAT_PAGE;
  const params = new URLSearchParams({ page: String(requestedPage), page_size: String(PAGE_SIZE), flag: 'flagged' });
  const data = await api('/api/admin/results?' + params.toString()).catch((error) => {
    if (requestId === ANTICHEAT_REQUEST_ID) {
      $('#anticheat-count').textContent = '—';
      $('#anticheat-list').innerHTML = `<p class="hint" role="alert">دریافت فهرست پرچم‌ها ناموفق بود: ${esc(error.message)}</p>`;
      $('#anticheat-pager').hidden = true;
      toast(error.message, 'err');
    }
    return null;
  });
  if (!data || requestId !== ANTICHEAT_REQUEST_ID || requestedPage !== ANTICHEAT_PAGE) return;

  const total = Number(data.total || 0);
  const pageSize = Number(data.page_size || PAGE_SIZE);
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (requestedPage > pages) { ANTICHEAT_PAGE = pages; return loadAnticheat(); }
  $('#anticheat-count').textContent = `${fmt(total)} نتیجهٔ پرچم‌دار`;
  $('#anticheat-pageinfo').textContent = `صفحهٔ ${fmt(requestedPage)} از ${fmt(pages)} · ${fmt(total)} نتیجهٔ پرچم‌دار`;
  $('#anticheat-prev').disabled = requestedPage <= 1;
  $('#anticheat-next').disabled = requestedPage >= pages;
  $('#anticheat-pager').hidden = total <= pageSize;

  const list = $('#anticheat-list');
  if (!data.rows.length) {
    list.innerHTML = '<div class="flag-review-empty" role="status"><b>هیچ نتیجهٔ پرچمداری در انتظار بازبینی نیست.</b><span>نتیجه‌های پرچم‌دار، همراه با دلیل ثبت‌شده، در این فهرست ظاهر می‌شوند.</span></div>';
    return;
  }
  list.innerHTML = data.rows.map((result) => {
    const playerName = result.player_name || result.name || 'بازیکن';
    const username = result.username ? `@${result.username}` : 'نام کاربری ثبت نشده';
    const stageLabel = Number(result.stage) > 0 ? `مرحلهٔ ${fmt(result.stage)}` : 'مرحلهٔ نامشخص';
    const gameName = (OVERVIEW?.modes || {})[result.mode] || result.mode || 'بازی نامشخص';
    const finishedAt = dateTime(result.created_at);
    const resultContext = `${stageLabel} · ${gameName} · امتیاز ${fmt(result.score)} · پایان ${finishedAt}`;
    const hasPlayer = Number.isSafeInteger(Number(result.player_id)) && Number(result.player_id) > 0;
    const blocked = Number(result.player_blocked) === 1;
    const blockAction = !hasPlayer
      ? '<button type="button" class="btn ghost sm" disabled title="حساب بازیکن به این نتیجهٔ قدیمی متصل نیست">بازیکن در دسترس نیست</button>'
      : blocked
        ? '<button type="button" class="btn ghost sm" disabled>بازیکن مسدود است</button>'
        : `<button type="button" class="btn ghost sm" data-pact="block" data-pid="${Number(result.player_id)}" data-pname="${esc(playerName)}" data-pusername="${esc(result.username || '')}" data-result-context="${esc(resultContext)}" data-review-score-id="${result.id}">مسدود کردن بازیکن</button>`;
    return `<article class="flag-review-card" data-score-id="${result.id}">
      <header class="flag-review-head">
        <div><span class="flag-review-caption">نام نمایشی</span><h3>${esc(playerName)}</h3><p>نام کاربری: <bdi dir="ltr">${esc(username)}</bdi> · شمارهٔ دانشجویی: <bdi dir="ltr">${esc(result.student_id || '—')}</bdi></p></div>
        <span class="badge flag">نیازمند بررسی</span>
      </header>
      <dl class="flag-review-details">
        <div><dt>مرحله</dt><dd>${esc(stageLabel)}</dd></div>
        <div><dt>بازی</dt><dd>${esc(gameName)}</dd></div>
        <div><dt>امتیاز</dt><dd>${fmt(result.score)}</dd></div>
        <div><dt>زمان پایان</dt><dd>${esc(finishedAt)}</dd></div>
        <div><dt>شناسهٔ نتیجه</dt><dd>#${fmt(result.id)}</dd></div>
      </dl>
      <div class="flag-review-reason"><b>دلیل دقیق پرچم</b><p>${esc(result.flag || 'دلیل پرچم ثبت نشده است.')}</p></div>
      <footer class="flag-review-actions">
        <button type="button" class="btn primary sm" data-result-action="unflag" data-result-id="${result.id}" data-result-name="${esc(playerName)}" data-result-context="${esc(resultContext)}">تأیید نتیجه</button>
        <button type="button" class="btn danger sm" data-result-action="delete" data-result-id="${result.id}" data-result-name="${esc(playerName)}" data-result-context="${esc(resultContext)}">حذف نتیجه</button>
        ${blockAction}
      </footer>
    </article>`;
  }).join('');
}

function updateResultsResetSubmit() {
  const input = $('#results-reset-confirm');
  const submit = $('#results-reset-submit');
  if (!input || !submit) return;
  submit.disabled = input.value.normalize('NFKC').trim() !== 'حذف نتایج' || submit.dataset.pending === '1';
}

async function updateResultsResetSummary() {
  const requestId = ++RESULTS_RESET_REQUEST_ID;
  const stage = $('#results-reset-stage').value;
  const summary = $('#results-reset-summary');
  summary.textContent = 'در حال محاسبهٔ تعداد نتایج…';
  try {
    const params = new URLSearchParams({ page: '1', page_size: '1' });
    if (stage !== 'all') params.set('stage', stage);
    const data = await api('/api/admin/results?' + params.toString());
    if (requestId !== RESULTS_RESET_REQUEST_ID || !$('#results-reset-dialog').open
        || stage !== $('#results-reset-stage').value) return;
    RESULTS_META = {
      stages: Array.isArray(data.stages) ? data.stages.map(Number) : [],
      resetTotal: Number(data.reset_total || 0), allTotal: Number(data.all_total || 0),
    };
    const count = stage === 'all' ? RESULTS_META.allTotal : RESULTS_META.resetTotal;
    summary.textContent = `${fmt(count)} نتیجه در این محدوده حذف می‌شود؛ حساب‌ها و تنظیمات باقی می‌مانند.`;
  } catch (error) {
    if (requestId === RESULTS_RESET_REQUEST_ID) summary.textContent = `تعداد نتایج دریافت نشد: ${error.message}`;
  }
}

async function openResultsReset() {
  const dialog = $('#results-reset-dialog');
  let meta;
  try {
    const data = await api('/api/admin/results?page=1&page_size=1');
    meta = RESULTS_META = {
      stages: Array.isArray(data.stages) ? data.stages.map(Number) : [],
      resetTotal: Number(data.reset_total || 0), allTotal: Number(data.all_total || 0),
    };
  } catch (error) { return toast(`فهرست نتایج دریافت نشد: ${error.message}`, 'err'); }
  const select = $('#results-reset-stage');
  const current = $('#res-stage-filter')?.value || 'all';
  select.replaceChildren(new Option('همهٔ مراحل', 'all'), ...meta.stages.map((stage) =>
    new Option(stage > 0 ? `مرحلهٔ ${fmt(stage)}` : 'داده‌های قدیمی / بدون مرحله', String(stage))));
  select.value = current === 'all' || meta.stages.includes(Number(current)) ? current : 'all';
  $('#results-reset-form').reset();
  select.value = current === 'all' || meta.stages.includes(Number(current)) ? current : 'all';
  inlineSaveStatus('results-reset-status', 'idle', 'تا پیش از تأیید نهایی هیچ داده‌ای تغییر نمی‌کند.');
  if (!dialog.open) dialog.showModal();
  updateResultsResetSubmit();
  updateResultsResetSummary();
}

/* ============================================================
   تنظیمات
   ============================================================ */
function settingsBodyFromServer(settings) {
  let majors = [];
  try { majors = JSON.parse(settings.majors || '[]'); } catch {}
  return {
    site_title: String(settings.site_title || 'PLAY THE GAME'),
    site_subtitle: String(settings.site_subtitle || ''),
    registration_open: settings.registration_open === '0' ? '0' : '1',
    majors: Array.isArray(majors) ? majors.map((value) => String(value)) : [],
  };
}

function applySettingsForm(body) {
  $('#s-title').value = body.site_title;
  $('#s-sub').value = body.site_subtitle;
  $('#s-reg').checked = body.registration_open !== '0';
  $('#s-majors').value = body.majors.join('\n');
}

async function loadSettings() {
  if (SETTINGS_SAVED_FORM !== null && JSON.stringify(settingsFormBody()) !== SETTINGS_SAVED_FORM) {
    updateSettingsSaveStatus();
    return; // don't discard a draft when navigating between tabs
  }
  let d;
  try { d = await api('/api/admin/settings'); }
  catch (e) {
    inlineSaveStatus('settings-save-status', 'error', `بارگیری تنظیمات سایت ناموفق بود: ${e.message}`);
    toast(e.message, 'err');
    return;
  }
  if (!d) {
    inlineSaveStatus('settings-save-status', 'error', 'تنظیمات سایت دریافت نشد. اتصال را بررسی و دوباره تلاش کن.');
    return;
  }
  const canonical = settingsBodyFromServer(d.settings || {});
  applySettingsForm(canonical);
  SETTINGS_SAVED_FORM = JSON.stringify(canonical);
  inlineSaveStatus('settings-save-status', 'success', 'تنظیمات سایت از سرور بارگیری شد؛ همهٔ تغییرات ذخیره شده‌اند.');
}

async function saveSettings() {
  const body = settingsFormBody();
  const button = $('#btn-save-settings');
  const restingLabel = button.textContent;
  let savedLabel = false;
  button.disabled = true;
  button.textContent = 'در حال ذخیره…';
  inlineSaveStatus('settings-save-status', 'saving', 'در حال ذخیرهٔ تنظیمات سایت در سرور…');
  try {
    const submittedForm = JSON.stringify(body);
    const saved = await api('/api/admin/settings', body);
    if (!saved?.settings) throw new Error('پاسخ معتبر تنظیمات از سرور دریافت نشد');
    const canonical = settingsBodyFromServer(saved.settings);
    SETTINGS_SAVED_FORM = JSON.stringify(canonical);
    if (JSON.stringify(settingsFormBody()) === submittedForm) applySettingsForm(canonical);
    button.textContent = 'ذخیره شد';
    savedLabel = true;
    if (JSON.stringify(settingsFormBody()) === SETTINGS_SAVED_FORM) {
      inlineSaveStatus('settings-save-status', 'success', `تنظیمات تأییدشدهٔ سرور در ساعت ${savedAtLabel()} ذخیره شد.`);
    } else {
      inlineSaveStatus('settings-save-status', 'dirty', 'نسخهٔ تأییدشدهٔ سرور ذخیره شد؛ تغییرات تازه هنوز ذخیره نشده‌اند.');
    }
    toast('تنظیمات سایت ذخیره شد', 'ok');
  } catch (e) {
    inlineSaveStatus('settings-save-status', 'error', `ذخیرهٔ تنظیمات ناموفق بود: ${e.message} · تغییراتت باقی مانده‌اند.`);
    toast(e.message, 'err');
  } finally {
    button.disabled = false;
    if (savedLabel) setTimeout(() => { if (button.textContent === 'ذخیره شد') button.textContent = restingLabel; }, 2400);
    else button.textContent = restingLabel;
  }
}

async function changePw(e) {
  e.preventDefault();
  const oldp = $('#pw-old').value, n1 = $('#pw-new').value, n2 = $('#pw-new2').value;
  if (n1 !== n2) return toast('دو رمز جدید یکسان نیستند', 'err');
  try {
    await api('/api/admin/password', { old_password: oldp, new_password: n1 });
    toast('رمز عوض شد — دوباره وارد شو', 'ok');
    setTimeout(logout, 1200);
  } catch (err) { toast(err.message, 'err'); }
}

/* ============================================================
   اتصال رویدادها
   ============================================================ */
function bind() {
  $('#logout').onclick = logout;
  const stageTab = $('#tab-stage');
  if (!stageTab.dataset.saveStatusBound) {
    stageTab.addEventListener('input', markStageEdited);
    stageTab.addEventListener('change', markStageEdited);
    stageTab.dataset.saveStatusBound = '1';
  }
  const gamePicker = $('#f-games');
  if (!gamePicker.dataset.orderBound) {
    gamePicker.addEventListener('click', (event) => {
      const control = event.target.closest('button[data-game-move]');
      if (!control || control.disabled) return;
      const mode = control.closest('.game-option')?.dataset.mode;
      const index = GAME_ORDER.indexOf(mode);
      const other = index + (control.dataset.gameMove === 'up' ? -1 : 1);
      if (index < 0 || other < 0 || other >= GAME_ORDER.length) return;
      [GAME_ORDER[index], GAME_ORDER[other]] = [GAME_ORDER[other], GAME_ORDER[index]];
      paintGameOrder();
      markStageEdited('f-games');
      control.focus();
    });
    gamePicker.dataset.orderBound = '1';
  }
  const settingsTab = $('#tab-settings');
  if (!settingsTab.dataset.saveStatusBound) {
    settingsTab.addEventListener('input', updateSettingsSaveStatus);
    settingsTab.addEventListener('change', updateSettingsSaveStatus);
    settingsTab.dataset.saveStatusBound = '1';
  }
  $$('.tabs button').forEach((b) => { b.onclick = () => showTab(b.dataset.tab); });
  $$('#sched-seg button').forEach((b) => {
    b.onclick = () => {
      SCHED = b.dataset.mode;
      $$('#sched-seg button').forEach((x) => x.classList.toggle('on', x === b));
      $('#sched-auto').hidden = SCHED !== 'auto';
      markStageEdited('schedule');
    };
  });
  $('#btn-save').onclick = saveStage;
  $('#btn-open').onclick = () => stageAction('open');
  $('#btn-close').onclick = async () => { if (await askConfirmation('مرحله بسته شود؟', { tone: 'neutral' })) await stageAction('close'); };
  $('#btn-save-settings').onclick = saveSettings;
  $('#pw-form').onsubmit = changePw;
  const purgeDialog = $('#player-purge-dialog');
  const purgeInput = $('#player-purge-confirm');
  const purgeSubmit = $('#player-purge-submit');
  $('#btn-purge-participants').onclick = async () => {
    const canPurge = await refreshPurgeAvailability();
    $('#player-purge-form').reset();
    $('#player-purge-stage-status').hidden = true;
    inlineSaveStatus('player-purge-status', 'idle', 'تا پیش از تأیید نهایی هیچ داده‌ای تغییر نمی‌کند.');
    updatePurgeSubmit();
    purgeDialog.showModal();
    renderPurgeAvailabilityNotice();
    if (PURGE_STATUS_TIMER) clearInterval(PURGE_STATUS_TIMER);
    PURGE_STATUS_TIMER = setInterval(() => {
      if (purgeDialog.open) void refreshPurgeAvailability();
    }, 5000);
    if (canPurge) purgeInput.focus();
  };
  $('#player-purge-close').onclick = () => purgeDialog.close();
  $('#player-purge-cancel').onclick = () => purgeDialog.close();
  purgeInput.addEventListener('input', updatePurgeSubmit);
  purgeDialog.addEventListener('close', () => {
    if (PURGE_STATUS_TIMER) clearInterval(PURGE_STATUS_TIMER);
    PURGE_STATUS_TIMER = null;
    $('#player-purge-form').reset();
    $('#player-purge-stage-status').hidden = true;
    inlineSaveStatus('player-purge-status', 'idle', 'تا پیش از تأیید نهایی هیچ داده‌ای تغییر نمی‌کند.');
    updatePurgeSubmit();
  });
  $('#player-purge-form').onsubmit = async (event) => {
    event.preventDefault();
    if (!(await refreshPurgeAvailability())) {
      updatePurgeSubmit();
      return inlineSaveStatus('player-purge-status', 'error', PURGE_STATE_KNOWN
        ? 'پاک‌سازی در زمان بازبودن مرحله ممنوع است؛ ابتدا مرحله را ببند.'
        : 'وضعیت مرحله تأیید نشد؛ پاک‌سازی برای ایمنی انجام نمی‌شود.');
    }
    if (purgeInput.value !== 'حذف همه') {
      updatePurgeSubmit();
      return inlineSaveStatus('player-purge-status', 'error', 'عبارت دقیق «حذف همه» را بدون نویسهٔ اضافه وارد کن.');
    }
    purgeSubmit.disabled = true;
    inlineSaveStatus('player-purge-status', 'saving', 'در حال پاک‌سازی امن و یک‌جای داده‌ها…');
    try {
      const result = await api('/api/admin/participants/reset', { confirmation: purgeInput.value });
      const deleted = result.deleted || {};
      PLAYER_PAGE = 1; FEEDBACK_PAGE = 1; RESULT_PAGE = 1;
      ++PLAYER_REQUEST_ID; ++FEEDBACK_REQUEST_ID; ++RESULT_REQUEST_ID;
      $('#pl-search').value = '';
      purgeDialog.close();
      await Promise.all([loadPlayers(), loadFeedback(), loadResults(), loadDash()]);
      toast(`پاک‌سازی کامل شد: ${fmt(deleted.players)} حساب و ${fmt(deleted.scores)} نتیجه حذف شد؛ تنظیمات و حساب ادمین حفظ شدند.`, 'ok');
    } catch (error) {
      inlineSaveStatus('player-purge-status', 'error', `پاک‌سازی انجام نشد: ${error.message}`);
      toast(error.message, 'err');
    } finally { updatePurgeSubmit(); }
  };
  $('#result-edit-cancel').onclick = () => $('#result-editor').close();
  $('#results-reset-close').onclick = () => $('#results-reset-dialog').close();
  $('#results-reset-cancel').onclick = () => $('#results-reset-dialog').close();
  $('#results-reset-confirm').addEventListener('input', updateResultsResetSubmit);
  $('#results-reset-stage').addEventListener('change', updateResultsResetSummary);
  $('#results-reset-dialog').addEventListener('close', () => {
    ++RESULTS_RESET_REQUEST_ID;
    $('#results-reset-form').reset();
    const submit = $('#results-reset-submit');
    delete submit.dataset.pending;
    inlineSaveStatus('results-reset-status', 'idle', 'تا پیش از تأیید نهایی هیچ داده‌ای تغییر نمی‌کند.');
    updateResultsResetSubmit();
  });
  $('#results-reset-form').onsubmit = async (event) => {
    event.preventDefault();
    const confirmation = $('#results-reset-confirm').value.normalize('NFKC').trim();
    if (confirmation !== 'حذف نتایج') {
      updateResultsResetSubmit();
      return inlineSaveStatus('results-reset-status', 'error', 'عبارت تأیید با متن خواسته‌شده یکسان نیست.');
    }
    const submit = $('#results-reset-submit');
    const stage = $('#results-reset-stage').value;
    submit.dataset.pending = '1';
    updateResultsResetSubmit();
    inlineSaveStatus('results-reset-status', 'saving', 'در حال پاک‌کردن نتایج…');
    try {
      const result = await api('/api/admin/results/reset', { confirmation, stage });
      RESULTS_META = null;
      RESULT_PAGE = 1;
      $('#results-reset-dialog').close();
      await Promise.all([loadResults(), loadPlayers(), loadDash()]);
      toast(`${fmt(result.deleted)} نتیجه پاک شد؛ حساب‌ها باقی ماندند.`, 'ok');
    } catch (error) {
      delete submit.dataset.pending;
      updateResultsResetSubmit();
      inlineSaveStatus('results-reset-status', 'error', `پاک‌کردن نتایج ناموفق بود: ${error.message}`);
      toast(error.message, 'err');
    }
  };
  $('#reward-editor-close').onclick = () => $('#player-rewards-editor').close();
  $('#reward-form-cancel').onclick = () => $('#player-rewards-editor').close();
  $('#player-rewards-editor').addEventListener('close', () => { ++REWARD_REQUEST_ID; });
  $('#reward-target').onchange = updateRewardTarget;
  $('#reward-player-search').oninput = () => {
    clearTimeout(REWARD_CANDIDATE_SEARCH_TIMER);
    REWARD_CANDIDATES_PAGE = 1;
    ++REWARD_CANDIDATES_REQUEST_ID;
    REWARD_CANDIDATE_SEARCH_TIMER = setTimeout(loadRewardCandidates, 250);
  };
  $('#reward-player-select-page').onclick = () => {
    const allSelected = REWARD_CANDIDATES.length > 0
      && REWARD_CANDIDATES.every((player) => REWARD_SELECTED_PLAYERS.has(Number(player.id)));
    if (allSelected) REWARD_CANDIDATES.forEach((player) => REWARD_SELECTED_PLAYERS.delete(Number(player.id)));
    else REWARD_CANDIDATES.forEach((player) => {
      if (REWARD_SELECTED_PLAYERS.size < 250) REWARD_SELECTED_PLAYERS.add(Number(player.id));
    });
    if (!allSelected && REWARD_SELECTED_PLAYERS.size >= 250) toast('حداکثر ۲۵۰ بازیکن در هر ثبت گروهی مجاز است.', 'err');
    $$('input[data-reward-player-id]', $('#reward-player-picker')).forEach((input) => {
      input.checked = REWARD_SELECTED_PLAYERS.has(Number(input.dataset.rewardPlayerId));
    });
    renderRewardSelectionCount();
  };
  $('#reward-player-picker').addEventListener('change', (event) => {
    const input = event.target.closest('input[data-reward-player-id]');
    if (!input) return;
    const id = Number(input.dataset.rewardPlayerId);
    if (input.checked && !REWARD_SELECTED_PLAYERS.has(id) && REWARD_SELECTED_PLAYERS.size >= 250) {
      input.checked = false;
      return toast('حداکثر ۲۵۰ بازیکن در هر ثبت گروهی مجاز است.', 'err');
    }
    if (input.checked) REWARD_SELECTED_PLAYERS.add(id);
    else REWARD_SELECTED_PLAYERS.delete(id);
    renderRewardSelectionCount();
  });
  $('#reward-player-picker').addEventListener('click', (event) => {
    if (event.target.closest('#reward-candidates-retry')) loadRewardCandidates();
  });
  $('#reward-candidates-prev').onclick = () => { if (REWARD_CANDIDATES_PAGE > 1) { REWARD_CANDIDATES_PAGE--; loadRewardCandidates(); } };
  $('#reward-candidates-next').onclick = () => { REWARD_CANDIDATES_PAGE++; loadRewardCandidates(); };
  $('#reward-award-form').onsubmit = async (event) => {
    event.preventDefault();
    const target = $('#reward-target').value;
    const title = $('#reward-award-title').value.trim();
    if (title.length < 2) return inlineSaveStatus('reward-award-feedback', 'error', 'عنوان جایزه را دست‌کم دو نویسه بنویس.');
    const body = {
      kind: $('#reward-award-kind').value,
      reward_type: $('#reward-award-type').value,
      title, value: $('#reward-award-value').value.trim(),
      message: $('#reward-award-message').value.trim(),
      status: $('#reward-award-status').value,
      delivery_status: $('#reward-award-delivery').value,
    };
    if (target === 'players') {
      const playerIds = [...REWARD_SELECTED_PLAYERS];
      if (!playerIds.length) return inlineSaveStatus('reward-award-feedback', 'error', 'پیش از ثبت، دست‌کم یک بازیکن را انتخاب کن.');
      if (playerIds.length > 250) return inlineSaveStatus('reward-award-feedback', 'error', 'حداکثر ۲۵۰ بازیکن را هم‌زمان انتخاب کن.');
      body.action = 'bulk_award'; body.player_ids = playerIds;
    } else {
      const stage = Number($('#reward-stage').value);
      if (!Number.isInteger(stage) || stage < 1) return inlineSaveStatus('reward-award-feedback', 'error', 'مرحلهٔ دارای نتیجه را انتخاب کن.');
      body.stage = stage;
      if (target === 'rank') { body.action = 'rank_award'; body.target = 'rank'; body.rank = Number($('#reward-rank').value); }
      else if (target === 'raffle') body.action = 'raffle';
      else return inlineSaveStatus('reward-award-feedback', 'error', 'روش تخصیص جایزه نامعتبر است.');
    }
    const submit = $('#reward-award-submit');
    submit.disabled = true;
    inlineSaveStatus('reward-award-feedback', 'saving', 'در حال ثبت و تخصیص جایزه…');
    try {
      const result = await api('/api/admin/rewards', body);
      let message = target === 'players'
        ? `${fmt(result.count || 0)} جایزه به‌صورت گروهی ثبت شد.`
        : `${result.player_name || 'برنده'} · رتبهٔ ${fmt(result.rank)} · مرحلهٔ ${fmt(result.stage)}`;
      if (result.source === 'raffle') message += ` · قرعه‌کشی از ${fmt(result.pool_size)} نفر`;
      inlineSaveStatus('reward-award-feedback', 'success', message);
      toast('جایزه ثبت شد', 'ok');
      $('#reward-award-title').value = '';
      $('#reward-award-value').value = '';
      $('#reward-award-message').value = '';
      REWARD_SELECTED_PLAYERS.clear();
      renderRewardSelectionCount();
      await Promise.all([loadAdminRewards(), loadRewardCandidates(), loadPlayers(), loadDash()]);
    } catch (error) {
      inlineSaveStatus('reward-award-feedback', 'error', `ثبت جایزه ناموفق بود: ${error.message}`);
      toast(error.message, 'err');
    } finally { submit.disabled = false; }
  };
  $('#reward-edit-close').onclick = () => $('#reward-edit-dialog').close();
  $('#reward-edit-cancel').onclick = () => $('#reward-edit-dialog').close();
  $('#reward-edit-form').onsubmit = async (event) => {
    event.preventDefault();
    const body = {
      action: 'update', reward_id: Number($('#reward-edit-id').value),
      kind: $('#reward-edit-kind').value, reward_type: $('#reward-edit-type').value,
      title: $('#reward-edit-title-input').value.trim(), value: $('#reward-edit-value').value.trim(),
      message: $('#reward-edit-message').value.trim(), status: $('#reward-edit-status').value,
      delivery_status: $('#reward-edit-delivery').value,
    };
    const submit = $('button[type="submit"]', $('#reward-edit-form'));
    submit.disabled = true;
    inlineSaveStatus('reward-edit-feedback', 'saving', 'در حال ذخیرهٔ جایزه…');
    try {
      await api('/api/admin/rewards', body);
      $('#reward-edit-dialog').close();
      toast('جایزه به‌روز شد', 'ok');
      await Promise.all([loadAdminRewards(), loadPlayers()]);
    } catch (error) {
      inlineSaveStatus('reward-edit-feedback', 'error', `ذخیرهٔ جایزه ناموفق بود: ${error.message}`);
      toast(error.message, 'err');
    } finally { submit.disabled = false; }
  };
  $('#admin-rewards-prev').onclick = () => { if (ADMIN_REWARDS_PAGE > 1) { ADMIN_REWARDS_PAGE--; loadAdminRewards(); } };
  $('#admin-rewards-next').onclick = () => { ADMIN_REWARDS_PAGE++; loadAdminRewards(); };
  $('#player-rewards-prev').onclick = () => { if (REWARD_PAGE > 1) { REWARD_PAGE--; loadPlayerRewards(); } };
  $('#player-rewards-next').onclick = () => { REWARD_PAGE++; loadPlayerRewards(); };
  $('#player-rewards-list').addEventListener('click', (event) => {
    if (event.target.closest('#player-rewards-retry')) loadPlayerRewards();
  });
  $('#player-password-close').onclick = () => $('#player-password-editor').close();
  $('#player-password-cancel').onclick = () => $('#player-password-editor').close();
  $('#player-reward-form').onsubmit = async (event) => {
    event.preventDefault();
    const submit = $('button[type="submit"]', $('#player-reward-form'));
    const title = $('#reward-title').value.trim();
    const message = $('#reward-message').value.trim();
    const playerId = REWARD_PLAYER_ID;
    if (!playerId || title.length < 2) return toast('عنوان جایزه را وارد کن', 'err');
    submit.disabled = true;
    inlineSaveStatus('reward-form-status', 'saving', 'در حال ثبت جایزه…');
    try {
      await api('/api/admin/player-reward', {
        action: 'create', player_id: playerId,
        kind: $('#reward-kind').value, emoji: $('#reward-icon').value, title, message,
      });
      if (playerId === REWARD_PLAYER_ID && $('#player-rewards-editor').open) {
        $('#reward-title').value = ''; $('#reward-message').value = '';
        inlineSaveStatus('reward-form-status', 'success', 'جایزه با موفقیت در پروفایل بازیکن ثبت شد.');
        await loadPlayerRewards();
      }
      toast('جایزه ثبت شد', 'ok');
      await loadPlayers();
    } catch (error) {
      inlineSaveStatus('reward-form-status', 'error', `ثبت جایزه ناموفق بود: ${error.message}`);
      toast(error.message, 'err');
    } finally { submit.disabled = false; }
  };
  $('#player-password-form').onsubmit = async (event) => {
    event.preventDefault();
    const password = $('#player-password-new').value;
    const confirmation = $('#player-password-confirm').value;
    if (password !== confirmation) return inlineSaveStatus('player-password-status', 'error', 'دو رمز واردشده یکسان نیستند.');
    if (password.length < 8 || /^\d+$/.test(password)) return inlineSaveStatus('player-password-status', 'error', 'رمز حداقل ۸ نویسه باشد و فقط عدد نباشد.');
    const submit = $('button[type="submit"]', $('#player-password-form'));
    submit.disabled = true;
    inlineSaveStatus('player-password-status', 'saving', 'در حال ذخیرهٔ رمز تازه…');
    try {
      await api('/api/admin/player', { player_id: PASSWORD_PLAYER_ID, action: 'reset_password', new_password: password });
      inlineSaveStatus('player-password-status', 'success', 'رمز تازه ذخیره شد؛ آن را فقط از راه امن به بازیکن بده.');
      $('#player-password-new').value = ''; $('#player-password-confirm').value = '';
      toast('رمز بازیکن به‌روز شد', 'ok');
      setTimeout(() => $('#player-password-editor').close(), 900);
    } catch (error) {
      inlineSaveStatus('player-password-status', 'error', `ذخیرهٔ رمز ناموفق بود: ${error.message}`);
      toast(error.message, 'err');
    } finally { submit.disabled = false; }
  };
  $('#result-edit-form').onsubmit = async (event) => {
    event.preventDefault();
    const score = Number($('#result-edit-score').value);
    const outcome = $('#result-edit-outcome').value;
    const win = outcome === 'win' ? 1 : 0;
    const reason = $('#result-edit-reason').value.trim();
    if (!Number.isInteger(score) || score < 0 || score > 1_000_000 || !['win', 'loss', 'timeout', 'quit', 'partial'].includes(outcome)) {
      return toast('امتیاز یا نوع پایان دور نامعتبر است', 'err');
    }
    if (reason.length < 5) {
      $('#result-edit-reason').focus();
      return inlineSaveStatus('result-edit-status', 'error', 'برای حسابرسی، دلیل اصلاح را دست‌کم ۵ نویسه بنویس.');
    }
    const submit = $('button[type="submit"]', $('#result-edit-form'));
    submit.disabled = true;
    try {
      await api('/api/admin/result', { action: 'update', score_id: RESULT_EDIT_ID, score, win, outcome, reason });
      $('#result-editor').close();
      toast('رتبه اصلاح شد', 'ok');
      await Promise.all([loadResults(), loadPlayers(), loadDash()]);
    } catch (err) { toast(err.message, 'err'); }
    finally { submit.disabled = false; }
  };
  $('#btn-clear-results').onclick = openResultsReset;
  $('#btn-csv').onclick = async () => {
    try {
      const blob = await api('/api/admin/export.csv');
      downloadBlob(blob, 'ptg-results.csv');
      toast('فایل CSV برای دانلود آماده شد', 'ok');
    } catch (e) { toast(e.message, 'err'); }
  };
  $('#btn-backup').onclick = async () => {
    try {
      const blob = await api('/api/admin/backup.sqlite3');
      const d = new Date();
      const stamp = d.getFullYear() + String(d.getMonth() + 1).padStart(2, '0') + String(d.getDate()).padStart(2, '0');
      downloadBlob(blob, `ptg-backup-${stamp}.sqlite3`);
      toast('فایل پشتیبان برای دانلود آماده شد', 'ok');
    } catch (e) { toast(e.message, 'err'); }
  };
  let timer = 0;
  $('#pl-search').oninput = () => {
    clearTimeout(timer);
    PLAYER_PAGE = 1;
    ++PLAYER_REQUEST_ID;
    $('#pl-table tbody').innerHTML = `<tr><td colspan="9" class="hint" style="text-align:center;padding:20px">در حال جست‌وجو…</td></tr>`;
    timer = setTimeout(loadPlayers, 300);
  };
  $('#pl-prev').onclick = () => { if (PLAYER_PAGE > 1) { PLAYER_PAGE--; loadPlayers(); } };
  $('#pl-next').onclick = () => { PLAYER_PAGE++; loadPlayers(); };
  $('#admin-rewards-search').oninput = () => {
    clearTimeout(REWARD_LIST_SEARCH_TIMER);
    ADMIN_REWARDS_PAGE = 1;
    ++ADMIN_REWARDS_REQUEST_ID;
    REWARD_LIST_SEARCH_TIMER = setTimeout(loadAdminRewards, 250);
  };
  $('#admin-rewards-status-filter').onchange = () => { ADMIN_REWARDS_PAGE = 1; loadAdminRewards(); };
  $('#admin-rewards-delivery-filter').onchange = () => { ADMIN_REWARDS_PAGE = 1; loadAdminRewards(); };
  $('#feedback-filter').onchange = () => { FEEDBACK_PAGE = 1; loadFeedback(); };
  $('#feedback-prev').onclick = () => { if (FEEDBACK_PAGE > 1) { FEEDBACK_PAGE--; loadFeedback(); } };
  $('#feedback-next').onclick = () => { FEEDBACK_PAGE++; loadFeedback(); };
  $('#res-stage-filter').onchange = () => { RESULT_PAGE = 1; loadResults(); };
  $('#res-flag-filter').onchange = () => { RESULT_PAGE = 1; loadResults(); };
  $('#res-search').oninput = () => {
    clearTimeout(RESULT_SEARCH_TIMER);
    RESULT_PAGE = 1;
    ++RESULT_REQUEST_ID;
    RESULT_SEARCH_TIMER = setTimeout(loadResults, 250);
  };
  $('#res-prev').onclick = () => { if (RESULT_PAGE > 1) { RESULT_PAGE--; loadResults(); } };
  $('#res-next').onclick = () => { RESULT_PAGE++; loadResults(); };
  $('#anticheat-prev').onclick = () => { if (ANTICHEAT_PAGE > 1) { ANTICHEAT_PAGE--; loadAnticheat(); } };
  $('#anticheat-next').onclick = () => { ANTICHEAT_PAGE++; loadAnticheat(); };
  adminRoot().addEventListener('click', async (e) => {
    const rewardButton = e.target.closest('[data-player-rewards]');
    if (rewardButton) {
      openPlayerRewards(rewardButton.dataset.playerRewards, rewardButton.dataset.playerName || 'بازیکن');
      return;
    }
    const passwordButton = e.target.closest('[data-player-password]');
    if (passwordButton) {
      openPlayerPassword(passwordButton.dataset.playerPassword, passwordButton.dataset.playerName || 'بازیکن');
      return;
    }
    const revokeReward = e.target.closest('[data-reward-delete]');
    if (revokeReward) {
      const rewardId = Number(revokeReward.dataset.rewardDelete);
      const playerId = REWARD_PLAYER_ID;
      if (!Number.isInteger(rewardId) || !playerId) return;
      const rewardTitle = revokeReward.closest('.admin-reward-row')?.querySelector('.admin-reward-copy b')?.textContent || 'جایزه';
      if (!await askConfirmation(`جایزهٔ «${rewardTitle}» از پروفایل «${REWARD_PLAYER_NAME}» (#${fmt(playerId)}) برداشته شود؟`, {
        title: 'حذف جایزه از پروفایل بازیکن', acceptText: 'حذف جایزه',
      })) return;
      revokeReward.disabled = true;
      try {
        await api('/api/admin/player-reward', { action: 'delete', reward_id: rewardId, player_id: playerId });
        toast('جایزه برداشته شد', 'ok');
        if (playerId === REWARD_PLAYER_ID && $('#player-rewards-editor').open) await loadPlayerRewards();
        await loadPlayers();
      } catch (error) {
        if (playerId === REWARD_PLAYER_ID) revokeReward.disabled = false;
        toast(error.message, 'err');
      }
      return;
    }
    const adminRewardEdit = e.target.closest('[data-admin-reward-edit]');
    if (adminRewardEdit) {
      openRewardEdit(ADMIN_REWARDS_BY_ID.get(Number(adminRewardEdit.dataset.adminRewardEdit)));
      return;
    }
    const adminRewardDelete = e.target.closest('[data-admin-reward-delete]');
    if (adminRewardDelete) {
      const rewardId = Number(adminRewardDelete.dataset.adminRewardDelete);
      const reward = ADMIN_REWARDS_BY_ID.get(rewardId);
      if (!reward || !Number.isInteger(rewardId)) return;
      if (!await askConfirmation(`جایزهٔ «${reward.title}» برای «${reward.player_name || 'بازیکن'}» (#${fmt(reward.player_id)}) حذف شود؟`, {
        title: 'حذف جایزه', acceptText: 'حذف جایزه',
      })) return;
      adminRewardDelete.disabled = true;
      try {
        await api('/api/admin/rewards', { action: 'delete', reward_id: rewardId });
        toast('جایزه حذف شد', 'ok');
        await Promise.all([loadAdminRewards(), loadPlayers(), loadDash()]);
      } catch (error) {
        adminRewardDelete.disabled = false;
        toast(error.message, 'err');
      }
      return;
    }
    const feedbackButton = e.target.closest('[data-feedback-action]');
    if (feedbackButton) {
      const feedbackId = Number(feedbackButton.dataset.feedbackId);
      const action = feedbackButton.dataset.feedbackAction;
      if (!Number.isInteger(feedbackId) || feedbackId < 1) return;
      if (action === 'delete' && !(await askConfirmation(`پیام بازخوردِ «${feedbackButton.dataset.feedbackName || 'ناشناس'}» (#${fmt(feedbackId)}) برای همیشه حذف شود؟`, {
        title: 'حذف پیام بازخورد', acceptText: 'حذف پیام',
      }))) return;
      feedbackButton.disabled = true;
      try {
        await api('/api/admin/feedback', {
          feedback_id: feedbackId, action,
          ...(action === 'status' ? { status: feedbackButton.dataset.feedbackStatus } : {}),
        });
        toast(action === 'delete' ? 'پیام حذف شد' : 'وضعیت پیام به‌روز شد', 'ok');
        await Promise.all([loadFeedback(), loadDash()]);
      } catch (err) { feedbackButton.disabled = false; toast(err.message, 'err'); }
      return;
    }
    const resultButton = e.target.closest('[data-result-action]');
    if (resultButton) {
      const scoreId = Number(resultButton.dataset.resultId);
      if (!Number.isInteger(scoreId)) return;
      if (resultButton.dataset.resultAction === 'edit') {
        RESULT_EDIT_ID = scoreId;
        $('#result-edit-reason').value = '';
        inlineSaveStatus('result-edit-status', 'idle', 'برای هر اصلاح، دلیل تازه‌ای ثبت کن.');
        $('#result-edit-player').textContent = `بازیکن: ${resultButton.dataset.resultName || '—'} · نتیجه #${fmt(scoreId)}`;
        $('#result-edit-score').value = resultButton.dataset.resultScore || '0';
        $('#result-edit-outcome').value = resultButton.dataset.resultOutcome || (resultButton.dataset.resultWin === '1' ? 'win' : 'partial');
        $('#result-editor').showModal();
        $('#result-edit-score').focus();
        return;
      }
      const resultAction = resultButton.dataset.resultAction;
      if (resultAction === 'flag') {
        const reason = await askPrompt('دلیل پرچم برای این نتیجه را وارد کن:', 'بررسی برگزارکننده', {
          title: 'ثبت پرچم نتیجه', inputLabel: 'دلیل پرچم', acceptText: 'ثبت دلیل',
        });
        if (reason === null || reason.trim().length < 2) return;
        resultButton.disabled = true;
        try {
          await api('/api/admin/result', { action: 'flag', score_id: scoreId, reason: reason.trim() });
          toast('پرچم به این نتیجه وصل شد', 'ok');
          await Promise.all([loadResults(), loadDash()]);
        } catch (err) { resultButton.disabled = false; toast(err.message, 'err'); }
        return;
      }
      if (resultAction === 'unflag') {
        const resultContext = resultButton.dataset.resultContext ? ` (${resultButton.dataset.resultContext})` : '';
        if (!(await askConfirmation(`پرچم‌های نتیجهٔ #${fmt(scoreId)} برای «${resultButton.dataset.resultName || 'بازیکن'}»${resultContext} برداشته شوند؟ خود نتیجه حفظ می‌شود.`, {
          title: 'تأیید نتیجه', acceptText: 'تأیید و نگه‌داشتن نتیجه',
        }))) return;
        resultButton.disabled = true;
        try {
          await api('/api/admin/result', { action: 'unflag', score_id: scoreId });
          toast('پرچم‌ها برداشته شد؛ نتیجه حفظ شد', 'ok');
          await Promise.all([loadResults(), loadDash(), $('#tab-anticheat').classList.contains('on') ? loadAnticheat() : Promise.resolve()]);
        } catch (err) { resultButton.disabled = false; toast(err.message, 'err'); }
        return;
      }
      const resultContext = resultButton.dataset.resultContext ? ` (${resultButton.dataset.resultContext})` : '';
      if (resultAction !== 'delete' || !(await askConfirmation(`نتیجهٔ #${fmt(scoreId)}${resultContext} برای «${resultButton.dataset.resultName || 'بازیکن'}» از رتبه‌بندی حذف شود؟ فقط همین نتیجه حذف می‌شود و حساب بازیکن باقی می‌ماند.`, {
        title: 'حذف نتیجهٔ مسابقه', acceptText: 'حذف نتیجه',
      }))) return;
      resultButton.disabled = true;
      try {
        await api('/api/admin/result', { action: 'delete', score_id: scoreId });
        toast('نتیجه حذف شد', 'ok');
        await Promise.all([loadResults(), loadPlayers(), loadDash(), $('#tab-anticheat').classList.contains('on') ? loadAnticheat() : Promise.resolve()]);
      } catch (err) { resultButton.disabled = false; toast(err.message, 'err'); }
      return;
    }
    const b = e.target.closest('[data-pact]');
    if (!b) return;
    const pid = +b.dataset.pid, act = b.dataset.pact;
    const playerName = b.dataset.pname || 'بازیکن';
    const reviewScoreId = b.dataset.reviewScoreId ? Number(b.dataset.reviewScoreId) : null;
    if (act === 'block') {
      const username = b.dataset.pusername ? ` (@${b.dataset.pusername})` : '';
      const resultContext = b.dataset.resultContext;
      const context = resultContext
        ? ` به‌دلیل نتیجهٔ #${fmt(reviewScoreId)} (${resultContext})`
        : '';
      if (!(await askConfirmation(`بازیکن «${playerName}»${username}${context} مسدود شود؟ دسترسی او به بازی و نشست‌های فعلی قطع می‌شود.`, {
        title: 'مسدودکردن بازیکن', acceptText: 'مسدود کردن بازیکن',
      }))) return;
    }
    if (act === 'delete' && !(await askConfirmation(`حساب «${playerName}» (#${fmt(pid)}) و همهٔ نتایج، تمرین‌ها و جوایز وابسته حذف شوند؟`, {
      title: 'حذف حساب بازیکن', acceptText: 'حذف حساب',
    }))) return;
    if (act === 'release_sid' && !(await askConfirmation(`شمارهٔ دانشجوییِ «${playerName}» آزاد شود؟ بازیکن برای ادامهٔ بازی باید شمارهٔ معتبر تازه‌ای را در پروفایل ثبت کند.`, {
      title: 'آزادسازی شمارهٔ دانشجویی', acceptText: 'آزادسازی شماره',
    }))) return;
    b.disabled = true;
    try {
      await api('/api/admin/player', {
        player_id: pid, action: act,
        ...(act === 'block' && Number.isSafeInteger(reviewScoreId) && reviewScoreId > 0
          ? { review_score_id: reviewScoreId } : {}),
      });
      toast(act === 'block' ? 'بازیکن مسدود شد' : act === 'unblock' ? 'بازیکن آزاد شد' : 'انجام شد', 'ok');
      await Promise.all([loadPlayers(), loadDash(), $('#tab-anticheat').classList.contains('on') ? loadAnticheat() : Promise.resolve()]);
    } catch (err) { b.disabled = false; toast(err.message, 'err'); }
  });
}

function showAdminMountFailure(error) {
  const root = adminRoot();
  const stateHolder = root.dataset ? root : document.body;
  let panel = root.querySelector('#admin-mount-error');
  if (!panel) {
    panel = document.createElement('section');
    panel.id = 'admin-mount-error';
    panel.className = 'admin-mount-error';
    root.appendChild(panel);
  }
  panel.innerHTML = `<div class="admin-mount-error-card" role="alert">
    <h1>پنل مدیریت بارگذاری نشد</h1>
    <p>${esc(error?.message || 'اتصال به سرور برقرار نشد.')}</p>
    <div class="row"><button type="button" class="btn primary" id="admin-mount-retry">تلاش دوباره</button>
      <button type="button" class="btn ghost" id="admin-mount-back">بازگشت به بازی</button></div>
  </div>`;
  $('#admin-mount-retry', panel).onclick = () => {
    panel.remove();
    stateHolder.dataset.mounted = '0';
    window.PTGAdminMount();
  };
  $('#admin-mount-back', panel).onclick = () => {
    TOKEN = '';
    sessionStorage.removeItem('ptg.admin');
    location.reload();
  };
}

window.PTGAdminMount = async function () {
  const root = adminRoot();
  const stateHolder = root.dataset ? root : document.body;
  if (!TOKEN) return showAdminLogin();
  if (stateHolder.dataset.mounted === '1' || stateHolder.dataset.mounted === 'loading') return;
  stateHolder.dataset.mounted = 'loading';
  root.querySelector('#admin-mount-error')?.remove();
  $('#panel').hidden = true;
  try {
    if (root.dataset.bound !== '1') {
      bind();
      root.dataset.bound = '1';
    }
    OVERVIEW = await api('/api/admin/overview');
    stateHolder.dataset.mounted = '1';
    $('#panel').hidden = false;
    showTab('stage');
  } catch (err) {
    stateHolder.dataset.mounted = 'error';
    showAdminMountFailure(err);
  }
};

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => window.PTGAdminMount(), { once: true });
} else {
  window.PTGAdminMount();
}

})();
