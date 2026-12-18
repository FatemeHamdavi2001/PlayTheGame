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

let TOKEN = sessionStorage.getItem('ptg.admin') || '';
let OVERVIEW = null;
let SCHED = 'manual';
let PLAYER_PAGE = 1;
let FEEDBACK_PAGE = 1;
let RESULT_PAGE = 1;
let RESULT_EDIT_ID = null;
let GAME_ORDER = [];
const PAGE_SIZE = 50;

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
  let d;
  try { d = await api('/api/admin/overview'); } catch (e) { toast(e.message, 'err'); return; }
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

  // جدول برترین‌ها
  if (d.top?.length) {
    const card = document.createElement('div');
    card.className = 'card';
    card.innerHTML = `<div class="card-head"><h2>برترین‌های همهٔ مراحل</h2></div>
      <div class="table-wrap"><table><thead><tr><th>#</th><th>نام</th><th>بازی</th><th>خط‌ها</th><th>امتیاز</th></tr></thead><tbody>
      ${d.top.map((r, i) => `<tr><td class="num">${fmt(i + 1)}</td><td>${esc(r.name)}</td>
        <td>${esc((OVERVIEW.modes || {})[r.mode] || r.mode)}</td><td class="num" data-label="خطوط">${esc(r.lines)}</td>
        <td class="num" data-label="امتیاز" style="color:var(--cyan)">${fmt(r.score)}</td></tr>`).join('')}
      </tbody></table></div>`;
    const old = $('#dash-top');
    if (old) old.remove();
    card.id = 'dash-top';
    $('#tab-dash').appendChild(card);
  }
}

/* ============================================================
   مرحله
   ============================================================ */
async function loadStage() {
  const d = await api('/api/admin/active').catch((e) => { toast(e.message, 'err'); return null; });
  if (!d) return;
  const s = d.stage;
  const modes = OVERVIEW?.modes || (await api('/api/admin/overview')).modes || {};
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
    });
    picker.dataset.ready = '1';
  }
  const selectedGames = Array.isArray(s.games) && s.games.length ? s.games : [s.mode];
  $$('input[type="checkbox"]', picker).forEach((input) => { input.checked = selectedGames.includes(input.value); });
  GAME_ORDER = selectedGames.filter((mode) => $$('input[type="checkbox"]', picker).some((input) => input.value === mode));
  paintGameOrder();
  $('#f-title').value = s.title || '';
  $('#f-stage').value = s.stage;
  $('#f-lang').value = s.lang;
  $('#f-level').value = s.level;
  $('#f-time').value = s.time;
  $('#f-shields').value = s.shields;
  $('#f-bonus').value = s.bonus;
  SCHED = s.auto ? 'auto' : 'manual';
  $$('#sched-seg button').forEach((b) => b.classList.toggle('on', b.dataset.mode === SCHED));
  $('#sched-auto').hidden = SCHED !== 'auto';
  if (s.start_at) {
    const d2 = new Date(s.start_at * 1000);
    const local = new Date(d2.getTime() - d2.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
    $('#f-start').value = local;
    $('#f-window').value = Math.max(1, Math.round(((s.end_at || 0) - s.start_at) / 60) || 60);
  }
  const note = $('#stage-note');
  if (s.state === 'soon' && s.starts_in) {
    const m = Math.floor(s.starts_in / 60), sec = s.starts_in % 60;
    note.innerHTML = `⏳ مرحله به‌صورت خودکار در <b>${fmt(m)} دقیقه و ${fmt(sec)} ثانیه</b> باز می‌شود.`;
  } else if (s.state === 'open') {
    note.innerHTML = '✅ مرحله باز است — بازیکن‌ها می‌توانند بازی کنند.';
  } else {
    note.innerHTML = '🔒 مرحله بسته است.';
  }
}

