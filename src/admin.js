(() => {
/* ============================================================
   پنل مدیریت PLAY THE GAME — منطق کامل
   ============================================================ */
'use strict';

const adminRoot = () => document.getElementById('ptg-admin-root') || document;
const $ = (s, r) => (r || adminRoot()).querySelector(s);
const $$ = (s, r) => [...(r || adminRoot()).querySelectorAll(s)];
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = (n) => Number(n || 0).toLocaleString('fa-IR');
const num = (n, suffix = '') => `<span style="font-family:var(--f-body);font-variant-numeric:tabular-nums">${fmt(n)}${suffix}</span>`;
const pad = (n) => String(n).padStart(2, '0');
const askConfirmation = (message, options) => window.PTGDialog?.confirm
  ? window.PTGDialog.confirm(message, options) : Promise.resolve(false);
const askPrompt = (message, value, options) => window.PTGDialog?.prompt
  ? window.PTGDialog.prompt(message, value, options) : Promise.resolve(null);

function inlineSaveStatus(id, state, message) {
  const el = $('#' + id);
  if (!el) return;
  el.dataset.state = state;
  el.textContent = message;
}

function savedAtLabel() {
  return new Date().toLocaleTimeString('fa-IR', { hour: '2-digit', minute: '2-digit' });
}

function stageFormBody() {
  const picker = $('#f-games');
  const checked = new Set(picker ? $$('input[type="checkbox"]:checked', picker).map((input) => input.value) : []);
  const games = GAME_ORDER.filter((mode) => checked.has(mode));
  const body = {
    title: $('#f-title')?.value.trim() || '',
    stage: +($('#f-stage')?.value || 0) || 1,
    games,
    mode: games[0] || 'sort',
    lang: $('#f-lang')?.value || 'js',
    level: +($('#f-level')?.value || 0),
    time: +($('#f-time')?.value || 0),
    shields: +($('#f-shields')?.value || 0),
    bonus: +($('#f-bonus')?.value || 0),
    auto: SCHED === 'auto' ? 1 : 0,
  };
  if (SCHED === 'auto') {
    const start = $('#f-start')?.value || '';
    body.start_at = start ? Math.floor(new Date(start).getTime() / 1000) : null;
    body.window_min = +($('#f-window')?.value || 0) || 60;
  }
  return body;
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
    ? '⚠ تغییرات ذخیره‌نشده — برای اعمال آن‌ها «ذخیره» را بزن.'
    : '✓ همهٔ تغییرات ذخیره شده‌اند.');
}

function updateSettingsSaveStatus() {
  if (SETTINGS_SAVED_FORM === null) return;
  const dirty = JSON.stringify(settingsFormBody()) !== SETTINGS_SAVED_FORM;
  inlineSaveStatus('settings-save-status', dirty ? 'dirty' : 'success', dirty
    ? '⚠ تغییرات ذخیره‌نشده — برای اعمال آن‌ها «ذخیرهٔ تنظیمات» را بزن.'
    : '✓ همهٔ تغییرات ذخیره شده‌اند.');
}

let TOKEN = sessionStorage.getItem('ptg.admin') || '';
let OVERVIEW = null;
let SCHED = 'manual';
let PLAYER_PAGE = 1;
let FEEDBACK_PAGE = 1;
let RESULT_PAGE = 1;
let RESULT_EDIT_ID = null;
let REWARD_PLAYER_ID = null;
let REWARD_PAGE = 1;
let REWARD_REQUEST_ID = 0;
let PLAYER_REQUEST_ID = 0;
let FEEDBACK_REQUEST_ID = 0;
let RESULT_REQUEST_ID = 0;
let DASH_REQUEST_ID = 0;
let PASSWORD_PLAYER_ID = null;
let GAME_ORDER = [];
let STAGE_SAVED_FORM = null;
let STAGE_EDIT_VERSION = 0;
let STAGE_REQUEST_ID = 0;
const STAGE_TOUCHED_FIELDS = new Set();
let SETTINGS_SAVED_FORM = null;
let STAGE_COUNTDOWN_TIMER = null;
let STAGE_RECHECKING = false;
let STAGE_RECHECK_AFTER = 0;
const PAGE_SIZE = 50;
const REWARD_PAGE_SIZE = 50;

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
  location.replace('/');
}
function showTab(tab) {
  $$('.tab').forEach((t) => t.classList.toggle('on', t.id === 'tab-' + tab));
  $$('.tabs button').forEach((b) => b.classList.toggle('on', b.dataset.tab === tab));
  if (tab === 'dash') loadDash();
  if (tab === 'stage') loadStage();
  if (tab === 'players') loadPlayers();
  if (tab === 'feedback') loadFeedback();
  if (tab === 'results') loadResults();
  if (tab === 'settings') loadSettings();
}

