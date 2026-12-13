/* ============================================================
   PTG ONLINE — لایهٔ اتصال بازی به سرور (PQ1)
   ────────────────────────────────────────────────────────────
   • هر کلیک را سرور تأیید می‌کند (کلاینت خطِ بعدی را نمی‌داند)
   • امتیاز سمت سرور حساب می‌شود
   • اگر شبکه قطع شود، بازی همچنان ادامه دارد ولی رکورد ثبت نمی‌شود
     و به کاربر گفته می‌شود (بدون ادعای بردِ قلابی)
   ============================================================ */
(() => {
  "use strict";

  const API = (location.protocol === "http:" || location.protocol === "https:") ? location.origin : "";

  const ON = {
    playerToken: sessionStorage.getItem("ptg.player") || "",
    playerName: sessionStorage.getItem("ptg.name") || "",
    studentId: sessionStorage.getItem("ptg.sid") || "",
    username: sessionStorage.getItem("ptg.un") || "",
    major: sessionStorage.getItem("ptg.major") || "",
    playerId: null,
    roundToken: "",
    roundId: null,
    fixed: 0,
    total: 0,
    mistakes: 0,
    seq: [],          // جای کلیک‌های درستِ تأییدشده (برای audit)
    startedAt: 0,
    online: !!API,
    lastError: "",
  };
  window.PTG_ON = ON;

  async function api(path, body, method = "POST") {
    if (!API) throw new Error("offline");
    const r = await fetch(API + path, {
      method,
      headers: { "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
      cache: "no-store",
    });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw Object.assign(new Error(data.error || "HTTP " + r.status), { status: r.status, data });
    return data;
  }

  /* ---------------- فرم ورود / ثبت‌نام (دو تب) ---------------- */
  const MAJORS = [
    "مهندسی کامپیوتر", "مهندسی نرم‌افزار", "مهندسی فناوری اطلاعات (IT)",
    "علوم کامپیوتر", "مهندسی برق", "مهندسی پزشکی", "ریاضیات و کاربردها",
    "آمار", "مهندسی مکانیک", "مهندسی عمران", "سایر رشته‌ها",
  ];

  const inputCss = "width:100%;padding:.72em .9em;border-radius:0;border:1px solid rgba(70,160,255,.34);background:rgba(2,9,26,.92);color:var(--txt);font-family:var(--f-body,inherit);font-size:15px;text-align:center;outline:none;transition:border-color .2s, box-shadow .2s;box-shadow:inset 0 0 0 1px rgba(34,211,255,.06)";
  const labelCss = "font-size:.8em;color:var(--muted);text-align:right;display:block;margin-top:8px";

  function loginSheet() {
    let el = document.getElementById("ov-login");
    if (el) return el;
    el = document.createElement("div");
    el.className = "overlay on";
    el.id = "ov-login";
    el.style.background = "radial-gradient(1200px 700px at 50% -4%, rgba(47,123,255,.42), transparent 62%), radial-gradient(900px 600px at 50% 108%, rgba(255,47,160,.16), transparent 66%), rgba(1,4,16,.94)";
    el.style.backdropFilter = "blur(10px)";
    el.style.zIndex = 200;
    el.innerHTML = `
      <div class="sheet center" style="max-width:560px;max-height:92vh;overflow:auto;background:linear-gradient(180deg,rgba(10,28,68,.98) 0%,rgba(4,12,34,.99) 100%);border:1px solid rgba(70,160,255,.4);box-shadow:0 40px 120px -20px #000,0 0 34px rgba(34,211,255,.18) inset,0 0 60px rgba(47,123,255,.18)">
        <div style="text-align:center;margin-bottom:4px">
          <div style="font-family:var(--f-display,inherit);font-size:1.5em;letter-spacing:.08em;color:#fff;
                      text-shadow:0 0 18px #b04cff,0 0 42px #6a2bff">PLAY THE GAME</div>
          <div style="color:var(--muted);font-size:.9em;margin-top:2px">انجمن علمی علوم کامپیوتر · دانشگاه ملایر</div>
        </div>
        <div style="display:flex;gap:8px;margin:14px 0 6px">
          <button class="btn small" id="tab-login" style="flex:1">ورود</button>
          <button class="btn small ghost" id="tab-signup" style="flex:1">ثبت‌نام</button>
        </div>

        <!-- ورود -->
        <form id="pane-login" style="display:grid">
          <label style="${labelCss}">نام کاربری</label>
          <input id="in-user" autocomplete="username" placeholder="نام کاربری" style="${inputCss}" dir="ltr">
          <label style="${labelCss}">رمز عبور</label>
          <input id="in-pass" type="password" autocomplete="current-password" placeholder="••••••••" style="${inputCss}" dir="ltr">
          <button class="btn" type="submit" style="width:100%;margin-top:14px">ورود و شروع</button>
        </form>

        <!-- ثبت‌نام -->
        <form id="pane-signup" style="display:none;grid-template-columns:1fr 1fr;gap:0 10px">
          <div><label style="${labelCss}">نام</label><input id="su-first" autocomplete="given-name" placeholder="نگار" style="${inputCss}"></div>
          <div><label style="${labelCss}">نام خانوادگی</label><input id="su-last" autocomplete="family-name" placeholder="احمدی" style="${inputCss}"></div>
          <div style="grid-column:1/-1"><label style="${labelCss}">نام کاربری (برای ورود بعدی)</label>
            <input id="su-user" autocomplete="username" placeholder="negar.a" dir="ltr" style="${inputCss}">
            <div style="font-size:.72em;color:var(--muted);text-align:right;margin-top:4px">۳ تا ۲۰ کاراکتر: حروف انگلیسی، عدد، نقطه، زیرخط</div></div>
          <div><label style="${labelCss}">شماره دانشجویی</label><input id="su-sid" inputmode="numeric" placeholder="۴۰۰۱۲۳۴۵" dir="ltr" style="${inputCss}"></div>
          <div><label style="${labelCss}">شماره تلفن</label><input id="su-phone" inputmode="tel" autocomplete="tel" placeholder="۰۹۱۲۳۴۵۶۷۸۹" dir="ltr" style="${inputCss}"></div>
          <div style="grid-column:1/-1"><label style="${labelCss}">رشتهٔ تحصیلی</label>
            <select id="su-major" style="${inputCss};appearance:none;text-align-last:center">
              <option value="">— انتخاب رشته —</option>
              ${MAJORS.map(m => `<option value="${m}">${m}</option>`).join("")}
            </select></div>
          <div style="grid-column:1/-1"><label style="${labelCss}">رمز عبور</label>
            <input id="su-pass" type="password" autocomplete="new-password" placeholder="حداقل ۸ کاراکتر" dir="ltr" style="${inputCss}">
            <div style="height:6px;border-radius:6px;background:rgba(34,211,255,.12);margin-top:6px;overflow:hidden">
              <div id="pw-bar" style="height:100%;width:0;background:linear-gradient(90deg,#ff3d7f,#b04cff,#30f0ff);transition:width .25s"></div>
            </div></div>
          <button class="btn" type="submit" style="grid-column:1/-1;width:100%;margin-top:14px">ساخت حساب و شروع بازی</button>
        </form>

        <div id="lg-err" style="color:#ff7a9a;font-size:.85em;min-height:1.4em;margin-top:10px;text-align:center"></div>
        <p style="font-size:.75em;color:var(--muted);margin:2px 0 0;text-align:center;line-height:1.8">
          بازی بدون حساب کاربری ممکن نیست — هر دور باید به نام صاحبش ثبت شود.
        </p>
      </div>`;
    document.body.appendChild(el);

    // Escape فرم را نمی‌بندد
    el.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.stopPropagation(); e.preventDefault(); } }, true);

    const tabLogin = el.querySelector("#tab-login");
    const tabSignup = el.querySelector("#tab-signup");
    const paneLogin = el.querySelector("#pane-login");
    const paneSignup = el.querySelector("#pane-signup");
    const errBox = el.querySelector("#lg-err");

    const showTab = (which) => {
      const isLogin = which === "login";
      paneLogin.style.display = isLogin ? "grid" : "none";
      paneSignup.style.display = isLogin ? "none" : "grid";
      tabLogin.classList.toggle("ghost", !isLogin);
      tabSignup.classList.toggle("ghost", isLogin);
      errBox.textContent = "";
    };
    tabLogin.onclick = () => showTab("login");
    tabSignup.onclick = () => showTab("signup");
    const lastUser = localStorage.getItem("ptg.lastUsername");
    if (lastUser) { el.querySelector("#in-user").value = lastUser; }

    // قدرت رمز
    const pw = el.querySelector("#su-pass");
    const bar = el.querySelector("#pw-bar");
    if (pw) pw.addEventListener("input", () => {
      const v = pw.value;
      let sc = 0;
      if (v.length >= 8) sc += 40;
      if (/[A-Za-z]/.test(v) && /\d/.test(v)) sc += 30;
      if (/[^A-Za-z0-9]/.test(v)) sc += 15;
      if (v.length >= 12) sc += 15;
      bar.style.width = Math.min(100, sc) + "%";
    });

    return el;
  }

  function fieldError(msg) { const e = document.getElementById("lg-err"); if (e) e.textContent = msg; }

  function collectSignup() {
    const g = (id) => (document.getElementById(id)?.value || "").trim();
    return {
      first_name: g("su-first"), last_name: g("su-last"), username: g("su-user"),
      student_id: g("su-sid"), phone: g("su-phone"), major: g("su-major"), password: g("su-pass"),
    };
  }

  function validateSignup(d) {
    if (d.first_name.length < 2) return "نام را کامل بنویس";
    if (d.last_name.length < 2) return "نام خانوادگی را کامل بنویس";
    if (!/^[A-Za-z0-9._]{3,20}$/.test(d.username)) return "نام کاربری: ۳ تا ۲۰ کاراکتر انگلیسی/عدد/نقطه/زیرخط";
    if (!/^[0-9۰-۹]{6,12}$/.test(d.student_id)) return "شماره دانشجویی ۶ تا ۱۲ رقم است";
    if (!/^(0?9[0-9۰-۹]{9})$/.test(d.phone.replace(/[\s-]/g, ""))) return "شماره تلفن باید با ۰۹ شروع شود و ۱۱ رقم باشد";
    if (!d.major) return "رشتهٔ تحصیلی را انتخاب کن";
    if (d.password.length < 8) return "رمز عبور حداقل ۸ کاراکتر باشد";
    if (/^\d+$/.test(d.password)) return "رمز عبور فقط عدد نباشد";
    return null;
  }

  function askLogin() {
    return new Promise((resolve) => {
      const el = loginSheet();
      const done = (d) => { el.remove(); resolve(d); };
      const fail = (e) => { fieldError(e.message || "ثبت نشد"); };

      el.querySelector("#pane-login").onsubmit = async (ev) => {
        ev.preventDefault();
        const username = el.querySelector("#in-user").value.trim();
        const password = el.querySelector("#in-pass").value;
        if (!username || !password) return fieldError("نام کاربری و رمز را بنویس");
        const btn = ev.target.querySelector('button[type="submit"]');
        btn.disabled = true; btn.textContent = "…";
        try {
          const d = await api("/api/login", { username, password });
          saveSession(d); done(d);
        } catch (e) { btn.disabled = false; btn.textContent = "ورود و شروع"; fail(e); }
      };

      el.querySelector("#pane-signup").onsubmit = async (ev) => {
        ev.preventDefault();
        const d = collectSignup();
        const err = validateSignup(d);
        if (err) return fieldError(err);
        const btn = ev.target.querySelector('button[type="submit"]');
        btn.disabled = true; btn.textContent = "در حال ساخت…";
        try {
          const res = await api("/api/register", d);
          saveSession(res); done(res);
        } catch (e) { btn.disabled = false; btn.textContent = "ساخت حساب و شروع بازی"; fail(e); }
      };
    });
  }

  function saveSession(d) {
    ON.playerToken = d.player_token;
    ON.playerName = d.name;
    ON.playerId = d.player_id;
    ON.username = d.username || "";
    ON.studentId = d.student_id || "";
    ON.major = d.major || "";
    ["player", "name", "sid", "un", "major"].forEach((k) => {});
    sessionStorage.setItem("ptg.player", d.player_token);
    sessionStorage.setItem("ptg.name", d.name);
    sessionStorage.setItem("ptg.sid", ON.studentId);
    sessionStorage.setItem("ptg.un", ON.username);
    sessionStorage.setItem("ptg.major", ON.major);
    localStorage.setItem("ptg.lastUsername", ON.username);   // فقط برای پرکردن فیلد ورود
    document.getElementById("ov-login")?.remove();
    // بعد از ورود/ثبت‌نام: کارت بازیکن و وضعیت مرحله فوراً به‌روز شود
    setTimeout(() => {
      window.PTGBuildPlayerCard && window.PTGBuildPlayerCard();
      window.PTGSyncStageState && window.PTGSyncStageState();
    }, 120);
  }

  async function ensurePlayer() {
    if (!API) throw new Error("بازی فقط آنلاین است");
    if (ON.playerToken && ON.playerName) return { ok: true, name: ON.playerName };
    const d = await askLogin();
    if (!d) throw new Error("بدون حساب کاربری");
    return d;
  }

  /* ---------------- شروع دور ---------------- */
  async function beginRound() {
    if (!API) throw new Error("بازی فقط روی سرور در دسترس است");
    await ensurePlayer();          // تا ورود/ثبت‌نام کامل نشود، دوری شروع نمی‌شود
    // ⛔ هیچ تنظیمی از کلاینت نمی‌رود؛ سرور تصمیم می‌گیرد کدام بازی/زبان/سطح
    const d = await api("/api/begin-round", { player_token: ON.playerToken });
    ON.roundToken = d.round_token;
    ON.roundId = d.round_id;
    ON.total = d.line_count;
    ON.fixed = 0;
    ON.mistakes = 0;
    ON.seq = [];
    ON.startedAt = Date.now();
    return d;   // { lines (shuffled), output, seconds, shields, line_count, ... }
  }

  /* ---------------- هر کلیک ---------------- */
  async function click(index) {
    if (!API || !ON.roundToken) return null;
    try {
      const d = await api("/api/click", { round_token: ON.roundToken, index });
      if (d.correct) {
        ON.fixed = d.fixed;
        ON.seq.push(index);
      } else {
        ON.mistakes = d.mistakes || ON.mistakes + 1;
        ON.fixed = 0;                       // خطا = از نو (طبق قواعد بازی)
      }
      return d;                             // { correct, fixed, total, done, mistakes }
    } catch (e) {
      ON.lastError = String(e.message || e);
      return { correct: null, error: ON.lastError };
    }
  }

  /* ---------------- پایان دور ---------------- */
  async function finish({ secondsLeft, clientScore }) {
    if (!API || !ON.roundToken) return null;
    try {
      const d = await api("/api/finish-round", {
        round_token: ON.roundToken,
        seq: ON.seq.length === ON.total ? ON.seq : [],   // فقط اگر کامل بود
        seconds_left: Math.max(0, Math.round(secondsLeft)),
        client_score: clientScore,
        duration_ms: Date.now() - ON.startedAt,
      });
      return d;   // { ok, win, score, correct_lines, total_lines }
    } catch (e) {
      ON.lastError = String(e.message || e);
      return { ok: false, error: ON.lastError };
    }
  }

  async function leaderboard() {
    if (!API) return null;
    try { return await api("/api/scores", null, "GET"); } catch { return null; }
  }

  /* ---------------- جدول: همیشه از سرور ---------------- */
  function fixBoardChrome() {
    const sub = document.querySelector("#scr-board .sub");
    if (sub && !sub.dataset.fixed) {
      sub.textContent = "جدول زنده — همهٔ نتایج روی سرور ثبت می‌شود";
      sub.dataset.fixed = "1";
    }
    const clear = document.getElementById("btn-clear-board");
    if (clear) clear.style.display = "none";     // پاک‌کردن جدول فقط با توکن ادمین
  }

  async function refreshBoard() {
    fixBoardChrome();
    const tbody = document.querySelector("#board-table tbody");
    if (!tbody) return;
    const list = await leaderboard();
    if (!list) return;
    tbody.innerHTML = "";
    const empty = document.getElementById("board-empty");
    if (empty) empty.style.display = list.length ? "none" : "block";
    if (window.S) S.boardCache = list.slice(0, 60);
    const esc = (v) => String(v ?? "").replace(/[<>]/g, "");
    list.slice(0, 60).forEach((r, i) => {
      const medal = i === 0 ? "🥇" : i === 1 ? "🥈" : i === 2 ? "🥉" : String(i + 1);
      const tr = document.createElement("tr");
      tr.innerHTML =
        `<td data-label="">${medal}</td>` +
        `<td><b>${esc(r.name)}</b>${r.major ? `<div style="font-size:.72em;color:var(--muted)">${esc(r.major)}</div>` : ""}</td>` +
        `<td data-label="زبان">${esc(r.lang)}</td>` +
        `<td data-label="سطح">${esc(r.level)}</td>` +
        `<td data-label="خط‌ها" class="num">${esc(r.lines)}</td>` +
        `<td data-label="امتیاز" class="num"><b>${esc(r.score)}</b></td>` +
        `<td data-label="زمان" class="num">${esc(r.timeLeft ?? "-")}s</td>` +
        `<td data-label="وضعیت">${r.win ? "برنده ✓" : "تلاش"}</td>`;
      tbody.appendChild(tr);
    });
  }
  window.PTGRefreshBoard = refreshBoard;

  /* ---------------- صفحهٔ ورود = نخستین صفحه ---------------- */
  let _activeCache = null;

  async function fetchActive() {
    try {
      const r = await fetch((API || "") + "/api/active", { cache: "no-store" });
      _activeCache = await r.json();
      if (_activeCache && _activeCache.now) {
        _serverSkew = _activeCache.now - Math.floor(Date.now() / 1000);
      }
      return _activeCache;
    } catch { return null; }
  }

  function paintActiveCard() {
    const a = _activeCache;
    if (!a) return;
    const set = (id, v) => { const el = document.getElementById(id); if (el && v != null) el.textContent = v; };
    set("act-stage", a.title || ("مرحلهٔ " + a.stage));
    set("act-mode", a.mode_name || "—");
    set("act-lang", ({ js: "JavaScript", py: "Python", cpp: "C++", java: "Java" })[a.lang] || a.lang || "—");
    set("act-level", ({ 1: "آسان", 2: "متوسط", 3: "سخت" })[a.level] || a.level || "—");
    set("act-lines", a.lines || "—");
    set("act-time", a.time != null ? a.time + " ثانیه" : "—");

    const btn = document.getElementById("btn-play-now");
    const openEl = document.getElementById("act-open");
    const cd = document.getElementById("act-countdown");

    if (a.state === "soon" && a.starts_in > 0) {
      if (openEl) { openEl.textContent = "به‌زودی باز می‌شود"; openEl.style.color = "#30f0ff"; }
      if (btn) { btn.disabled = true; btn.textContent = "منتظر شروع باش ⏳"; }
      if (cd) { cd.hidden = false; startCountdown(cd, a.now + a.starts_in); }
    } else if (a.open) {
      if (openEl) { openEl.textContent = "باز است ✓"; openEl.style.color = "#30f0ff"; }
      if (btn) { btn.disabled = false; btn.textContent = "شروع بازی امروز"; }
      if (cd) cd.hidden = true;
    } else {
      if (openEl) { openEl.textContent = "بسته است ✗"; openEl.style.color = "#ff7a9a"; }
      if (btn) { btn.disabled = true; btn.textContent = "این مرحله بسته است"; }
      if (cd) cd.hidden = true;
    }
    syncStageState();
  }

  /* آیا این بازیکن مرحلهٔ فعلی را بازی کرده؟ (هر مرحله یک‌بار) */
  async function syncStageState() {
    if (!ON.playerToken) return;
    try {
      const r = await fetch(`${API}/api/my-stage?player_token=${encodeURIComponent(ON.playerToken)}`, { cache: "no-store" });
      const d = await r.json();
      const btn = document.getElementById("btn-play-now");
      const chip = document.getElementById("act-played");
      if (d && d.ok && d.played) {
        if (btn) { btn.disabled = true; btn.textContent = "نتیجهٔ این مرحله ثبت شد ✓"; }
        if (chip) {
          chip.hidden = false;
          chip.textContent = "امتیاز تو: " + d.score + (d.win ? " · برنده 🏆" : "");
        }
      } else if (d && d.ok && btn && _activeCache && _activeCache.open) {
        btn.disabled = false;
        btn.textContent = "شروع بازی امروز";
        if (chip) chip.hidden = true;
      }
    } catch { /* آفلاین — کاری نکن */ }
  }
  window.PTGSyncStageState = syncStageState;

  /* شمارش معکوس مرحله — همه‌چیز از time سرور، نه ساعت مرورگر */
  let _cdTimer = 0;
  function startCountdown(el, targetUnix) {
    clearInterval(_cdTimer);
    const paint = () => {
      const left = Math.max(0, targetUnix - Math.floor(Date.now() / 1000) - (_serverSkew || 0));
      if (left <= 0) { clearInterval(_cdTimer); el.textContent = "الان باز می‌شود…"; return; }
      const d = Math.floor(left / 86400), h = Math.floor((left % 86400) / 3600);
      const m = Math.floor((left % 3600) / 60), sec = left % 60;
      const fa = (n) => String(n).replace(/\d/g, (x) => "۰۱۲۳۴۵۶۷۸۹"[x]);
      el.textContent = (d ? `${fa(d)} روز و ` : "") +
        `${fa(h).padStart(2, "۰")}:${fa(m).padStart(2, "۰")}:${fa(sec).padStart(2, "۰")} تا شروع`;
    };
    paint();
    _cdTimer = setInterval(paint, 1000);
  }
  let _serverSkew = 0;

  function buildTodayCard() {
    const setup = document.getElementById("scr-setup");
    if (!setup || document.getElementById("today-card")) return;
    const card = document.createElement("div");
    card.id = "today-card";
    card.className = "card";
    card.style.cssText = "margin:14px 0;padding:18px;text-align:center";
    card.innerHTML = `
      <div style="font-size:.8em;color:var(--muted);letter-spacing:.14em">بازی امروز مسابقه</div>
      <div id="act-stage" style="font-family:var(--f-title);font-size:1.6em;margin:4px 0 10px">مرحلهٔ ۱</div>
      <div style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap;font-size:.9em;color:var(--muted)">
        <span>🎮 <b id="act-mode" style="color:#fff">—</b></span>
        <span>💻 <b id="act-lang" style="color:#fff">—</b></span>
        <span>📊 <b id="act-level" style="color:#fff">—</b></span>
        <span>⏱ <b id="act-time" style="color:#fff">—</b></span>
        <span id="act-open" style="color:#22d3ff">—</span>
      </div>
      <div id="act-countdown" hidden style="margin-top:10px;font-family:var(--f-code);font-size:1.05em;
           color:#22d3ff;letter-spacing:.06em;direction:rtl"></div>
      <div id="act-played" hidden style="margin-top:10px;display:inline-block;padding:.4em 1em;
           border:1px solid rgba(255,198,61,.5);background:rgba(255,198,61,.1);color:#ffd76a;
           font-size:.9em"></div>
      <p style="color:var(--muted);font-size:.85em;margin:10px 0 0">
        همهٔ شرکت‌کننده‌ها همین بازی را با همین تنظیمات بازی می‌کنند — رقابت عادلانه.
      </p>
      <button class="btn" id="btn-play-now" style="margin-top:14px;min-width:240px">
        شروع بازی امروز
      </button>`;
    const grid = setup.querySelector(".grid2") || setup;
    grid.parentNode.insertBefore(card, grid);
    document.getElementById("btn-play-now").onclick = () => startTodayRound();
  }


  /* ------------------------------------------------------------------
     بلوک‌های پوستر: عنوان بزرگ، تخصص‌ها، زمان برگزاری، مزایا
     ------------------------------------------------------------------ */
  const TOPICS = [
    { ico: "&lt;/&gt;", t1: "برنامه‌نویسی", t2: "و کدنویسی" },
    { ico: "⌘",  t1: "الگوریتم‌ها", t2: "و ساختار داده" },
    { ico: "8",  t1: "نظریهٔ گراف", t2: "و مسیریابی" },
    { ico: "▤",  t1: "معماری کامپیوتر", t2: "و سیستم‌عامل" },
    { ico: "∑",  t1: "ریاضیات گسسته", t2: "و منطق" },
  ];

  function buildPosterBlocks() {
    const setup = document.getElementById("scr-setup");
    if (!setup || document.getElementById("ptg-poster-hero")) return;
    const hdr = setup.querySelector(".hdr");

    /* ۱) تیتر پوستر — جایگزین لوگوی کوچک */
    const hero = document.createElement("div");
    hero.id = "ptg-poster-hero";
    hero.className = "poster-hero";
    hero.innerHTML = `
      <div class="ph-tag">انجمن علمی علوم کامپیوتر · دانشگاه ملایر</div>
      <h1 class="ph-title">PLAY<br>THE GAME</h1>
      <div class="ph-ribbon">>>>&nbsp; بازی رو شروع کن، رقابت رو ببر! &nbsp;<<<</div>
      <div class="ph-sub">چالش هفتگی علوم کامپیوتر</div>`;
    // لوگوی قدیمی حذف، اما نوار دکمه‌ها (قوانین/جدول/تمام‌صفحه) با همان شناسه‌ها می‌ماند
    if (hdr) {
      const logo = hdr.querySelector(".logo");
      if (logo) logo.style.display = "none";
      hdr.classList.add("ptg-hdr-strip");
      hero.after(hdr);
    }
    setup.insertBefore(hero, setup.firstChild);

    /* ۲) ردیف تخصص‌ها */
    const topics = document.createElement("div");
    topics.className = "poster-topics";
    topics.innerHTML = TOPICS.map((x) => `
      <div class="pt-item"><span class="pt-ico">${x.ico}</span>
        <b>${x.t1}</b><small>${x.t2}</small></div>`).join("");
    hero.after(topics);

    /* ۳) پنل راهنمای سریع — ساده و خوانا (بازطراحی) */
    const guide = document.createElement("section");
    guide.className = "ptg-guide";
    guide.innerHTML = `
      <div class="pg-head">
        <b>چطور شرکت کنم؟</b>
        <span>سه قدم تا اولین امتیاز</span>
      </div>
      <div class="pg-steps">
        <div class="pg-step">
          <span class="pg-n">۱</span>
          <div><b>عضو کانال شو</b><small>تلگرام: @UMCS_SA</small></div>
        </div>
        <div class="pg-step">
          <span class="pg-n">۲</span>
          <div><b>لینک را بگیر</b><small>هر سه‌شنبه، در کانال</small></div>
        </div>
        <div class="pg-step">
          <span class="pg-n">۳</span>
          <div><b>وارد شو و بازی کن</b><small>همین‌جا، با همین مرورگر</small></div>
        </div>
      </div>
      <div class="pg-meta">
        <span>⏱ هر سه‌شنبه</span>
        <span>🏅 امتیاز و رتبه سمت سرور</span>
        <span>🔒 هر مرحله یک‌بار</span>
        <a href="https://t.me/UMCS_SA" target="_blank" rel="noopener">✈️ پشتیبانی: @UMCS_SA</a>
      </div>`;
    const todayCard = document.getElementById("today-card");
    if (todayCard) todayCard.after(guide);
    else setup.appendChild(guide);

    /* ۵) فوتر پوستر */
    const foot = document.createElement("div");
    foot.className = "poster-foot";
    foot.innerHTML = `
      <span class="pf-l">انجمن علمی علوم کامپیوتر · دانشگاه ملایر</span>
      <span class="pf-r">PLAY THE GAME · <a href="https://t.me/UMCS_SA" target="_blank" rel="noopener">@UMCS_SA</a></span>`;
    setup.appendChild(foot);
  }

  function hideFreeChoices() {
    // انتخاب آزاد بازی/زبان/سطح حذف می‌شود — رقابت عادلانه
    const setup = document.getElementById("scr-setup");
    if (!setup) return;
    ["#modes", "#lang-details", "#btn-help", "#scr-setup .grid2"].forEach((sel) => {
      const el = setup.querySelector(sel);
      if (el) el.style.display = "none";
    });
    const start = document.getElementById("btn-start");
    if (start) start.style.display = "none";
  }

  function showLoginFirst() {
    // اگر نشستی هست، مستقیم بازی؛ وگرنه فرم ورود روی صفحهٔ اول
    if (ON.playerToken && ON.playerName) return;
    show("scr-setup");
    askLogin().then(async (d) => {
      if (!d) return;
      await fetchActive();
      paintActiveCard();
      // بعد از ورود، تنها کاری که می‌شود: زدن «شروع بازی امروز»
      const btn = document.getElementById("btn-play-now");
      if (btn) btn.onclick = () => startTodayRound();
    });
  }

  async function startTodayRound() {
    if (!_activeCache) await fetchActive();
    if (!_activeCache) return toast("سرور در دسترس نیست", 2600);
    if (!_activeCache.open) {
      return toast(_activeCache.state === "soon"
        ? "این مرحله هنوز باز نشده — شمارش معکوس را ببین"
        : "این مرحله بسته است", 2600);
    }
    if (typeof window.newRound === "function") window.newRound(false);
  }
  window.PTGStartToday = startTodayRound;

  /* ---------------- اتصال به موتور بازی (بدون دست‌زدن به منطق UI) ---------------- */
  /* بازی پایه توابع را با نام سراسری می‌شناسد: newRound / pick / win / endRound */
  function bindEngine() {
    if (typeof window.newRound !== "function") return false;
    const engineNewRound = window.newRound;
    const enginePick = window.pick;
    const engineWin = window.win;
    const engineEnd = window.endRound;

    // ⛔ بازیکن نباید ریاضی/درست‌بودن را از داده‌ی محلی حدس بزند؛ پس شروعِ دور هم از سرور می‌آید
    window.newRound = async function (keepSameVolunteer) {
      try {
        const round = await PTG_API.beginRound();
        if (!round) { toast("سرور در دسترس نیست؛ بازی بدون ثبت‌نام اجرا نمی‌شود", 2600); return; }

        // داده‌ی خودمان را روی موتور بنشان
        S.mode = round.mode || "sort";
        S.lang = round.lang || "js";
        S.level = round.level || 2;
        S.item = { title: round.title, output: round.output, code: round.lines.join("\n") };
        // خط‌ها به ترتیب نمایش؛ S.perm[pos]=pos یعنی تخته همان ترتیب سرور را نشان می‌دهد
        S.lines = round.lines.slice();
        S.perm = round.lines.map((_, i) => i);
        S.order = {};
        S.fixed = 0; S.combo = 0; S.score = 0; S.guesses = 0;
        S.timeLeft = round.seconds; S.timeMax = round.seconds;
        S.shields = round.shields; S.bonus = round.bonus;
        S.roundKey++;
        S.roundStartedAt = Date.now();
        // 🎯 رندر واقعی تخته — بدون این، صفحه خالی می‌ماند
        try { renderBoard(); updateHud(); } catch (e) { console.error("render failed", e); }

        // آماده‌سازی UI مطابق همان حالت
        stopFlash();
        $("ready-lang").textContent = LANGS[S.lang].name;
        $("ready-level").textContent = LEVELS[S.level].name;
        $("ready-count").textContent = round.line_count;
        $("ready-mode").textContent = MODES[S.mode].icon + " " + MODES[S.mode].name;
        const outBlock = $("ready-output-block");
        outBlock.style.display = (S.mode === "predict" || S.mode === "graph") ? "none" : "";
        $("ready-output").textContent = round.output || "(بدون خروجی)";
        $("ready-mode-hint").textContent = "هر کلیک را سرور تأیید می‌کند؛ داوطلب خط بعدی را می‌گوید.";
        applyModeLayout();
        show("scr-game");
        ov("ov-ready", true); ov("ov-win", false); ov("ov-lose", false);
        $("lose-code").style.display = "none"; ov("ov-output", false);
        S.running = false; S.paused = false;
        requestAnimationFrame(fitBoard);
      } catch (e) {
        if (e && e.data && e.data.already_played) {
          toast("این مرحله را قبلاً بازی کرده‌ای — نتیجه‌ات ثبت شده است", 3400);
          syncStageState();
          show("scr-setup");
          return;
        }
        toast("برای بازی باید ثبت‌نام کنی: " + (e.message || e), 3200);
        show("scr-setup");
      }
    };

    // ⛔ کلاینت نباید «خطِ بعدی درست» را بداند؛ پس با هر کلیک از سرور می‌پرسیم
    window.pick = async function (pos) {
      if (!API || !ON.roundToken) { toast("دور آنلاین نیست — از «شروع» دوباره وارد شو", 2400); return; }
      const res = await PTG_API.click(pos);
      if (!res) return;
      if (res.error) { toast("ارتباط با سرور قطع شد — نتیجه ثبت نمی‌شود", 2200); return; }
      if (res.correct) {
        S.fixed = res.fixed;
        S.combo = (S.combo || 0) + 1;
        S.timeLeft = Math.min(S.timeMax, S.timeLeft + (S.bonus || 2));
        S.score += 100 + (S.combo - 1) * 20;
        beep(720 + S.fixed * 28, 0.07, "sine", 0.13);
        renderBoard(); updateHud(); scheduleHint && scheduleHint();
        if (S.fixed === S.lines.length) return win();
      } else {
        beep(180, 0.28, "sawtooth", 0.2);
        if (S.shields > 0) {
          S.shields--; S.combo = 0; S.score = Math.floor(S.score / 2);
          toast("یک شیلد سوخت — خط‌ها دوباره به‌هم ریختند!", 2200);
          S.timeLeft = S.timeMax; resetBoard(); scheduleHint && scheduleHint();
        } else {
          S.combo = 0; endRound("mistake");
        }
      }
    };

    window.win = async function () {
      const res = await PTG_API.finish({ secondsLeft: S.timeLeft, clientScore: S.score });
      if (!res || !res.ok) {
        toast("برد ثبت نشد — اتصال سرور را بررسی کن", 2600);
        return;
      }
      // نمایش نتیجه‌ی معتبرِ سرور
      stopTimers(); stopFlash();
      const title = document.getElementById("win-title");
      const sub = document.getElementById("win-sub");
      if (res.win && window.PTGCelebrate) window.PTGCelebrate();
      if (title) title.textContent = res.win ? "🎉 مرتب شد!" : "پایان دور";
      if (sub) sub.textContent =
        `${ON.playerName}${ON.studentId ? " · " + ON.studentId : ""} — امتیاز سرور: ${res.score} · خط‌های درست: ${res.correct_lines}/${res.total_lines}`;
      // کدِ کامل + خروجی — همان چیزی که سالن انتظار داشت
      const wrap = document.getElementById("win-code-wrap");
      const pre = document.getElementById("win-code");
      const lbl = document.getElementById("acc-output-label");
      const out = document.getElementById("win-output");
      if (wrap && pre) {
        wrap.style.display = "";
        pre.innerHTML = "";
        // ترتیب حل‌شده = همان ترتیبی که داوطلب کلیک کرد (سرور تأییدش کرده)
        const seq = Array.isArray(ON.seq) ? ON.seq : [];
        const solved = seq.length
          ? seq.map((i) => S.lines[i]).filter((x) => x !== undefined)
          : (S.lines || []);
        solved.forEach((l, i) => {
          const esc = String(l).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
          pre.innerHTML += `<span class="n">${i + 1}</span><span class="t">${esc}</span>\n`;
        });
      }
      if (lbl) lbl.style.display = "";
      if (out) out.textContent = (S.item && S.item.output) || "";
      ov("ov-win", true);
    };

    return true;
  }

  // نگهبان: دکمهٔ شروع و کلید Space بدون ثبت‌نام کاری نمی‌کنند
  function animateScreens() {
    const style = document.createElement("style");
    style.textContent = `
      @keyframes screenIn { from { opacity:0; transform: translateY(12px) scale(.995); } to { opacity:1; transform:none; } }
      .screen.on { animation: screenIn .38s cubic-bezier(.2,.8,.2,1) both; }
    `;
    document.head.appendChild(style);
  }

  function guardBoard() {
    document.addEventListener("click", (e) => {
      const b = e.target.closest && e.target.closest('[id*="board"]');
      if (!b) return;
      setTimeout(refreshBoard, 60);
    }, true);
  }

  function guardStart() {
    document.addEventListener("click", (e) => {
      const b = e.target.closest && e.target.closest("#btn-start, #btn-go");
      if (!b) return;
      // «شروع» وسط دورِ فعال → دست نزن (فقط overlay را می‌بندد و تایمر را روشن می‌کند)
      if (b.id === "btn-go" && ON.roundToken) return;
      e.preventDefault(); e.stopPropagation();
      if (!ON.online) return toast("بازی فقط آنلاین و با ثبت‌نام ممکن است", 2600);
      // مسیر واحد: newRound خودش ورود/ثبت‌نام را می‌پرسد و دور تازه می‌سازد
      if (typeof window.newRound === "function") window.newRound(false);
    }, true);
    document.addEventListener("keydown", (e) => {
      if (e.key !== " " && e.code !== "Space") return;
      const tag = (e.target.tagName || "").toLowerCase();
      if (tag === "input" || tag === "textarea") return;
      if (!ON.playerToken) { e.preventDefault(); e.stopPropagation(); }
    }, true);
  }

  function boot2() {
    animateScreens();
    guardStart(); guardBoard();
    buildTodayCard();
    buildPosterBlocks();
    hideFreeChoices();
    fetchActive().then(paintActiveCard);
    // تازه‌سازی خودکار: وقتی مرحله زمان‌بندی‌شده باز شد، بدون رفرش دیده شود
    setInterval(() => {
      if (document.hidden) return;
      fetchActive().then((a) => { if (a) paintActiveCard(); });
    }, 20000);
    showLoginFirst();
  }
  if (!bindEngine()) {
    document.addEventListener("DOMContentLoaded", () => { bindEngine(); boot2(); });
  } else {
    boot2();
  }

  window.PTG_API = { ensurePlayer, beginRound, click, finish, leaderboard, ON };
})();