async function saveStage() {
  const checkedGames = new Set($$('input[type="checkbox"]:checked', $('#f-games')).map((input) => input.value));
  const games = GAME_ORDER.filter((mode) => checkedGames.has(mode));
  if (!games.length) return toast('حداقل یک بازی برای مسابقه انتخاب کن', 'err');
  const body = {
    title: $('#f-title').value.trim(),
    stage: +$('#f-stage').value || 1,
    games,
    mode: games[0],
    lang: $('#f-lang').value,
    level: +$('#f-level').value,
    time: +$('#f-time').value,
    shields: +$('#f-shields').value,
    bonus: +$('#f-bonus').value,
    auto: SCHED === 'auto' ? 1 : 0,
  };
  if (SCHED === 'auto') {
    const v = $('#f-start').value;
    if (!v) return toast('تاریخ و ساعت شروع را وارد کن', 'err');
    body.start_at = Math.floor(new Date(v).getTime() / 1000);
    body.window_min = +$('#f-window').value || 60;
  }
  try {
    await api('/api/admin/active', body);
    toast('ذخیره شد', 'ok');
    loadStage();
    loadDash();
  } catch (e) { toast(e.message, 'err'); }
}

async function stageAction(act) {
  try {
    await api('/api/admin/' + act, {});
    toast(act === 'open' ? 'مرحله باز شد' : 'مرحله بسته شد', 'ok');
    loadStage();
    loadDash();
  } catch (e) { toast(e.message, 'err'); }
}

/* ============================================================
   بازیکن‌ها
   ============================================================ */
async function loadPlayers() {
  const q = $('#pl-search').value.trim();
  const params = new URLSearchParams({ page: String(PLAYER_PAGE), page_size: String(PAGE_SIZE) });
  if (q) params.set('search', q);
  const d = await api('/api/admin/players?' + params.toString())
    .catch((e) => { toast(e.message, 'err'); return null; });
  if (!d) return;
  const tb = $('#pl-table tbody');
  const pages = Math.max(1, Math.ceil((d.total || 0) / d.page_size));
  if (PLAYER_PAGE > pages) { PLAYER_PAGE = pages; return loadPlayers(); }
  $('#pl-pageinfo').textContent = `صفحهٔ ${fmt(PLAYER_PAGE)} از ${fmt(pages)} · ${fmt(d.total)} بازیکن`;
  $('#pl-prev').disabled = PLAYER_PAGE <= 1;
  $('#pl-next').disabled = PLAYER_PAGE >= pages;
  if (!d.players.length) { tb.innerHTML = `<tr><td colspan="8" class="hint" style="text-align:center;padding:20px">—</td></tr>`; return; }
  tb.innerHTML = d.players.map((p, i) => `
    <tr>
      <td class="num" data-label="#">${fmt((PLAYER_PAGE - 1) * PAGE_SIZE + i + 1)}</td>
      <td data-label="نام"><b>${esc(p.name)}</b>${p.blocked ? ' <span class="badge flag">مسدود</span>' : ''}</td>
      <td data-label="کاربری" style="direction:ltr;text-align:right;font-family:var(--f-code);font-size:.8rem">${esc(p.username) || '—'}</td>
      <td class="num" data-label="شماره دانشجویی">${esc(p.student_id) || '—'}</td>
      <td data-label="رشته">${esc(p.major) || '—'}</td>
      <td class="num" data-label="بازی‌ها">${fmt(p.plays)}</td>
      <td class="num" data-label="بهترین" style="color:var(--cyan)">${fmt(p.best)}</td>
      <td class="ops">
        ${p.blocked
          ? `<button class="btn ghost sm" data-pact="unblock" data-pid="${p.id}">آزاد</button>`
          : `<button class="btn ghost sm" data-pact="block" data-pid="${p.id}">مسدود</button>`}
        ${p.student_id ? `<button class="btn ghost sm" data-pact="release_sid" data-pid="${p.id}" title="اگر شماره اشتباه ثبت شده">آزادسازی شماره</button>` : ''}
        <button class="btn danger sm" data-pact="delete" data-pid="${p.id}">حذف</button>
      </td>
    </tr>`).join('');
}

/* ============================================================
   بازخوردهای کاربران
   ============================================================ */