function paintGameOrder() {
  const picker = $('#f-games');
  if (!picker) return;
  const inputs = $$('input[type="checkbox"]', picker);
  const selected = new Set(inputs.filter((input) => input.checked).map((input) => input.value));
  GAME_ORDER = GAME_ORDER.filter((mode) => selected.has(mode));
  inputs.forEach((input) => { if (input.checked && !GAME_ORDER.includes(input.value)) GAME_ORDER.push(input.value); });
  $$('.game-option', picker).forEach((row) => {
    const mode = row.dataset.mode;
    const index = GAME_ORDER.indexOf(mode);
    const rank = $('.game-order-number', row);
    const up = $('[data-game-move="up"]', row);
    const down = $('[data-game-move="down"]', row);
    if (rank) rank.textContent = index < 0 ? '—' : `#${fmt(index + 1)}`;
    if (up) up.disabled = index <= 0;
    if (down) down.disabled = index < 0 || index >= GAME_ORDER.length - 1;
    row.classList.toggle('not-selected', index < 0);
  });
}

/* ============================================================
   داشبورد
   ============================================================ */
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
    <div class="stat"><b>${fmt(s.players)}</b><span>بازیکن ثبت‌نام‌شده</span></div>
    <div class="stat"><b>${fmt(s.attempts)}</b><span>شرکت در مسابقه</span></div>
    <div class="stat"><b>${fmt(s.flags)}</b><span>پرچم ضدتقلب</span></div>
    <div class="stat"><b>${fmt((d.top || []).length)}</b><span>رکورد در جدول</span></div>
    <div class="stat"><b>${fmt(s.new_feedback)}</b><span>بازخورد جدید</span></div>`;

  const st = d.stage;
  const names = { open: 'باز', closed: 'بسته', soon: 'به‌زودی' };
  $('#state-pill').textContent = names[st.state] || st.state;
  $('#state-pill').className = 'pill' + (st.state === 'open' ? '' : st.state === 'soon' ? ' soon' : ' off');
  const levelName = { 1: 'آسان', 2: 'متوسط', 3: 'سخت' }[st.level] || st.level;
  $('#current-info').innerHTML = `
    <div style="font-family:var(--f-title);font-size:1.3rem;color:var(--txt);margin-bottom:8px">${esc(st.title || 'مرحلهٔ ' + st.stage)}</div>
    <div style="display:flex;gap:16px;flex-wrap:wrap;font-size:.82rem">
      <span>بازی‌ها: <b style="color:var(--txt)">${esc((st.games || [st.mode]).map((m) => (OVERVIEW.modes || {})[m] || m).join('، '))}</b></span>
      <span>سطح: <b style="color:var(--txt)">${esc(levelName)}</b></span>
      <span>زمان: <b style="color:var(--txt)">${num(st.time, ' ثانیه')}</b></span>
      <span>شیلد: <b style="color:var(--txt)">${num(st.shields)}</b></span>
      <span>جایزه: <b style="color:var(--txt)">${num(st.bonus, ' ثانیه')}</b></span>
    </div>`;
  $('#audit').innerHTML = (d.audit || []).slice(0, 14).map((a) => {
    const dt = new Date(a.at * 1000);
    return `<div class="audit-item"><span class="t">${pad(dt.getHours())}:${pad(dt.getMinutes())}</span>
      <span class="a">${esc(a.action)}</span><span class="d">${esc(a.detail || '')}</span></div>`;
  }).join('') || '<div class="hint">هنوز فعالیتی نیست</div>';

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
  const games = Array.isArray(stage.games) && stage.games.length ? [...stage.games] : [stage.mode || 'sort'];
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
    const startAt = Number(stage.start_at) || 0;
    body.start_at = startAt;
    body.window_min = Math.max(1, Math.min(600, Math.round(((Number(stage.end_at) || 0) - startAt) / 60) || 60));
  }
  return body;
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
        note.innerHTML = `⏳ مرحله به‌صورت خودکار در <b>${fmt(Math.floor(remaining / 60))} دقیقه و ${fmt(remaining % 60)} ثانیه</b> باز می‌شود.`;
        return;
      }
      note.textContent = '⏳ زمان شروع رسیده؛ در حال بررسی وضعیت از سرور…';
      if (STAGE_RECHECKING || Date.now() < STAGE_RECHECK_AFTER) return;
      STAGE_RECHECKING = true;
      STAGE_RECHECK_AFTER = Date.now() + 5000;
      api('/api/admin/active').then((latest) => {
        if (latest?.stage) paintStageNote(latest.stage);
      }).catch(() => {
        note.textContent = '⚠ زمان شروع رسیده اما تأیید سرور دریافت نشد؛ دوباره تلاش می‌شود.';
      }).finally(() => { STAGE_RECHECKING = false; });
    };
    tick();
    STAGE_COUNTDOWN_TIMER = setInterval(tick, 1000);
  } else if (stage.state === 'open') {
    note.textContent = '✅ مرحله باز است — بازیکن‌ها می‌توانند بازی کنند.';
  } else {
    note.textContent = '🔒 مرحله بسته است.';
  }
}

function applyStageForm(stage) {
  const picker = $('#f-games');
  const selectedGames = Array.isArray(stage.games) && stage.games.length ? stage.games : [stage.mode];
  $$('input[type="checkbox"]', picker).forEach((input) => { input.checked = selectedGames.includes(input.value); });
  GAME_ORDER = selectedGames.filter((mode) => $$('input[type="checkbox"]', picker).some((input) => input.value === mode));
  paintGameOrder();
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
  $('#f-start').value = '';
  $('#f-window').value = 60;
  if (stage.start_at) {
    const date = new Date(Number(stage.start_at) * 1000);
    const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
    $('#f-start').value = local;
    $('#f-window').value = Math.max(1, Math.round(((Number(stage.end_at) || 0) - Number(stage.start_at)) / 60) || 60);
  }
  paintStageNote(stage);
}

function markStageEdited(eventOrField) {
  const target = eventOrField?.target;
  const field = typeof eventOrField === 'string' ? eventOrField
    : target?.closest?.('#f-games') ? 'f-games' : target?.id || '';
  if (field) STAGE_TOUCHED_FIELDS.add(field);
  STAGE_EDIT_VERSION++;
  updateStageSaveStatus();
}

function captureStageDraft() {
  const ids = ['f-title', 'f-stage', 'f-lang', 'f-level', 'f-time', 'f-shields', 'f-bonus', 'f-start', 'f-window'];
  const values = Object.fromEntries(ids.map((id) => [id, $('#' + id)?.value ?? '']));
  const picker = $('#f-games');
  return {
    touched: new Set(STAGE_TOUCHED_FIELDS), values, sched: SCHED,
    games: $$('input[type="checkbox"]:checked', picker).map((input) => input.value),
    gameOrder: [...GAME_ORDER],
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
    inlineSaveStatus('save-msg', 'error', `❌ بارگیری تنظیمات مرحله ناموفق بود: ${e.message}`);
    toast(e.message, 'err');
    return;
  }
  if (requestId !== STAGE_REQUEST_ID) return;
  const s = d.stage;
  let modes;
  try { modes = OVERVIEW?.modes || (await api('/api/admin/overview')).modes || {}; }
  catch (e) {
    if (requestId === STAGE_REQUEST_ID) {
      inlineSaveStatus('save-msg', 'error', `❌ دریافت فهرست بازی‌ها ناموفق بود: ${e.message}`);
      toast(e.message, 'err');
    }
    return;
  }
  if (requestId !== STAGE_REQUEST_ID) return;
  const draft = editVersion !== STAGE_EDIT_VERSION ? captureStageDraft() : null;
  const picker = $('#f-games');
  if (!picker.dataset.ready) {
    picker.innerHTML = Object.entries(modes).map(([k, v]) => `
      <div class="game-option" data-mode="${esc(k)}">
        <label class="game-choice"><input type="checkbox" value="${esc(k)}"><span>${esc(v)}</span></label>
        <div class="game-order-controls"><span class="game-order-number">—</span>
          <button type="button" class="game-move" data-game-move="up" aria-label="بالا بردن بازی" title="بالاتر">↑</button>
          <button type="button" class="game-move" data-game-move="down" aria-label="پایین بردن بازی" title="پایین‌تر">↓</button>
        </div>
      </div>`).join('');
    picker.addEventListener('change', (event) => {
      const input = event.target.closest('input[type="checkbox"]');
      if (!input) return;
      if (input.checked && !GAME_ORDER.includes(input.value)) GAME_ORDER.push(input.value);
      if (!input.checked) GAME_ORDER = GAME_ORDER.filter((mode) => mode !== input.value);
      paintGameOrder();
      markStageEdited('f-games');
    });
    picker.addEventListener('click', (event) => {
      const move = event.target.closest('[data-game-move]');
      if (!move) return;
      event.preventDefault(); event.stopPropagation();
      const mode = move.closest('.game-option')?.dataset.mode;
      const index = GAME_ORDER.indexOf(mode);
      const next = index + (move.dataset.gameMove === 'up' ? -1 : 1);
      if (index < 0 || next < 0 || next >= GAME_ORDER.length) return;
      [GAME_ORDER[index], GAME_ORDER[next]] = [GAME_ORDER[next], GAME_ORDER[index]];
      paintGameOrder();
      markStageEdited('f-games');
    });
    picker.dataset.ready = '1';
  }
  applyStageForm(s);
  if (draft) restoreStageDraft(draft);
  STAGE_SAVED_FORM = JSON.stringify(stageBodyFromServer(s));
  STAGE_TOUCHED_FIELDS.clear();
  if (JSON.stringify(stageFormBody()) !== STAGE_SAVED_FORM) updateStageSaveStatus();
  else inlineSaveStatus('save-msg', 'success', '✓ تنظیمات مرحله از سرور بارگیری شد؛ همهٔ تغییرات ذخیره شده‌اند.');
}

async function saveStage() {
  if (STAGE_SAVED_FORM === null) {
    inlineSaveStatus('save-msg', 'error', '❌ ابتدا باید تنظیمات مرحله از سرور بارگیری شوند.');
    return toast('بارگیری تنظیمات مرحله هنوز کامل نشده است', 'err');
  }
  const body = stageFormBody();
  if (!body.games.length) {
    inlineSaveStatus('save-msg', 'error', '❌ حداقل یک بازی انتخاب کن؛ تغییرات هنوز ذخیره نشده‌اند.');
    return toast('حداقل یک بازی برای مسابقه انتخاب کن', 'err');
  }
  if (SCHED === 'auto' && !$('#f-start').value) {
    inlineSaveStatus('save-msg', 'error', '❌ تاریخ و ساعت شروع را وارد کن؛ تغییرات هنوز ذخیره نشده‌اند.');
    return toast('تاریخ و ساعت شروع را وارد کن', 'err');
  }
  ++STAGE_REQUEST_ID; // a pending GET must never replace the form while this save is in flight
  const button = $('#btn-save');
  const restingLabel = button.textContent;
  let savedLabel = false;
  button.disabled = true;
  button.textContent = 'در حال ذخیره…';
  inlineSaveStatus('save-msg', 'saving', '⏳ در حال ذخیرهٔ تنظیمات مرحله در سرور…');
  try {
    const submittedForm = JSON.stringify(body);
    const saved = await api('/api/admin/active', body);
    const canonicalStage = saved?.stage;
    if (!canonicalStage) throw new Error('پاسخ معتبر مرحله از سرور دریافت نشد');
    const canonicalForm = stageBodyFromServer(canonicalStage);
    STAGE_SAVED_FORM = JSON.stringify(canonicalForm);
    STAGE_TOUCHED_FIELDS.clear();
    if (JSON.stringify(stageFormBody()) === submittedForm) applyStageForm(canonicalStage);
    button.textContent = '✓ ذخیره شد';
    savedLabel = true;
    if (JSON.stringify(stageFormBody()) === STAGE_SAVED_FORM) {
      inlineSaveStatus('save-msg', 'success', `✓ تنظیمات مرحلهٔ تأییدشدهٔ سرور در ساعت ${savedAtLabel()} ذخیره شد.`);
    } else {
      inlineSaveStatus('save-msg', 'dirty', '✓ نسخهٔ تأییدشدهٔ سرور ذخیره شد؛ تغییرات تازه هنوز ذخیره نشده‌اند.');
    }
    toast('تنظیمات مرحله ذخیره شد', 'ok');
    loadDash();
  } catch (e) {
    inlineSaveStatus('save-msg', 'error', `❌ ذخیرهٔ مرحله ناموفق بود: ${e.message} · تغییراتت باقی مانده‌اند.`);
    toast(e.message, 'err');
  } finally {
    button.disabled = false;
    if (savedLabel) setTimeout(() => { if (button.textContent === '✓ ذخیره شد') button.textContent = restingLabel; }, 2400);
    else button.textContent = restingLabel;
  }
}

async function stageAction(act) {
  if (STAGE_SAVED_FORM !== null && JSON.stringify(stageFormBody()) !== STAGE_SAVED_FORM) {
    inlineSaveStatus('save-msg', 'dirty', '⚠ ابتدا تغییرات ذخیره‌نشده را ذخیره کن، سپس وضعیت مرحله را عوض کن.');
    toast('ابتدا تغییرات ذخیره‌نشدهٔ مرحله را ذخیره کن', 'err');
    return;
  }
  ++STAGE_REQUEST_ID;
  inlineSaveStatus('save-msg', 'saving', '⏳ در حال به‌روزرسانی وضعیت مسابقه…');
  try {
    await api('/api/admin/' + act, {});
    toast(act === 'open' ? 'مرحله باز شد' : 'مرحله بسته شد', 'ok');
    await loadStage();
    loadDash();
  } catch (e) {
    inlineSaveStatus('save-msg', 'error', `❌ به‌روزرسانی وضعیت مرحله ناموفق بود: ${e.message}`);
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
        <button class="btn primary sm" data-player-rewards="${p.id}" data-player-name="${esc(p.name)}">🎁 هدیه</button>
        <button class="btn ghost sm" data-player-password="${p.id}" data-player-name="${esc(p.name)}">رمز تازه</button>
        ${p.blocked
          ? `<button class="btn ghost sm" data-pact="unblock" data-pid="${p.id}">آزاد</button>`
          : `<button class="btn ghost sm" data-pact="block" data-pid="${p.id}">مسدود</button>`}
        ${p.student_id ? `<button class="btn ghost sm" data-pact="release_sid" data-pid="${p.id}" title="اگر شماره اشتباه ثبت شده">آزادسازی شماره</button>` : ''}
        <button class="btn danger sm" data-pact="delete" data-pid="${p.id}">حذف</button>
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
    const labels = { win: 'برد مسابقه', occasion: 'مناسبت', gift: 'هدیه', other: 'سایر' };
    if (!data.rewards?.length) {
      list.innerHTML = '<p class="hint">هنوز جایزه‌ای ثبت نشده است.</p>';
      return;
    }
    list.innerHTML = data.rewards.map((reward) => {
      const date = new Date(Number(reward.created_at || 0) * 1000)
        .toLocaleString('fa-IR', { dateStyle: 'medium', timeStyle: 'short' });
      return `<article class="admin-reward-row"><span class="admin-reward-icon">${esc(reward.emoji || '🎁')}</span>
        <div class="admin-reward-copy"><b>${esc(reward.title)}</b><p>${esc(reward.message || '')}</p>
        <small>${esc(labels[reward.kind] || 'جایزه')} · ${esc(date)}</small></div>
        <button type="button" class="btn danger sm" data-reward-delete="${reward.id}" aria-label="حذف جایزهٔ ${esc(reward.title)}">حذف</button></article>`;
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
      <footer>${actions}<button class="btn danger sm" data-feedback-action="delete" data-feedback-id="${row.id}">حذف</button></footer>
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
  const params = new URLSearchParams({ page: String(requestedPage), page_size: String(PAGE_SIZE), flag: requestedFlag });
  if (requestedStage !== 'all') params.set('stage', requestedStage);
  const d = await api('/api/admin/results?' + params.toString()).catch((e) => {
    if (requestId === RESULT_REQUEST_ID) toast(e.message, 'err');
    return null;
  });
  if (requestId !== RESULT_REQUEST_ID || requestedPage !== RESULT_PAGE
      || requestedStage !== (stageFilter?.value || 'all')
      || requestedFlag !== (flagFilter?.value || 'all') || !d) return;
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
  if (!d.rows.length) { tb.innerHTML = `<tr><td colspan="11" class="hint" style="text-align:center;padding:20px">هنوز نتیجه‌ای ثبت نشده</td></tr>`; return; }
  tb.innerHTML = d.rows.map((r, i) => `
    <tr>
      <td class="num" data-label="#">${fmt((RESULT_PAGE - 1) * PAGE_SIZE + i + 1)}</td>
      <td data-label="نام"><b>${esc(r.name)}</b></td>
      <td data-label="کاربری" style="direction:ltr;text-align:right;font-family:var(--f-code);font-size:.8rem">${esc(r.username) || '—'}</td>
      <td data-label="رشته">${esc(r.major) || '—'}</td>
      <td data-label="مرحله / بازی">مرحلهٔ ${fmt(r.stage)} · ${esc((OVERVIEW?.modes || {})[r.mode] || r.mode)}</td>
      <td class="num" data-label="خطوط">${esc(r.lines)}</td>
      <td class="num" data-label="امتیاز" style="color:var(--cyan)">${fmt(r.score)}</td>
      <td data-label="وضعیت">${(() => {
        const outcome = r.outcome || (Number(r.win) ? 'win' : 'partial');
        const labels = { win: ['برد', 'ok'], loss: ['باخت', 'flag'], timeout: ['اتمام زمان', 'neutral'], quit: ['خروج بازیکن', 'neutral'], partial: ['پایان بدون برد/باخت', 'neutral'] };
        const [label, tone] = labels[outcome] || labels.partial;
        return `<span class="badge ${tone}">${label}</span>`;
      })()}</td>
      <td class="num" data-label="زمان باقی‌مانده">${num(r.time_left, ' ثانیه')}</td>
      <td data-label="پرچم">${r.flag ? `<span class="badge flag" title="${esc(r.flag)}">⚠ تقلب</span>` : '<span class="badge ok">سالم</span>'}</td>
      <td class="ops"><button class="btn ghost sm" data-result-action="edit" data-result-id="${r.id}" data-result-score="${r.score}" data-result-win="${Number(r.win) ? 1 : 0}" data-result-outcome="${esc(r.outcome || (Number(r.win) ? 'win' : 'partial'))}" data-result-name="${esc(r.name)}">ویرایش نتیجه</button><button class="btn ghost sm" data-result-action="${r.flag ? 'unflag' : 'flag'}" data-result-id="${r.id}">${r.flag ? 'رفع پرچم' : 'پرچم‌گذاری'}</button><button class="btn danger sm" data-result-action="delete" data-result-id="${r.id}">حذف</button></td>
    </tr>`).join('');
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
    inlineSaveStatus('settings-save-status', 'error', `❌ بارگیری تنظیمات سایت ناموفق بود: ${e.message}`);
    toast(e.message, 'err');
    return;
  }
  if (!d) {
    inlineSaveStatus('settings-save-status', 'error', '❌ تنظیمات سایت دریافت نشد. اتصال را بررسی و دوباره تلاش کن.');
    return;
  }
  const canonical = settingsBodyFromServer(d.settings || {});
  applySettingsForm(canonical);
  SETTINGS_SAVED_FORM = JSON.stringify(canonical);
  inlineSaveStatus('settings-save-status', 'success', '✓ تنظیمات سایت از سرور بارگیری شد؛ همهٔ تغییرات ذخیره شده‌اند.');
}

async function saveSettings() {
  const body = settingsFormBody();
  const button = $('#btn-save-settings');
  const restingLabel = button.textContent;
  let savedLabel = false;
  button.disabled = true;
  button.textContent = 'در حال ذخیره…';
  inlineSaveStatus('settings-save-status', 'saving', '⏳ در حال ذخیرهٔ تنظیمات سایت در سرور…');
  try {
    const submittedForm = JSON.stringify(body);
    const saved = await api('/api/admin/settings', body);
    if (!saved?.settings) throw new Error('پاسخ معتبر تنظیمات از سرور دریافت نشد');
    const canonical = settingsBodyFromServer(saved.settings);
    SETTINGS_SAVED_FORM = JSON.stringify(canonical);
    if (JSON.stringify(settingsFormBody()) === submittedForm) applySettingsForm(canonical);
    button.textContent = '✓ ذخیره شد';
    savedLabel = true;
    if (JSON.stringify(settingsFormBody()) === SETTINGS_SAVED_FORM) {
      inlineSaveStatus('settings-save-status', 'success', `✓ تنظیمات تأییدشدهٔ سرور در ساعت ${savedAtLabel()} ذخیره شد.`);
    } else {
      inlineSaveStatus('settings-save-status', 'dirty', '✓ نسخهٔ تأییدشدهٔ سرور ذخیره شد؛ تغییرات تازه هنوز ذخیره نشده‌اند.');
    }
    toast('تنظیمات سایت ذخیره شد', 'ok');
  } catch (e) {
    inlineSaveStatus('settings-save-status', 'error', `❌ ذخیرهٔ تنظیمات ناموفق بود: ${e.message} · تغییراتت باقی مانده‌اند.`);
    toast(e.message, 'err');
  } finally {
    button.disabled = false;
    if (savedLabel) setTimeout(() => { if (button.textContent === '✓ ذخیره شد') button.textContent = restingLabel; }, 2400);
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
  const purgePhrase = 'حذف همه';
  const updatePurgeSubmit = () => {
    purgeSubmit.disabled = purgeInput.value.normalize('NFKC').trim() !== purgePhrase;
  };
  $('#btn-purge-participants').onclick = () => {
    $('#player-purge-form').reset();
    inlineSaveStatus('player-purge-status', 'idle', 'تا پیش از تأیید نهایی هیچ داده‌ای تغییر نمی‌کند.');
    updatePurgeSubmit();
    purgeDialog.showModal();
    purgeInput.focus();
  };
  $('#player-purge-close').onclick = () => purgeDialog.close();
  $('#player-purge-cancel').onclick = () => purgeDialog.close();
  purgeInput.addEventListener('input', updatePurgeSubmit);
  purgeDialog.addEventListener('close', () => {
    $('#player-purge-form').reset();
    inlineSaveStatus('player-purge-status', 'idle', 'تا پیش از تأیید نهایی هیچ داده‌ای تغییر نمی‌کند.');
    updatePurgeSubmit();
  });
  $('#player-purge-form').onsubmit = async (event) => {
    event.preventDefault();
    if (purgeInput.value.normalize('NFKC').trim() !== purgePhrase) {
      updatePurgeSubmit();
      return inlineSaveStatus('player-purge-status', 'error', 'عبارت تأیید با متن خواسته‌شده یکسان نیست.');
    }
    purgeSubmit.disabled = true;
    inlineSaveStatus('player-purge-status', 'saving', 'در حال پاک‌سازی امن و یک‌جای داده‌ها…');
    try {
      const result = await api('/api/admin/participants/reset', { confirmation: purgePhrase });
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
  $('#reward-editor-close').onclick = () => $('#player-rewards-editor').close();
  $('#reward-form-cancel').onclick = () => $('#player-rewards-editor').close();
  $('#player-rewards-editor').addEventListener('close', () => { ++REWARD_REQUEST_ID; });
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
        kind: $('#reward-kind').value, emoji: $('#reward-emoji').value, title, message,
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
    if (!Number.isInteger(score) || score < 0 || score > 1_000_000 || !['win', 'loss', 'timeout', 'quit', 'partial'].includes(outcome)) {
      return toast('امتیاز یا نوع پایان دور نامعتبر است', 'err');
    }
    const submit = $('button[type="submit"]', $('#result-edit-form'));
    submit.disabled = true;
    try {
      await api('/api/admin/result', { action: 'update', score_id: RESULT_EDIT_ID, score, win, outcome });
      $('#result-editor').close();
      toast('رتبه اصلاح شد', 'ok');
      await Promise.all([loadResults(), loadPlayers(), loadDash()]);
    } catch (err) { toast(err.message, 'err'); }
    finally { submit.disabled = false; }
  };
  $('#btn-clear-results').onclick = async () => {
    if (!await askConfirmation('همهٔ نتایج، رتبه‌ها و دورهای مرتبط پاک شوند؟ حساب‌های بازیکنان و تنظیمات سایت باقی می‌مانند؟')) return;
    try {
      const result = await api('/api/admin/results/reset', {});
      RESULT_PAGE = 1;
      await Promise.all([loadResults(), loadPlayers(), loadDash()]);
      toast(`${fmt(result.deleted)} نتیجه پاک شد؛ حساب‌ها باقی ماندند.`, 'ok');
    } catch (e) { toast(e.message, 'err'); }
  };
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
  $('#feedback-filter').onchange = () => { FEEDBACK_PAGE = 1; loadFeedback(); };
  $('#feedback-prev').onclick = () => { if (FEEDBACK_PAGE > 1) { FEEDBACK_PAGE--; loadFeedback(); } };
  $('#feedback-next').onclick = () => { FEEDBACK_PAGE++; loadFeedback(); };
  $('#res-stage-filter').onchange = () => { RESULT_PAGE = 1; loadResults(); };
  $('#res-flag-filter').onchange = () => { RESULT_PAGE = 1; loadResults(); };
  $('#res-prev').onclick = () => { if (RESULT_PAGE > 1) { RESULT_PAGE--; loadResults(); } };
  $('#res-next').onclick = () => { RESULT_PAGE++; loadResults(); };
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
      if (!await askConfirmation('این جایزه از پروفایل بازیکن برداشته شود؟')) return;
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
    const feedbackButton = e.target.closest('[data-feedback-action]');
    if (feedbackButton) {
      const feedbackId = Number(feedbackButton.dataset.feedbackId);
      const action = feedbackButton.dataset.feedbackAction;
      if (!Number.isInteger(feedbackId) || feedbackId < 1) return;
      if (action === 'delete' && !(await askConfirmation('این پیام بازخورد برای همیشه حذف شود؟'))) return;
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
        if (!(await askConfirmation('پرچم‌های این نتیجه برداشته شوند؟'))) return;
        resultButton.disabled = true;
        try {
          await api('/api/admin/result', { action: 'unflag', score_id: scoreId });
          toast('پرچم‌های نتیجه برداشته شد', 'ok');
          await Promise.all([loadResults(), loadDash()]);
        } catch (err) { resultButton.disabled = false; toast(err.message, 'err'); }
        return;
      }
      if (resultAction !== 'delete' || !(await askConfirmation('این نتیجه از رتبه‌بندی حذف شود؟ حساب بازیکن باقی می‌ماند و می‌تواند دوباره بازی کند.'))) return;
      resultButton.disabled = true;
      try {
        await api('/api/admin/result', { action: 'delete', score_id: scoreId });
        toast('نتیجه حذف شد', 'ok');
        await Promise.all([loadResults(), loadPlayers(), loadDash()]);
      } catch (err) { resultButton.disabled = false; toast(err.message, 'err'); }
      return;
    }
    const b = e.target.closest('[data-pact]');
    if (!b) return;
    const pid = +b.dataset.pid, act = b.dataset.pact;
    if (act === 'delete' && !(await askConfirmation('این بازیکن و همهٔ نتایجش حذف شود؟'))) return;
    if (act === 'release_sid' && !(await askConfirmation('شمارهٔ دانشجویی آزاد شود؟ بازیکن برای ادامهٔ بازی باید شمارهٔ معتبر تازه‌ای را در پروفایل ثبت کند.'))) return;
    b.disabled = true;
    try {
      await api('/api/admin/player', { player_id: pid, action: act });
      toast('انجام شد', 'ok');
      await Promise.all([loadPlayers(), loadDash()]);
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
  if (!TOKEN) return logout();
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

})();