/* ============================================================
   دکمهٔ «بازگشت به خانه» در جدول افتخار (نسخهٔ پوستری)
   ============================================================ */
(function () {
  function addHomeBtn() {
    const foot = document.querySelector("#scr-board .hdr .foot");
    if (!foot || document.getElementById("btn-back-home")) return;
    const b = document.createElement("button");
    b.className = "btn small";
    b.id = "btn-back-home";
    b.textContent = "▸ خانه";
    b.onclick = () => {
      // صفحهٔ خانه همان «scr-setup» است (همان نمای پوستری)
      const setup = document.getElementById("scr-setup");
      const board = document.getElementById("scr-board");
      const game = document.getElementById("scr-game");
      [setup, board, game].forEach((s) => s && s.classList.remove("on"));
      if (setup) setup.classList.add("on");
      window.scrollTo({ top: 0, behavior: "smooth" });
    };
    foot.prepend(b);
  }
  if (document.readyState !== "loading") setTimeout(addHomeBtn, 400);
  else document.addEventListener("DOMContentLoaded", () => setTimeout(addHomeBtn, 400));
  window.addEventListener("load", () => setTimeout(addHomeBtn, 600));
})();

/* ============================================================
   پروفایل کاربر (v9) — حساب داریم، دیگر اسم نمی‌پرسیم
   ============================================================ */