async function loadFeedback() {
  const params = new URLSearchParams({ page: String(FEEDBACK_PAGE), page_size: String(PAGE_SIZE) });
  const status = $('#feedback-filter').value;
  if (status) params.set('status', status);
  const d = await api('/api/admin/feedback?' + params.toString()).catch((e) => { toast(e.message, 'err'); return null; });
  if (!d) return;
  const list = $('#feedback-list');
  const pages = Math.max(1, Math.ceil((d.total || 0) / d.page_size));
  if (FEEDBACK_PAGE > pages) { FEEDBACK_PAGE = pages; return loadFeedback(); }
  $('#feedback-pageinfo').textContent = `صفحهٔ ${fmt(FEEDBACK_PAGE)} از ${fmt(pages)} · ${fmt(d.total)} پیام`;
  $('#feedback-prev').disabled = FEEDBACK_PAGE <= 1;
  $('#feedback-next').disabled = FEEDBACK_PAGE >= pages;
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
  const d = await api(`/api/admin/results?page=${RESULT_PAGE}&page_size=${PAGE_SIZE}`).catch((e) => { toast(e.message, 'err'); return null; });
  if (!d) return;
  const tb = $('#res-table tbody');
  const pages = Math.max(1, Math.ceil((d.total || 0) / d.page_size));
  if (RESULT_PAGE > pages) { RESULT_PAGE = pages; return loadResults(); }
  $('#res-pageinfo').textContent = `صفحهٔ ${fmt(RESULT_PAGE)} از ${fmt(pages)} · ${fmt(d.total)} نتیجه`;
  $('#res-prev').disabled = RESULT_PAGE <= 1;
  $('#res-next').disabled = RESULT_PAGE >= pages;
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
      <td data-label="وضعیت">${Number(r.win) ? '<span class="badge ok">برد</span>' : '<span class="badge neutral">بدون برد</span>'}</td>
      <td class="num" data-label="زمان باقی‌مانده">${num(r.time_left, ' ثانیه')}</td>
      <td data-label="پرچم">${r.flag ? `<span class="badge flag" title="${esc(r.flag)}">⚠ تقلب</span>` : '<span class="badge ok">سالم</span>'}</td>
      <td class="ops"><button class="btn ghost sm" data-result-action="edit" data-result-id="${r.id}" data-result-score="${r.score}" data-result-win="${Number(r.win) ? 1 : 0}" data-result-name="${esc(r.name)}">ویرایش رتبه</button><button class="btn danger sm" data-result-action="delete" data-result-id="${r.id}">حذف</button></td>
    </tr>`).join('');
}

/* ============================================================
   تنظیمات
   ============================================================ */
async function loadSettings() {
  const d = await api('/api/admin/settings').catch(() => null);
  if (!d) return;
  const s = d.settings || {};
  $('#s-title').value = s.site_title || 'PLAY THE GAME';
  $('#s-sub').value = s.site_subtitle || '';
  $('#s-reg').checked = s.registration_open !== '0';
  let majors = [];
  try { majors = JSON.parse(s.majors || '[]'); } catch {}
  $('#s-majors').value = majors.join('\n');
}

async function saveSettings() {
  const body = {
    site_title: $('#s-title').value,
    site_subtitle: $('#s-sub').value,
    registration_open: $('#s-reg').checked ? '1' : '0',
    majors: $('#s-majors').value.split('\n').map((x) => x.trim()).filter(Boolean),
  };
  try { await api('/api/admin/settings', body); toast('تنظیمات ذخیره شد', 'ok'); }
  catch (e) { toast(e.message, 'err'); }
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
  $$('.tabs button').forEach((b) => { b.onclick = () => showTab(b.dataset.tab); });
  $$('#sched-seg button').forEach((b) => {
    b.onclick = () => {
      SCHED = b.dataset.mode;
      $$('#sched-seg button').forEach((x) => x.classList.toggle('on', x === b));
      $('#sched-auto').hidden = SCHED !== 'auto';
    };
  });
  $('#btn-save').onclick = saveStage;
  $('#btn-open').onclick = () => stageAction('open');
  $('#btn-close').onclick = () => { if (confirm('مرحله بسته شود؟')) stageAction('close'); };
  $('#btn-save-settings').onclick = saveSettings;
  $('#pw-form').onsubmit = changePw;
  $('#result-edit-cancel').onclick = () => $('#result-editor').close();
  $('#result-edit-form').onsubmit = async (event) => {
    event.preventDefault();
    const score = Number($('#result-edit-score').value);
    const win = Number($('#result-edit-win').value);
    if (!Number.isInteger(score) || score < 0 || score > 1_000_000 || ![0, 1].includes(win)) {
      return toast('امتیاز یا وضعیت نتیجه نامعتبر است', 'err');
    }
    const submit = $('button[type="submit"]', $('#result-edit-form'));
    submit.disabled = true;
    try {
      await api('/api/admin/result', { action: 'update', score_id: RESULT_EDIT_ID, score, win });
      $('#result-editor').close();
      toast('رتبه اصلاح شد', 'ok');
      await Promise.all([loadResults(), loadPlayers(), loadDash()]);
    } catch (err) { toast(err.message, 'err'); }
    finally { submit.disabled = false; }
  };
  $('#btn-clear-results').onclick = async () => {
    if (!confirm('همهٔ نتایج، رتبه‌ها و دورهای مرتبط پاک شوند؟ حساب‌های بازیکنان و تنظیمات سایت باقی می‌مانند.')) return;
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
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'ptg-results.csv';
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) { toast(e.message, 'err'); }
  };
  $('#btn-backup').onclick = async () => {
    try {
      const blob = await api('/api/admin/backup.sqlite3');
      const a = document.createElement('a');
      const d = new Date();
      const stamp = d.getFullYear() + String(d.getMonth() + 1).padStart(2, '0') + String(d.getDate()).padStart(2, '0');
      a.href = URL.createObjectURL(blob);
      a.download = `ptg-backup-${stamp}.sqlite3`;
      a.click();
      URL.revokeObjectURL(a.href);
      toast('بکاپ دانلود شد', 'ok');
    } catch (e) { toast(e.message, 'err'); }
  };
  let timer = 0;
  $('#pl-search').oninput = () => { clearTimeout(timer); PLAYER_PAGE = 1; timer = setTimeout(loadPlayers, 300); };
  $('#pl-prev').onclick = () => { if (PLAYER_PAGE > 1) { PLAYER_PAGE--; loadPlayers(); } };
  $('#pl-next').onclick = () => { PLAYER_PAGE++; loadPlayers(); };
  $('#feedback-filter').onchange = () => { FEEDBACK_PAGE = 1; loadFeedback(); };
  $('#feedback-prev').onclick = () => { if (FEEDBACK_PAGE > 1) { FEEDBACK_PAGE--; loadFeedback(); } };
  $('#feedback-next').onclick = () => { FEEDBACK_PAGE++; loadFeedback(); };
  $('#res-prev').onclick = () => { if (RESULT_PAGE > 1) { RESULT_PAGE--; loadResults(); } };
  $('#res-next').onclick = () => { RESULT_PAGE++; loadResults(); };
  adminRoot().addEventListener('click', async (e) => {
    const feedbackButton = e.target.closest('[data-feedback-action]');
    if (feedbackButton) {
      const feedbackId = Number(feedbackButton.dataset.feedbackId);
      const action = feedbackButton.dataset.feedbackAction;
      if (!Number.isInteger(feedbackId) || feedbackId < 1) return;
      if (action === 'delete' && !confirm('این پیام بازخورد برای همیشه حذف شود؟')) return;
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
        $('#result-edit-win').value = resultButton.dataset.resultWin === '1' ? '1' : '0';
        $('#result-editor').showModal();
        $('#result-edit-score').focus();
        return;
      }
      if (resultButton.dataset.resultAction !== 'delete' || !confirm('این نتیجه از رتبه‌بندی حذف شود؟ حساب بازیکن باقی می‌ماند و می‌تواند دوباره بازی کند.')) return;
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
    if (act === 'delete' && !confirm('این بازیکن و همهٔ نتایجش حذف شود؟')) return;
    if (act === 'release_sid' && !confirm('شمارهٔ دانشجویی آزاد شود تا بتواند دوباره ثبت‌نام کند؟')) return;
    try { await api('/api/admin/player', { player_id: pid, action: act }); toast('انجام شد', 'ok'); loadPlayers(); }
    catch (err) { toast(err.message, 'err'); }
  });
}

window.PTGAdminMount = async function () {
  if (!TOKEN) return logout();
  if (adminRoot().dataset.mounted === '1') return;
  adminRoot().dataset.mounted = '1';
  bind();
  try {
    OVERVIEW = await api('/api/admin/overview');
    $('#panel').hidden = false;
    showTab('stage');
  } catch (err) { toast(err.message, 'err'); }
};

})();