(function () {
  "use strict";

  const API = (location.protocol === "http:" || location.protocol === "https:") ? location.origin : "";
  const ON = window.PTG_ON || {};
  const S = window.S;

  /* ---------- ۱) حذف پرسیدن نام بعد از بازی ---------- */
  // در نسخهٔ آنلاین، «صفحهٔ ثبت نام» فقط برای ناشناس‌هاست؛ کاربر لاگین‌کرده اسمش را دارد.
  const nativeAskName = (typeof window.askNameThen === "function") ? window.askNameThen : null;
  if (nativeAskName) {
    window.askNameThen = function (cb) {
      const name = (ON.playerName || "").trim();
      if (name) { cb(name); return; }          // حساب داریم → اسم نمی‌پرسیم
      nativeAskName(cb);                        // ناشناس → همان فرم قبلی
    };
  }
  // بعضی جاها تابع محلی صدا زده می‌شود (bind مستقیم) — دکمه‌ها را هم خنثی می‌کنیم
  ["btn-next-vol", "btn-to-board", "btn-lose-next", "btn-lose-board"].forEach((id) => {
    const b = document.getElementById(id);
    if (!b) return;
    b.addEventListener("click", (e) => {
      // اگر overlay اسم باز شد و حساب داریم → ببندش و همون رفتار اصلی را ادامه بده
      setTimeout(() => {
        const ov = document.getElementById("ov-name");
        if (ov && ov.classList.contains("on") && ON.playerName) {
          const inp = document.getElementById("name-input");
          if (inp) inp.value = ON.playerName;
          const ok = document.getElementById("btn-name-ok");
          if (ok) ok.click();
        }
      }, 30);
    }, true);
  });

  /* ---------- ۲) دکمهٔ «پروفایل» در هدر ---------- */
  function me() { return { name: ON.playerName || "", username: ON.username || "", major: ON.major || "" }; }

  function addProfileButton() {
    const strip = document.querySelector(".ptg-hdr-strip .foot");
    if (!strip || document.getElementById("btn-profile")) return;
    const b = document.createElement("button");
    b.className = "btn small";
    b.id = "btn-profile";
    b.textContent = "👤 پروفایل";
    b.onclick = openProfile;
    strip.prepend(b);
  }

  /* ---------- ۳) مودال پروفایل ---------- */
  const BADGE_ICONS = { gold: "🥇", silver: "🥈", bronze: "🥉" };

  function badgeOf(row) {
    if (!row || !row.plays) return { key: "none", label: "هنوز بازی نکرده", icon: "◌" };
    if (row.wins >= 3) return { key: "gold", label: `${row.wins} برد — استاد این موضوع`, icon: "🥇" };
    if (row.wins >= 1) return { key: "bronze", label: `${row.wins} برد`, icon: "🥉" };
    return { key: "none", label: `${row.plays} بازی بدون برد`, icon: "◌" };
  }

  function esc(v) {
    return String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function shell(html) {
    let el = document.getElementById("ov-profile");
    if (el) el.remove();
    el = document.createElement("div");
    el.className = "overlay on";
    el.id = "ov-profile";
    el.style.zIndex = 210;
    el.innerHTML = `<div class="sheet center pf-sheet">${html}</div>`;
    document.body.appendChild(el);
    el.addEventListener("click", (e) => { if (e.target === el) el.remove(); });
    document.addEventListener("keydown", function esc2(e) {
      if (e.key === "Escape") { el.remove(); document.removeEventListener("keydown", esc2); }
    });
    return el;
  }

  async function openProfile() {
    if (!ON.playerToken) {
      if (typeof window.PTG_API?.ensurePlayer === "function") {
        try { await window.PTG_API.ensurePlayer(); } catch { return; }
      }
      if (!ON.playerToken) return;
    }
    const el = shell(`
      <div class="pf-head">
        <div class="pf-av" id="pf-av">…</div>
        <div class="pf-id">
          <b id="pf-name">…</b>
          <span id="pf-un">…</span>
        </div>
        <button class="btn ghost small pf-x" id="pf-close">✕</button>
      </div>
      <div class="pf-stats" id="pf-stats"></div>
      <div class="pf-badges-wrap">
        <div class="pf-h">🏅 نشان‌های من</div>
        <div class="pf-badges" id="pf-badges"><span class="pf-muted">در حال بارگذاری…</span></div>
      </div>
      <details class="pf-edit" id="pf-edit">
        <summary>✎ ویرایش پروفایل</summary>
        <form id="pf-form" style="display:grid;gap:8px;margin-top:10px">
          <div class="pf-2col">
            <label>نام<input id="pf-first"></label>
            <label>نام خانوادگی<input id="pf-last"></label>
          </div>
          <label>شماره تلفن<input id="pf-phone" inputmode="tel" dir="ltr"></label>
          <label>رشتهٔ تحصیلی
            <select id="pf-major">
              <option value="">— انتخاب —</option>
            </select>
          </label>
          <label>دربارهٔ من <small style="color:var(--muted);font-weight:400">(اختیاری — حداکثر ۱۶۰ نویسه)</small>
            <textarea id="pf-bio" rows="2" maxlength="160" placeholder="مثلاً: دانشجوی ترم ۴، عاشق الگوریتم و مسابقه"></textarea>
          </label>
          <label>آواتار<div class="pf-avrow" id="pf-avrow"></div></label>
          <div class="row" style="margin:6px 0 0"><button class="btn" type="submit" id="pf-save">ذخیرهٔ پروفایل</button></div>
          <div class="pf-msg" id="pf-msg"></div>
        </form>
      </details>
      <details class="pf-edit">
        <summary>🔒 تغییر رمز عبور</summary>
        <form id="pf-pw" style="display:grid;gap:8px;margin-top:10px">
          <label>رمز فعلی<input id="pf-cur" type="password" autocomplete="current-password" dir="ltr"></label>
          <label>رمز جدید<input id="pf-new" type="password" autocomplete="new-password" dir="ltr"></label>
          <div class="row" style="margin:6px 0 0"><button class="btn" type="submit" id="pf-pw-save">تغییر رمز</button></div>
          <div class="pf-msg" id="pf-pw-msg"></div>
        </form>
      </details>
      <div class="row" style="margin-top:12px"><button class="btn ghost" id="pf-logout">خروج از حساب</button></div>
    `);

    el.querySelector("#pf-close").onclick = () => el.remove();

    const d = await (async () => {
      try { return await fetch(`${API}/api/profile?player_token=${encodeURIComponent(ON.playerToken)}`).then(r => r.json()); }
      catch { return { ok: false }; }
    })();
    if (!d || !d.ok) {
      el.querySelector("#pf-name").textContent = me().name || "—";
      el.querySelector("#pf-badges").innerHTML = `<span class="pf-muted">پروفایل در دسترس نیست — اتصال سرور را بررسی کن.</span>`;
      return;
    }

    const initial = (d.first_name || d.name || "؟").trim().slice(0, 2);
    const av = el.querySelector("#pf-av");
    if (d.avatar && d.avatar.startsWith("data:image/")) {
      av.innerHTML = `<img alt="" src="${d.avatar}">`;
    } else if (d.avatar) {
      av.textContent = d.avatar;
    } else {
      av.textContent = initial;
    }
    el.querySelector("#pf-name").textContent = d.name || "—";
    el.querySelector("#pf-un").textContent = "@" + (d.username || "—");

    el.querySelector("#pf-stats").innerHTML = `
      <div class="pf-stat"><b>${d.plays}</b><span>بازی</span></div>
      <div class="pf-stat"><b>${d.wins}</b><span>برد</span></div>
      <div class="pf-stat"><b>${d.best}</b><span>بهترین امتیاز</span></div>
      <div class="pf-stat"><b>${d.better_than}</b><span>نفر پایین‌تر از تو</span></div>`;

    // نشان‌ها: هر ۱۳ موضوع — آن‌هایی که بازی نکرده، قفل
    let MODE_NAMES = window.MODE_NAMES || {};
    try {
      const t = await fetch(`${API}/api/topics`).then(r => r.json());
      if (t && t.ok && t.topics) { MODE_NAMES = t.topics; window.MODE_NAMES = t.topics; }
    } catch { /* نام‌ها اختیاری‌اند */ }
    const badges = d.badges || {};
    const allModes = Object.keys(MODE_NAMES);
    const rows = (allModes.length ? allModes : Object.keys(badges))
      .map((mode) => [mode, badges[mode] || { plays: 0, wins: 0, best_score: 0 }])
      .sort((a, b) => (b[1].wins - a[1].wins) || (b[1].best_score - a[1].best_score));
    const box = el.querySelector("#pf-badges");
    box.innerHTML = rows.map(([mode, row]) => {
      const bg = badgeOf(row);
      const nm = MODE_NAMES[mode] || mode;
      return `<div class="pf-badge ${bg.key}${row.plays ? "" : " locked"}" title="${esc(bg.label)}">
        <span class="pf-b-ico">${row.plays ? bg.icon : "🔒"}</span>
        <span class="pf-b-nm">${esc(nm)}</span>
        <span class="pf-b-sc">${row.plays ? row.best_score : "—"}</span>
      </div>`;
    }).join("");

    // فرم ویرایش
    el.querySelector("#pf-first").value = d.first_name || "";
    el.querySelector("#pf-last").value = d.last_name || "";
    el.querySelector("#pf-phone").value = d.phone || "";
    const bioEl = el.querySelector("#pf-bio");
    if (bioEl) bioEl.value = d.bio || "";
    const sel = el.querySelector("#pf-major");
    const majors = window.PTG_MAJORS || [
      "مهندسی کامپیوتر", "مهندسی نرم‌افزار", "مهندسی فناوری اطلاعات (IT)",
      "علوم کامپیوتر", "مهندسی برق", "مهندسی پزشکی", "ریاضیات و کاربردها",
      "آمار", "مهندسی مکانیک", "مهندسی عمران", "سایر رشته‌ها",
    ];
    sel.innerHTML = `<option value="">— انتخاب —</option>` + majors.map(m => `<option value="${m}">${m}</option>`).join("");
    sel.value = d.major || "";

    // آواتار: چند ایموجی + حروف اول
    const AVS = ["👨‍💻", "👩‍💻", "🧑‍💻", "🦉", "🐺", "🚀", "⚡", "🏆"];
    const avrow = el.querySelector("#pf-avrow");
    avrow.innerHTML = `<button type="button" class="pf-av-opt" data-av="">${esc(initial)}</button>` +
      AVS.map(a => `<button type="button" class="pf-av-opt" data-av="${a}">${a}</button>`).join("");
    let chosen = d.avatar || "";
    avrow.querySelectorAll(".pf-av-opt").forEach(btn => {
      if (btn.dataset.av === chosen) btn.classList.add("on");
      btn.onclick = () => {
        avrow.querySelectorAll(".pf-av-opt").forEach(x => x.classList.remove("on"));
        btn.classList.add("on");
        chosen = btn.dataset.av;
      };
    });

    el.querySelector("#pf-form").onsubmit = async (ev) => {
      ev.preventDefault();
      const msg = el.querySelector("#pf-msg");
      const btn = el.querySelector("#pf-save");
      btn.disabled = true; msg.textContent = "…";
      try {
        const res = await fetch(`${API}/api/profile`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            player_token: ON.playerToken,
            first_name: el.querySelector("#pf-first").value.trim(),
            last_name: el.querySelector("#pf-last").value.trim(),
            phone: el.querySelector("#pf-phone").value.trim(),
            major: el.querySelector("#pf-major").value,
            bio: el.querySelector("#pf-bio") ? el.querySelector("#pf-bio").value : "",
            avatar: chosen,
          }),
        }).then(r => r.json());
        if (!res.ok) throw new Error(res.error || "ذخیره نشد");
        msg.textContent = "✓ پروفایل ذخیره شد";
        ON.playerName = res.name; ON.major = res.major;
        sessionStorage.setItem("ptg.name", res.name);
        sessionStorage.setItem("ptg.major", res.major);
        el.querySelector("#pf-name").textContent = res.name;
        document.getElementById("btn-profile")?.classList.add("on");
        if (typeof window.PTGRenderPlayerCard === "function") window.PTGRenderPlayerCard();
      } catch (e) {
        msg.textContent = "✕ " + (e.message || "ذخیره نشد");
      } finally { btn.disabled = false; }
    };

    el.querySelector("#pf-pw").onsubmit = async (ev) => {
      ev.preventDefault();
      const msg = el.querySelector("#pf-pw-msg");
      const btn = el.querySelector("#pf-pw-save");
      btn.disabled = true; msg.textContent = "…";
      try {
        const res = await fetch(`${API}/api/password`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            player_token: ON.playerToken,
            current: el.querySelector("#pf-cur").value,
            new: el.querySelector("#pf-new").value,
          }),
        }).then(r => r.json());
        if (!res.ok) throw new Error(res.error || "تغییر نکرد");
        msg.textContent = "✓ رمز عبور عوض شد";
        el.querySelector("#pf-cur").value = ""; el.querySelector("#pf-new").value = "";
      } catch (e) {
        msg.textContent = "✕ " + (e.message || "تغییر نکرد");
      } finally { btn.disabled = false; }
    };

    el.querySelector("#pf-logout").onclick = () => {
      ["player", "name", "sid", "un", "major"].forEach(k => sessionStorage.removeItem("ptg." + k));
      location.reload();
    };
  }

  window.PTGOpenProfile = openProfile;

  /* ---------- ۴) کارت بازیکن روی صفحهٔ خانه ---------- */
  function avatarHtml(d) {
    const initial = (d.first_name || d.name || "؟").trim().slice(0, 2);
    if (d.avatar && d.avatar.startsWith("data:image/")) {
      return `<img alt="" src="${d.avatar}">`;
    }
    return esc(d.avatar || initial);
  }

  async function loadPlayerCard() {
    const el = document.getElementById("ptg-player");
    if (!el) return;
    if (!ON.playerToken) { el.remove(); return; }

    let d = null;
    try {
      d = await fetch(`${API}/api/profile?player_token=${encodeURIComponent(ON.playerToken)}`, { cache: "no-store" }).then(r => r.json());
    } catch { /* آفلاین */ }
    if (!d || !d.ok) d = me();

    const av = el.querySelector("#pp-av");
    const nm = el.querySelector("#pp-name");
    const un = el.querySelector("#pp-un");
    const bio = el.querySelector("#pp-bio");
    const stats = el.querySelector("#pp-stats");
    if (!av || !nm || !un || !stats) return;

    av.innerHTML = avatarHtml(d);
    nm.textContent = d.name || "بازیکن";
    un.textContent = d.username ? "@" + d.username : "";
    if (bio) {
      bio.textContent = d.bio || "";
      bio.hidden = !d.bio;
    }
    if (d.plays !== undefined) {
      stats.innerHTML = `
        <span class="pp-stat"><b>${d.plays}</b> بازی</span>
        <span class="pp-stat"><b>${d.wins}</b> برد</span>
        <span class="pp-stat"><b>${d.best}</b> بهترین امتیاز</span>`;
    } else {
      stats.innerHTML = "";
    }
  }
  window.PTGRenderPlayerCard = loadPlayerCard;

  function buildPlayerCard() {
    if (!ON.playerToken) return;
    const setup = document.getElementById("scr-setup");
    if (!setup) return;
    if (!document.getElementById("ptg-player")) {
      const el = document.createElement("section");
      el.id = "ptg-player";
      el.className = "ptg-player";
      el.innerHTML = `
        <div class="pp-av" id="pp-av">…</div>
        <div class="pp-id">
          <b id="pp-name">…</b>
          <span id="pp-un"></span>
          <div class="pp-bio" id="pp-bio" hidden></div>
        </div>
        <div class="pp-stats" id="pp-stats"></div>
        <div class="pp-actions">
          <button class="btn small" id="pp-open" type="button">مشاهده و ویرایش پروفایل</button>
        </div>`;
      const today = document.getElementById("today-card");
      if (today && today.parentNode) today.parentNode.insertBefore(el, today);
      else setup.appendChild(el);
      el.querySelector("#pp-open").onclick = () => openProfile();
    }
    loadPlayerCard();
  }
  window.PTGBuildPlayerCard = buildPlayerCard;

  window.addEventListener("load", () => { setTimeout(addProfileButton, 700); setTimeout(buildPlayerCard, 750); });
  if (document.readyState !== "loading") { setTimeout(addProfileButton, 700); setTimeout(buildPlayerCard, 750); }
})();
