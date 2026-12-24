/* PTG quiz engine v2 — all modes use server-issued prompts and server grading. */
(() => {
  "use strict";
  window.PTG_QUIZ_V2 = true;

  const $ = (id) => document.getElementById(id);
  const MAX_ROUND_SECONDS = 60;
  const LANG_NAMES = { js: "JavaScript", py: "Python", cpp: "C++", java: "Java" };
  const Q = {
    payload: null, game: null, data: null, root: null, stage: null,
    running: false, busy: false, finishing: false, timeoutPending: false,
    practice: false, practiceToken: "", recovered: false, finalized: false, shieldsApplicable: false,
    remaining: 0, lastTick: 0, timer: 0, previewTimer: 0,
    serverFixed: 0, serverScore: 0, responseUnits: 0, mistakes: 0, shields: 0, serverExhausted: false,
    eliminated: new Set(), choiceFeedback: null, answerText: "", currentResponse: null,
  };
  const ROUND_STATE_KEYS = ["sortOrder", "sortSelected", "graph", "treeOrder", "stack", "page", "huffman", "dfa",
    "values", "selectedBar", "knapsack", "konigsberg", "schedule"];

  const ROUND_TASKS = {
    sort: { task: "مرتب‌سازی خط‌های برنامه", win: "کد درست را مثل یک مهندس کنار هم چیدی." },
    predict: { task: "ردیابی اجرای کد", win: "خروجی برنامه را دقیق پیش‌بینی کردی." },
    flash: { task: "حافظهٔ کد", win: "جزئیات خروجی را با حافظهٔ درخشان شکار کردی." },
    graph: { task: "پیداکردن مسیر گراف", win: "مسیر کم‌هزینه را از میان یال‌ها پیدا کردی." },
    tree: { task: "پیمایش درخت", win: "گره‌های درخت را با ترتیب درست پیمودی." },
    stack: { task: "شبیه‌سازی پشته", win: "قانون آخرین‌ورودی، اولین‌خروجی را درست اجرا کردی." },
    paging: { task: "مدیریت حافظهٔ صفحه‌ای", win: "سیاست جایگزینی صفحه را بی‌نقص اجرا کردی." },
    huffman: { task: "رمزگشایی هافمن", win: "رشتهٔ فشرده را به پیام درست برگرداندی." },
    dfa: { task: "ردیابی ماشین حالت", win: "DFA را گام‌به‌گام تا حالت درست هدایت کردی." },
    sortlive: { task: "مرتب‌سازی زندهٔ آرایه", win: "آرایه را با جابه‌جایی‌های حساب‌شده مرتب کردی." },
    knapsack: { task: "مسئلهٔ کوله‌پشتی", win: "ارزش را بیشینه کردی، بدون آن‌که از ظرفیت بگذری." },
    konigsberg: { task: "پل‌های کونیگزبرگ", win: "درجهٔ گره‌ها و امکان مسیر اویلری را حل کردی." },
    schedule: { task: "زمان‌بندی پردازنده", win: "کارهای سازگار را برای بیشترین ارزش چیدی." },
    math: { task: "اتاق ریاضی و منطق", win: "محاسبه و استدلال را به یک جواب دقیق رساندی." },
    trivia: { task: "دانش عمومی علمی", win: "یک حقیقت علمی یا رایانشی را با اطمینان شکار کردی." },
  };
  const READY_RULES = Object.freeze({
    sort: "خط‌های برنامه را به ترتیب درست بچین.",
    predict: "کد را بررسی کن و خروجی درست را از میان گزینه‌ها انتخاب کن.",
    flash: "کد را به خاطر بسپار و پس از نمایش، خروجی را انتخاب کن.",
    graph: "از نقطهٔ شروع تا مقصد، مسیری با کمترین هزینه پیدا کن.",
    tree: "گره‌های درخت را بر اساس نوع پیمایش خواسته‌شده لمس کن.",
    stack: "عملیات پشته را اجرا کن و خروجی‌های آخرین‌ورودی را دنبال کن.",
    paging: "ارجاع‌های حافظه را شبیه‌سازی و صفحهٔ قربانی را انتخاب کن.",
    huffman: "رشتهٔ بیت را با جدول کد هافمن به متن برگردان.",
    dfa: "ماشین حالت را برای هر ورودی به حالت درست هدایت کن.",
    sortlive: "میله‌ها را از چپ به راست بخوان؛ در هر گام، دو خانهٔ مجاور را جابه‌جا کن. خانه‌های راهنما، اولین جفتِ نامرتب را نشان می‌دهند.",
    knapsack: "ارزش وسایل را بیشینه کن و از ظرفیت کوله عبور نکن.",
    konigsberg: "درجهٔ گره‌ها را بررسی و امکان مسیر اویلری را تعیین کن.",
    schedule: "کارهای بدون هم‌پوشانی را برای بیشترین ارزش انتخاب کن.",
    math: "پرسش محاسباتی را بخوان و پاسخ درست را انتخاب کن.",
    trivia: "پرسش علمی یا رایانشی را بخوان و پاسخ درست را انتخاب کن.",
    practice_calc: "عمل محاسباتی را حل کن و پاسخ درست را انتخاب کن.",
    practice_sequence: "قاعدهٔ دنباله را پیدا کن و عدد بعدی را انتخاب کن.",
    practice_fractions: "کسرها را مقایسه کن و پاسخ درست را انتخاب کن.",
    practice_powers: "توان یا ریشه را محاسبه کن و پاسخ درست را انتخاب کن.",
    practice_equation: "مجهول معادله را پیدا کن و پاسخ درست را انتخاب کن.",
    practice_percent: "درصد را محاسبه کن و پاسخ درست را انتخاب کن.",
    practice_units: "مقدار را به واحد خواسته‌شده تبدیل کن.",
    practice_probability: "احتمال را محاسبه کن و پاسخ درست را انتخاب کن.",
    practice_number_logic: "از سرنخ‌های عددی استفاده کن و پاسخ را استنتاج کن.",
  });

  function isPracticeChoiceMode(mode) {
    return String(mode || "").startsWith("practice_");
  }
  function isChoiceMode(mode) {
    return ["predict", "flash", "math", "trivia"].includes(mode) || isPracticeChoiceMode(mode);
  }
  function shieldsApplyToRound(payload) {
    return payload?.shields_applicable === true;
  }

  function make(tag, cls = "", text = undefined) {
    const element = document.createElement(tag);
    if (cls) element.className = cls;
    if (text !== undefined && text !== null) element.textContent = String(text);
    return element;
  }
  function add(parent, child) { parent.appendChild(child); return child; }
  function button(text, cls, action) {
    const element = make("button", cls || "q-button", text);
    element.type = "button";
    if (action) element.addEventListener("click", (event) => {
      if (Q.finalized) return;
      action(event);
    });
    return element;
  }
  function panel(title = "") {
    const element = make("section", "q-card");
    if (title) add(element, make("h3", "q-prompt", title));
    return element;
  }
  function setText(id, value) { const element = $(id); if (element) element.textContent = value; }
  function fa(value) { return Number(value || 0).toLocaleString("fa-IR"); }
  const faDigits = value => String(value ?? "").replace(/[0-9]/g, digit => "۰۱۲۳۴۵۶۷۸۹"[Number(digit)]);
  function toast(message, ms = 2200) { window.toast?.(message, ms); }
  function confirmAction(message, options) {
    return window.PTGDialog?.confirm ? window.PTGDialog.confirm(message, options) : Promise.resolve(false);
  }

  function clearResultPresentation() {
    ["ov-ready", "ov-win", "ov-lose", "ov-output"].forEach((id) => window.ov?.(id, false));
    ["win-title", "win-sub", "win-output", "win-code", "lose-title", "lose-sub", "lose-output"]
      .forEach((id) => setText(id, ""));
    const winOutput = $("win-output");
    if (winOutput) {
      winOutput.removeAttribute("dir");
      winOutput.style.removeProperty("direction");
      winOutput.style.removeProperty("text-align");
    }
    ["win-code-wrap", "lose-code", "btn-lose-show", "btn-lose-same", "acc-output-label"]
      .forEach((id) => { if ($(id)) $(id).style.display = "none"; });
    ["win-score-breakdown", "lose-score-breakdown"].forEach((id) => {
      const section = $(id);
      if (section) {
        section.hidden = true;
        section.querySelectorAll("[data-score-part]").forEach((element) => { element.textContent = ""; });
      }
    });
    ["result-emblem-win", "result-emblem-lose"].forEach((id) => $(id)?.replaceChildren());
    ["ov-win", "ov-lose"].forEach((id) => {
      const overlay = $(id);
      if (!overlay) return;
      delete overlay.dataset.outcome;
      overlay.querySelector(".result-sheet")?.removeAttribute("data-outcome");
    });
  }

  function clearLegacyRoundSurface() {
    ["flash-bar", "out-strip", "board", "alt-stage-wrap", "graph-stage-wrap", "predict-stage"]
      .forEach((id) => {
        const element = $(id);
        if (element) {
          element.hidden = true;
          element.style.setProperty("display", "none", "important");
        }
      });
    ["board", "alt-stage", "alt-hud", "graph-stage", "predict-code", "predict-choices", "win-code"]
      .forEach((id) => $(id)?.replaceChildren());
    ["alt-hint", "g-hint", "out-strip-txt", "win-code", "lose-code"]
      .forEach((id) => setText(id, ""));
    const altHint = $("alt-hint");
    if (altHint) { altHint.classList.remove("sortlive-guide"); altHint.removeAttribute("role"); altHint.removeAttribute("aria-live"); }
    ["g-budget", "g-left", "g-hops", "g-record"].forEach((id) => setText(id, "0"));
    setText("g-minhops", "6");
    setText("flash-n", "۸");
    if ($("flash-fill")) $("flash-fill").style.width = "0%";
    setText("hud-progress-lbl", "خط‌های درست");
    setText("hud-progress", "0/0");
    setText("hud-score", "0");
    setText("hud-mult", "×1");
    setText("hud-lang", "—");
    setText("hud-level", "—");
    setText("hud-clock", "00:00");
    $("hud-clock")?.classList.remove("pill");
    if ($("hud-bar")) $("hud-bar").style.width = "0%";
    if ($("hud-fill")) {
      $("hud-fill").textContent = "کدِ درست را می‌بینی — فقط بگو خروجی چیست (کلید ۱ تا ۴)";
      $("hud-fill").style.display = "none";
    }
    const legacyProgress = document.querySelector(".prog");
    if (legacyProgress) legacyProgress.style.display = "none";
    document.querySelector("#scr-game .boardwrap")?.classList.remove("q-sort-active");
  }

  function clearRoundSurfaces() {
    if (Q.root) Q.root.remove();
    Q.root = null;
    Q.stage = null;
    clearLegacyRoundSurface();
    clearResultPresentation();
  }

  function clearRoundDisplay() {
    clearInterval(Q.timer); clearTimeout(Q.previewTimer);
    Q.payload = null; Q.game = null; Q.data = null;
    Q.running = false; Q.busy = false; Q.finishing = false; Q.timeoutPending = false;
    Q.practice = false; Q.practiceToken = ""; Q.recovered = false; Q.finalized = false;
    Q.remaining = 0; Q.lastTick = 0; Q.timer = 0; Q.previewTimer = 0;
    Q.serverFixed = 0; Q.serverScore = 0; Q.responseUnits = 0; Q.mistakes = 0; Q.serverExhausted = false;
    Q.eliminated = new Set(); Q.choiceFeedback = null; Q.answerText = ""; Q.currentResponse = null;
    Q.flashDone = false;
    ROUND_STATE_KEYS.forEach((key) => { delete Q[key]; });
    clearRoundSurfaces();
  }

  function prepareShell() {
    const wrap = document.querySelector("#scr-game .boardwrap");
    if (!wrap) return null;
    clearRoundSurfaces();
    const root = make("main");
    root.id = "ptg-quiz";
    root.setAttribute("aria-live", "polite");
    const head = make("header", "q-head");
    const gameArtwork = window.PTGArtworkImage?.("sort", "", "ptg-image-artwork q-game-artwork");
    if (gameArtwork) { gameArtwork.hidden = true; gameArtwork.alt = ""; add(head, gameArtwork); }
    const titles = make("div", "q-heading-copy");
    add(titles, make("h2", "q-title", "مسابقه"));
    add(titles, make("p", "q-prompt", ""));
    add(head, titles);
    const meta = make("div", "q-row");
    add(meta, make("span", "q-pill", "زمان محدود"));
    add(head, meta);
    add(root, head);
    const progress = make("div", "q-progress");
    const fill = make("i");
    add(progress, fill);
    add(root, progress);
    add(root, make("div", "q-status", ""));
    add(root, make("div", "q-error", ""));
    add(root, make("div", "q-stage"));
    wrap.appendChild(root);
    Q.root = root;
    Q.stage = root.querySelector(".q-stage");
    ["btn-pause", "btn-skip", "btn-output"].forEach((id) => { if ($(id)) $(id).style.display = "none"; });
    return root;
  }

  function status(message = "") {
    if (Q.root) Q.root.querySelector(".q-status").textContent = message;
  }
  function error(message = "") {
    if (Q.root) Q.root.querySelector(".q-error").textContent = message;
  }
  function updateHud() {
    if (!Q.root) return;
    const mode = Q.game?.mode || "";
    const names = {
      sort: "خط‌های کد", predict: "گزینهٔ خروجی", flash: "حافظه", graph: "گام مسیر",
      tree: "گره‌ها", stack: "خروجی POP", paging: "قربانی صفحه", huffman: "حرف رمزگشایی‌شده",
      dfa: "گام ماشین", sortlive: "جابه‌جایی", knapsack: "ارزش انتخاب‌شده",
      konigsberg: "گره‌های فرد", schedule: "ارزش زمان‌بندی", math: "گام ریاضی", trivia: "پاسخ علمی",
    };
    const practiceNames = {
      practice_calc: "محاسبهٔ سریع", practice_sequence: "دنبالهٔ عددی", practice_fractions: "مقایسهٔ کسرها",
      practice_powers: "توان و ریشه", practice_equation: "معادلهٔ ساده", practice_percent: "درصد",
      practice_units: "تبدیل واحد", practice_probability: "احتمال", practice_number_logic: "منطق عددی",
    };
    setText("hud-lang", ({ js: "JS", py: "PY", cpp: "C++", java: "JAVA", math: "محاسبات" })[Q.payload?.lang] || "—");
    setText("hud-level", Q.game?.level_name || "—");
    setText("hud-progress-lbl", "پیشرفت تأییدشده");
    setText("hud-progress", `${fa(Q.serverFixed)}/${fa(Q.payload?.line_count || 0)}`);
    const shieldsValue = $("hud-shields");
    if (shieldsValue) {
      shieldsValue.classList.remove("ptg-shield-count");
      const shieldPill = shieldsValue.closest(".pill");
      shieldPill?.classList.remove("warn", "danger");
      if (Q.practice) shieldsValue.textContent = "تمرین";
      else if (Q.shieldsApplicable) {
        const icon = window.PTGIcon?.("shield");
        shieldsValue.innerHTML = icon ? `${icon}<span>${fa(Q.shields)}</span>` : fa(Q.shields);
        shieldsValue.classList.toggle("ptg-shield-count", !!icon);
        if (Q.shields <= 0) shieldPill?.classList.add("danger");
        else if (Q.shields <= 1) shieldPill?.classList.add("warn");
      } else {
        shieldsValue.textContent = "کاربرد ندارد";
      }
    }
    const scoreLabel = $("hud-score")?.previousElementSibling;
    if (scoreLabel) scoreLabel.textContent = Q.practice ? "امتیاز تمرین" : (Q.finalized ? "امتیاز نهایی" : "امتیاز سرور");
    setText("hud-score", fa(Q.serverScore));
    setText("hud-mult", Q.practice ? "—" : "×1");
    const legacyFill = $("hud-bar");
    if (legacyFill) legacyFill.style.width = `${Math.min(100, 100 * Q.serverFixed / Math.max(1, Q.payload?.line_count || 1))}%`;
    const legacyProg = document.querySelector(".prog");
    if (legacyProg) legacyProg.style.display = "none";
    const hudFill = $("hud-fill");
    if (hudFill) hudFill.style.display = "none";
    setText("hud-clock", Q.practice ? "بدون محدودیت زمان" : formatClock(Q.remaining));
    const clock = $("hud-clock");
    if (clock) {
      clock.classList.toggle("pill", Q.practice);
      clock.classList.toggle("warn", !Q.practice && Q.running && Q.remaining <= 6);
    }
    const inner = Q.root.querySelector(".q-progress i");
    if (inner) inner.style.width = `${Math.min(100, 100 * Q.serverFixed / Math.max(1, Q.payload?.line_count || 1))}%`;
    const meta = Q.root.querySelector(".q-head .q-row");
    if (meta) {
      meta.replaceChildren(
        make("span", "q-pill", names[mode] || practiceNames[mode] || Q.game?.name || "بازی"),
        make("span", "q-pill", `تأیید سرور: ${fa(Q.serverFixed)}/${fa(Q.payload?.line_count || 0)}`),
      );
    }
  }
  function formatClock(value) {
    const total = Math.max(0, Math.ceil(Number(value) || 0));
    return `${fa(Math.floor(total / 60)).padStart(2, "۰")}:${fa(total % 60).padStart(2, "۰")}`;
  }
  function outcomeCopy(outcome, mode) {
    const task = ROUND_TASKS[mode]?.task || "چالش این دور";
    const winLine = ROUND_TASKS[mode]?.win || "چالش را حل کردی.";
    const copy = {
      win: { icon: "award", title: "برد در این دور!", line: `${winLine} یک برد در کارنامه‌ات ثبت شد.` },
      timeout: { icon: "clock", title: "زمان این دور تمام شد", line: `مهلت ${task} به پایان رسید؛ پیشرفت تأییدشده‌ات هم در امتیازت حساب شده است.` },
      loss: { icon: "shield", title: "این دور را باختی", line: `شیلدها در ${task} تمام شد؛ پاسخ و نکتهٔ حل را پایین ببین و برای دور بعد آماده شو.` },
      quit: { icon: "arrowBack", title: "دور را خودت بستی", line: `خروج از ${task} به انتخاب تو ثبت شد؛ امتیاز و بازی‌های قبلی محفوظ‌اند.` },
      partial: { icon: "spark", title: "پایان تلاش · بدون برد یا باخت", line: `خودت ${task} را متوقف کردی؛ پیشرفت فعلی ثبت شد و این پایان، برد یا باخت محسوب نمی‌شود.` },
    };
    return copy[outcome] || copy.partial;
  }
  function setOutcomeIcon(id, name) {
    const element = $(id);
    if (!element) return;
    const icon = window.PTGIcon?.(name);
    element.replaceChildren();
    if (icon) element.innerHTML = icon;
    element.dataset.icon = name;
  }
  function updateTitle() {
    if (!Q.root) return;
    const title = Q.game?.title || Q.game?.name || "بازی";
    const mode = String(Q.game?.mode || "");
    Q.root.querySelector(".q-title").textContent = title;
    Q.root.querySelector(".q-prompt").textContent = Q.game?.prompt || "پازل را حل کن و امتیاز بگیر.";
    const image = Q.root.querySelector(".q-game-artwork");
    const artwork = window.PTGArtworkRegistry?.[mode];
    if (image && artwork) {
      image.src = artwork.src;
      image.alt = `نماد ${String(title)}`;
      image.dataset.ptgArtwork = mode;
      image.hidden = false;
    } else if (image) {
      image.removeAttribute("src");
      image.alt = "";
      image.hidden = true;
    }
  }

  function setReadyScreen(payload) {
    const game = payload.game;
    const gameName = game.name || payload.mode_name || "بازی";
    setText("ready-title", payload.practice ? "برای شروع بازی تمرینی آماده‌ای؟" : "برای شروع مسابقه آماده‌ای؟");
    setText("ready-mode", gameName);
    const readyIcon = window.PTGArtworkMarkup?.(game.mode, `نماد ${gameName}`, "ptg-image-artwork ptg-ready-game-artwork");
    const readyIconSlot = $("ready-mode-icon");
    if (readyIconSlot) readyIconSlot.innerHTML = readyIcon || "";
    setText("ready-level", game.level_name || fa(payload.level));
    const resumedSeconds = payload.resumed ? payload.progress?.remaining : null;
    const visibleSeconds = resumedSeconds == null ? payload.seconds : resumedSeconds;
    const visibleShields = Math.max(0, Number(payload.shields || 0) - Number(payload.progress?.mistakes || 0));
    const shieldsApplicable = shieldsApplyToRound(payload);
    setText("ready-time", payload.practice ? "بدون محدودیت" : `${fa(visibleSeconds)} ثانیه`);
    setText("ready-shields", payload.practice ? "ندارد"
      : shieldsApplicable ? `${fa(visibleShields)} سپر` : "در این بازی کاربرد ندارد");
    setText("ready-mode-hint", READY_RULES[game.mode] || "قانون بازی را بخوان و آماده شو.");
    setText("ready-start-hint", payload.practice
      ? "با زدن «شروع تمرین»، پرسش نمایش داده می‌شود؛ زمان آزاد است."
      : "با زدن «شروع»، پرسش نمایش داده می‌شود و زمان‌سنج آغاز می‌شود.");
    const outputBlock = $("ready-output-block");
    if (outputBlock) { outputBlock.hidden = true; outputBlock.style.display = "none"; }
    const readyOutput = $("ready-output");
    if (readyOutput) readyOutput.textContent = "";
    const go = $("btn-go");
    if (go) {
      const playIcon = window.PTGGameIcon?.("play") || "";
      go.innerHTML = `${payload.practice ? "شروع بازی تمرینی" : "شروع و روشن‌شدن زمان"}${playIcon}`;
      go.disabled = false;
    }
    const back = $("btn-ready-back");
    if (back) back.textContent = payload.practice ? "بازگشت به خانه" : "بازگشت به مسابقه";
    const ready = $("ready-sub");
    if (ready) ready.setAttribute("aria-label", `${gameName}، ${game.level_name || ""}`);
    setText("ready-kicker", payload.practice
      ? "بازی آزاد · بدون محدودیت زمان و بدون ثبت نتیجه در جدول"
      : `میدان مسابقه · مأموریت ${fa(payload.game_index || 1)} از ${fa(payload.games_total || 1)}`);
  }

  function focusReadyStart() {
    requestAnimationFrame(() => {
      if ($("ov-ready")?.classList.contains("on")) $("btn-go")?.focus();
    });
  }

  function prepareRound(payload) {
    clearInterval(Q.timer); clearTimeout(Q.previewTimer);
    Q.payload = payload;
    Q.shieldsApplicable = shieldsApplyToRound(payload);
    Q.practice = !!payload.practice;
    Q.practiceToken = Q.practice ? String(payload.practice_token || "") : "";
    Q.recovered = !Q.practice && !!payload.resumed;
    Q.finalized = false;
    Q.game = payload.game;
    if (!Q.game || !Q.game.mode) throw new Error("اطلاعات دور از سرور کامل نیست");
    Q.data = null; // question/answer data is released only by the server's start endpoint
    ROUND_STATE_KEYS.forEach((key) => { delete Q[key]; });
    Q.flashDone = false;
    Q.running = false; Q.finishing = false; Q.timeoutPending = false;
    Q.remaining = Q.practice ? 0 : Math.max(0, Math.min(MAX_ROUND_SECONDS, Number(payload.progress?.remaining ?? payload.seconds ?? 30)));
    Q.serverFixed = Number(payload.progress?.fixed || 0);
    Q.serverScore = Number(payload.progress?.score_preview || 0);
    Q.responseUnits = Q.serverFixed;
    Q.mistakes = Number(payload.progress?.mistakes || 0);
    Q.serverExhausted = !!payload.progress?.exhausted;
    Q.shields = Q.practice ? 0 : Math.max(0, Number(payload.shields || 0) - Q.mistakes);
    Q.eliminated = new Set(); Q.choiceFeedback = null; Q.answerText = ""; Q.currentResponse = null;
    if (window.S) { window.S.mode = "ptg-online"; window.S.running = false; }
    prepareShell();
    const gameWrap = document.querySelector("#scr-game .boardwrap");
    gameWrap?.classList.toggle("q-sort-active", Q.game.mode === "sort");
    if (Q.game.mode === "sort") Q.root?.classList.add("q-mode-sort");
    const canShowQuestion = !!payload.started && !!Q.game.data && typeof Q.game.data === "object";
    if (Q.root) {
      Q.root.hidden = !canShowQuestion;
      Q.root.style.display = canShowQuestion ? "" : "none";
      updateTitle();
      if (!canShowQuestion) Q.root.querySelector(".q-prompt").textContent = "";
    }
    updateHud();
    if ($("lose-code")) $("lose-code").style.display = "none";
    if ($("btn-lose-show")) $("btn-lose-show").style.display = "none";
  }

  let uiStateSaveChain = Promise.resolve();

  function captureUiState() {
    const saved = { mode: Q.game?.mode || "" };
    if (Array.isArray(Q.sortOrder)) saved.sortOrder = Q.sortOrder.slice();
    if (Q.sortSelected != null) saved.sortSelected = Q.sortSelected;
    if (Q.eliminated instanceof Set) saved.eliminated = [...Q.eliminated];
    if (Q.graph) saved.graph = { path: Array.isArray(Q.graph.path) ? Q.graph.path.slice() : [] };
    if (Array.isArray(Q.treeOrder)) saved.treeOrder = Q.treeOrder.slice();
    if (Q.stack) saved.stack = { opAt: Q.stack.opAt, values: Q.stack.values || [], output: Q.stack.output || [] };
    if (Q.page) saved.page = { at: Q.page.at, frames: Q.page.frames || [], fifo: Q.page.fifo || [], victims: Q.page.victims || [] };
    if (Q.huffman) saved.huffman = { text: Q.huffman.text || "", consumed: Q.huffman.consumed || 0 };
    if (Q.dfa) saved.dfa = { at: Q.dfa.at, state: Q.dfa.state, states: Q.dfa.states || [] };
    if (Array.isArray(Q.values)) saved.values = Q.values.slice();
    if (Q.selectedBar != null) saved.selectedBar = Q.selectedBar;
    if (Q.knapsack?.selected instanceof Set) saved.knapsackSelected = [...Q.knapsack.selected];
    if (Q.konigsberg) saved.konigsberg = {
      odd: Q.konigsberg.odd instanceof Set ? [...Q.konigsberg.odd] : [],
      possible: !!Q.konigsberg.possible,
    };
    if (Q.schedule?.selected instanceof Set) saved.scheduleSelected = [...Q.schedule.selected];
    return saved;
  }

  function restoreUiState(saved) {
    if (!saved || typeof saved !== "object" || saved.mode !== Q.game?.mode) return;
    const data = Q.data || {};
    if (Q.game.mode === "sort" && Array.isArray(saved.sortOrder)) {
      const ids = (data.items || []).map((item) => item.id);
      if (saved.sortOrder.length === ids.length && new Set(saved.sortOrder).size === ids.length
          && ids.every((id) => saved.sortOrder.includes(id))) Q.sortOrder = saved.sortOrder.slice();
      if (ids.includes(saved.sortSelected)) Q.sortSelected = saved.sortSelected;
    }
    if (isChoiceMode(Q.game.mode)) {
      const ids = new Set((data.choices || []).map((choice) => choice.id));
      Q.eliminated = new Set((Array.isArray(saved.eliminated) ? saved.eliminated : []).filter((id) => ids.has(id)));
    }
    if (Q.game.mode === "graph" && Array.isArray(saved.graph?.path)) {
      const nodes = new Set((data.nodes || []).map(String));
      const path = saved.graph.path.map(String);
      if (path.length && path.every((node) => nodes.has(node))) Q.graph = { path };
    }
    if (Q.game.mode === "tree" && Array.isArray(saved.treeOrder)) {
      const ids = new Set((data.nodes || []).map((node) => node.id));
      Q.treeOrder = saved.treeOrder.filter((id) => ids.has(id));
    }
    if (Q.game.mode === "stack" && saved.stack && typeof saved.stack === "object") {
      const ops = data.operations || [];
      const opAt = Math.max(0, Math.min(ops.length, Number(saved.stack.opAt) || 0));
      Q.stack = { opAt, values: Array.isArray(saved.stack.values) ? saved.stack.values.map(String) : [],
        output: Array.isArray(saved.stack.output) ? saved.stack.output.map(String) : [] };
    }
    if (Q.game.mode === "paging" && saved.page && typeof saved.page === "object") {
      const limit = (data.references || []).length;
      Q.page = { at: Math.max(0, Math.min(limit, Number(saved.page.at) || 0)),
        frames: Array.isArray(saved.page.frames) ? saved.page.frames.slice(0, Number(data.capacity) || 0) : [],
        fifo: Array.isArray(saved.page.fifo) ? saved.page.fifo.slice(0, Number(data.capacity) || 0) : [],
        victims: Array.isArray(saved.page.victims) ? saved.page.victims.slice(0, limit) : [] };
    }
    if (Q.game.mode === "huffman" && saved.huffman && typeof saved.huffman.text === "string") {
      Q.huffman = { text: saved.huffman.text.slice(0, 200), consumed: Math.max(0, Number(saved.huffman.consumed) || 0) };
    }
    if (Q.game.mode === "dfa" && saved.dfa && Array.isArray(saved.dfa.states)) {
      const states = new Set((data.states || []).map(String));
      const path = saved.dfa.states.map(String).filter((state) => states.has(state));
      Q.dfa = { at: path.length, state: path[path.length - 1] || String(data.start), states: path };
    }
    if (Q.game.mode === "sortlive" && Array.isArray(saved.values)) {
      const expected = (data.values || []).map(Number);
      const values = saved.values.map(Number);
      if (values.length === expected.length && values.every(Number.isFinite)
          && values.slice().sort((a, b) => a - b).join(",") === expected.slice().sort((a, b) => a - b).join(",")) Q.values = values;
      if (Number.isInteger(saved.selectedBar) && saved.selectedBar >= 0 && saved.selectedBar < expected.length) Q.selectedBar = saved.selectedBar;
    }
    if (Q.game.mode === "knapsack") {
      const ids = new Set((data.items || []).map((item) => String(item.id)));
      Q.knapsack = { selected: new Set((Array.isArray(saved.knapsackSelected) ? saved.knapsackSelected : []).map(String).filter((id) => ids.has(id))) };
    }
    if (Q.game.mode === "konigsberg") {
      const ids = new Set((data.nodes || []).map(String));
      Q.konigsberg = { odd: new Set((Array.isArray(saved.konigsberg?.odd) ? saved.konigsberg.odd : []).map(String).filter((id) => ids.has(id))),
        possible: typeof saved.konigsberg?.possible === "boolean" ? saved.konigsberg.possible : false };
    }
    if (Q.game.mode === "schedule") {
      const ids = new Set((data.jobs || []).map((job) => String(job.id)));
      Q.schedule = { selected: new Set((Array.isArray(saved.scheduleSelected) ? saved.scheduleSelected : []).map(String).filter((id) => ids.has(id))) };
    }
  }

  function persistUiState() {
    if (!Q.running || !Q.payload) return Promise.resolve();
    const snapshot = captureUiState();
    if (Q.practice) {
      if (!Q.practiceToken || !window.PTG_API?.freePlaySaveState) return Promise.resolve();
      uiStateSaveChain = uiStateSaveChain.catch(() => {}).then(() =>
        window.PTG_API.freePlaySaveState(Q.practiceToken, snapshot));
    } else {
      if (!window.PTG_API?.saveRoundState) return Promise.resolve();
      uiStateSaveChain = uiStateSaveChain.catch(() => {}).then(() => window.PTG_API.saveRoundState(snapshot));
    }
    return uiStateSaveChain.catch((e) => { error(e.message || "وضعیت بازی ذخیره نشد؛ ارتباط را بررسی کن."); });
  }

  async function newRound() {
    if (Q.busy || Q.finishing) return;
    Q.busy = true;
    let resumeStarted = false;
    try {
      const payload = await window.PTG_API.beginRound();
      prepareRound(payload);
      setReadyScreen(payload);
      window.show?.("scr-game");
      window.ov?.("ov-ready", true); window.ov?.("ov-win", false); window.ov?.("ov-lose", false);
      if (!payload.started) focusReadyStart();
      resumeStarted = !!payload.started;
    } catch (e) {
      const message = e?.data?.already_played ? "همهٔ بازی‌های این مسابقه ثبت شده‌اند." : (e.message || "بازی شروع نشد");
      toast(message, 3200);
      window.show?.("scr-setup");
      if (e?.data?.already_played) window.PTGSyncStageState?.();
    } finally {
      Q.busy = false;
      if (resumeStarted) void startFromReady();
    }
  }

  async function startPractice(payload) {
    if (Q.busy || Q.finishing) return false;
    if (!payload?.practice || !payload?.practice_token) {
      toast("پاسخ بازی آزاد از سرور معتبر نیست", 3000);
      return false;
    }
    Q.busy = true;
    try {
      prepareRound(payload);
      setReadyScreen(payload);
      window.show?.("scr-game");
      window.ov?.("ov-ready", true);
      window.ov?.("ov-win", false);
      window.ov?.("ov-lose", false);
      focusReadyStart();
      return true;
    } catch (error) {
      toast(error?.message || "بازی آزاد شروع نشد", 3000);
      window.show?.("scr-setup");
      return false;
    } finally { Q.busy = false; }
  }

  async function resumePractice(payload) {
    if (Q.busy || !payload?.active || !payload?.practice || !payload?.practice_token) return false;
    Q.busy = true;
    let autoFinish = false;
    try {
      prepareRound(payload);
      Q.practice = true;
      Q.practiceToken = String(payload.practice_token);
      Q.game = payload.game;
      Q.data = payload.game?.data || {};
      Q.serverFixed = Number(payload.progress?.fixed || 0);
      Q.serverScore = Number(payload.progress?.score_preview || 0);
      Q.responseUnits = Q.serverFixed;
      Q.mistakes = Number(payload.progress?.mistakes || 0);
      Q.running = !!payload.started;
      Q.flashDone = Q.game.mode === "flash" && Number(payload.preview_remaining_ms || 0) <= 0;
      restoreUiState(payload.ui_state || {});
      if (Q.flashDone && Q.data) {
        delete Q.data.preview;
        delete Q.data.preview_seconds;
      }
      window.show?.("scr-game");
      window.ov?.("ov-win", false); window.ov?.("ov-lose", false);
      if (!payload.started) {
        setReadyScreen(payload);
        window.ov?.("ov-ready", true);
        focusReadyStart();
        return true;
      }
      window.ov?.("ov-ready", false);
      // The resume lock protects the asynchronous restore itself. Release it
      // before rendering so restored interactive controls (including array
      // buttons) are not left disabled after reload.
      Q.busy = false;
      renderMode(); updateHud();
      status("تمرین قبلی با همان بازی و پیشرفت ذخیره‌شده بازیابی شد؛ این نتیجه در جدول مسابقه ثبت نمی‌شود.");
      const previewRemaining = Math.max(0, Number(payload.preview_remaining_ms || 0));
      if (Q.game.mode === "flash" && previewRemaining > 0) {
        status(`حافظه‌ات را آماده کن · ${fa(Math.ceil(previewRemaining / 1000))} ثانیه`);
        Q.previewTimer = setTimeout(() => {
          if (!Q.running) return;
          Q.flashDone = true;
          if (Q.data) { delete Q.data.preview; delete Q.data.preview_seconds; }
          renderMode();
          status("کد پنهان شد؛ حالا خروجی را از حافظه انتخاب کن.");
        }, previewRemaining);
      }
      autoFinish = !!payload.progress?.full;
    } catch (error) {
      toast(error?.message || "تمرین قبلی بازیابی نشد", 3200);
      window.show?.("scr-setup");
      return false;
    } finally { Q.busy = false; }
    if (autoFinish) await finishRound(null, false, "win");
    return true;
  }

  async function resumeRound(payload) {
    if (Q.busy || !payload?.active) return false;
    Q.busy = true;
    try {
      prepareRound(payload);
      window.show?.("scr-game");
      window.ov?.("ov-win", false); window.ov?.("ov-lose", false);
      if (payload.started) {
        window.ov?.("ov-ready", false);
      } else {
        setReadyScreen(payload);
        window.ov?.("ov-ready", true);
        focusReadyStart();
      }
    } catch (error) {
      toast(error?.message || "بازی قبلی بازیابی نشد", 3200);
      return false;
    } finally { Q.busy = false; }
    if (payload.started) await startFromReady();
    return true;
  }

  function startClock() {
    clearInterval(Q.timer);
    if (Q.practice) return;
    Q.lastTick = performance.now();
    Q.timer = setInterval(() => {
      if (!Q.running) return;
      const now = performance.now();
      Q.remaining -= Math.max(0, (now - Q.lastTick) / 1000);
      Q.lastTick = now;
      if (Q.remaining <= 0) {
        Q.remaining = 0;
        Q.timeoutPending = true;
        updateHud();
        if (!Q.busy) finishRound(null, true, "time");
      } else updateHud();
    }, 200);
  }

  async function startFromReady() {
    if (!Q.payload || !window.PTG_API || Q.busy) return;
    Q.busy = true;
    const go = $("btn-go");
    if (go) { go.disabled = true; go.textContent = "زمان در حال شروع…"; }
    try {
      const started = Q.practice
        ? await window.PTG_API.freePlayRoundStart(Q.practiceToken)
        : await window.PTG_API.startRound();
      if (!started.game?.mode || !started.game?.data) throw new Error("دادهٔ بازی از سرور دریافت نشد");
      if (typeof started.shields_applicable === "boolean") {
        Q.payload = { ...Q.payload, shields_applicable: started.shields_applicable };
        Q.shieldsApplicable = shieldsApplyToRound(Q.payload);
      }
      Q.game = started.game;
      Q.data = started.game.data;
      Q.serverFixed = Number(started.fixed ?? Q.payload.progress?.fixed ?? 0);
      Q.serverScore = Number(started.score_preview ?? Q.payload.progress?.score_preview ?? Q.serverScore ?? 0);
      Q.responseUnits = Q.serverFixed;
      Q.mistakes = Number(started.mistakes ?? Q.payload.progress?.mistakes ?? 0);
      Q.serverExhausted = !Q.practice && Q.shieldsApplicable
        && Q.mistakes > Number(Q.payload.shields || 0);
      Q.shields = Q.practice ? 0 : Number(started.shields_left ?? Math.max(0, Number(Q.payload.shields || 0) - Q.mistakes));
      restoreUiState(started.ui_state || Q.payload.ui_state);
      Q.remaining = Q.practice ? 0 : Math.max(0, Math.min(MAX_ROUND_SECONDS, Number(started.seconds_left || 0)));
      Q.running = true; Q.timeoutPending = !Q.practice && !!started.expired;
      Q.flashDone = Q.game.mode === "flash" && Number(started.preview_remaining_ms || 0) <= 0;
      Q.busy = false;
      window.ov?.("ov-ready", false);
      if (Q.root) { Q.root.hidden = false; Q.root.style.display = ""; }
      renderMode();
      updateHud();
      if (started.solved && !Q.practice) {
        Q.running = false;
        status(Q.recovered
          ? "پاسخ کامل دور بازیابی‌شده از سرور تأیید شده است؛ نتیجه در حال ثبت است."
          : "پاسخ کامل از سرور تأیید شده است؛ نتیجه در حال ثبت است.");
        updateHud();
        return finishRound(null, false, "win");
      }
      startClock();
      status(Q.practice
        ? "بازی آزاد است؛ اشتباه‌ها فرصت تمرین‌اند و هیچ امتیازی در جدول مسابقه ثبت نمی‌شود."
        : Q.recovered
          ? `ادامهٔ دور بازیابی‌شده: ${Q.game.name || "چالش"} · ${ROUND_TASKS[Q.game.mode]?.task || "چالش این دور"}؛ پیشرفت و شیلدها بازیابی شدند و زمان باقی‌مانده را سرور محاسبه می‌کند.`
          : `دور شروع شد: ${Q.game.name || "چالش"} · ${ROUND_TASKS[Q.game.mode]?.task || "چالش این دور"}؛ زمان و امتیاز از سرور محاسبه می‌شوند.`);
      if (Q.game.mode === "flash" && Number(started.preview_remaining_ms || 0) > 0) {
        const previewMs = Number(started.preview_remaining_ms);
        status(`حافظه‌ات را آماده کن · ${fa(Math.ceil(previewMs / 1000))} ثانیه`);
        Q.previewTimer = setTimeout(() => {
          if (!Q.running) return;
          Q.flashDone = true;
          if (Q.data) { delete Q.data.preview; delete Q.data.preview_seconds; }
          renderMode();
          status("کد پنهان شد؛ حالا خروجی را از حافظه انتخاب کن.");
        }, previewMs);
      }
      if (!Q.practice && (started.expired || Q.remaining <= 0)) finishRound(null, true, "time");
    } catch (e) {
      Q.running = false;
      error(e.message || "شروع زمان ناموفق بود");
      toast(e.message || "شروع زمان ناموفق بود", 2600);
      if (go) { go.disabled = false; go.textContent = "دوباره تلاش کن"; }
    } finally { Q.busy = false; }
  }

  async function report(response) {
    if (!Q.running || Q.busy) return null;
    Q.busy = true;
    Q.currentResponse = response;
    try {
      const result = Q.practice
        ? await window.PTG_API.freePlayProgress(Q.practiceToken, response, captureUiState())
        : await window.PTG_API.progress(response, captureUiState());
      Q.serverFixed = Number(result.correct_units || 0);
      Q.serverScore = Number(result.score_preview ?? Q.serverScore ?? 0);
      Q.responseUnits = Number(result.response_units ?? result.correct_units ?? 0);
      Q.mistakes = Number(result.mistakes || 0);
      Q.serverExhausted = !Q.practice && !!result.exhausted;
      Q.remaining = Q.practice ? 0 : Math.max(0, Math.min(MAX_ROUND_SECONDS, Number(result.remaining || 0)));
      Q.lastTick = performance.now();
      Q.timeoutPending = !Q.practice && Q.remaining <= 0;
      updateHud();
      return result;
    } catch (e) {
      if (e.status === 409 || Q.remaining <= 0) {
        Q.timeoutPending = true;
        return null;
      }
      error(e.message || "اتصال به سرور برقرار نشد؛ دوباره لمس کن.");
      return null;
    } finally {
      Q.busy = false;
      if (Q.timeoutPending && Q.running && !Q.finishing) {
        // Let the current handler consume a verified full answer before timing out.
        setTimeout(() => { if (Q.timeoutPending && Q.running && !Q.busy) finishRound(null, true, "time"); }, 30);
      }
    }
  }

  async function wrongAction(response, reset, message) {
    // The response was already graded and counted by the preceding server call.
    // Never send a second, client-labelled "mistake" request.
    if (Q.timeoutPending || !Q.running) return;
    if (Q.practice) {
      if (message) status(`${message} · حالت تمرین: می‌توانی دوباره تلاش کنی.`);
      reset?.();
      await persistUiState();
      renderMode(); updateHud();
      return;
    }
    if (Q.serverExhausted || Q.shields <= 0) {
      await finishRound(response, true, "mistake");
      return;
    }
    Q.shields--;
    if (message) status(`${message} · یک شیلد کم شد؛ دوباره امتحان کن.`);
    reset?.();
    await persistUiState();
    renderMode(); updateHud();
  }

  async function submitChoice(id) {
    if (!Q.running || Q.busy || Q.eliminated.has(id) || Q.choiceFeedback?.hold) return;
    const response = { choice: id };
    const result = await report(response);
    if (!result || !Q.running) return;
    if (result.full) {
      Q.choiceFeedback = { id, correct: true, hold: true };
      Q.running = false; clearInterval(Q.timer);
      status("درست است! پاسخ با رنگ سبز مشخص شد.");
      renderMode(); updateHud();
      await new Promise((resolve) => setTimeout(resolve, 420));
      return finishRound(response, false, "win");
    }
    const timedOut = Q.timeoutPending;
    const hasShield = Q.practice || (Q.shields > 0 && !Q.serverExhausted);
    const rawPracticePenalty = Number(result.mistake_penalty);
    const practicePenalty = Number.isFinite(rawPracticePenalty) && rawPracticePenalty > 0
      ? rawPracticePenalty : 25 * Math.max(1, Number(Q.payload?.level || Q.game?.level) || 1);
    Q.choiceFeedback = { id, correct: false, hold: timedOut || !hasShield };
    Q.eliminated.add(id);
    if (hasShield && !timedOut) {
      if (!Q.practice) Q.shields--;
      status(Q.practice
        ? `این گزینه نادرست بود و قرمز شد؛ جریمهٔ تمرین: −${fa(practicePenalty)} امتیاز. امتیاز فعلی: ${fa(Q.serverScore)}. گزینهٔ دیگری را امتحان کن.`
        : `این گزینه نادرست بود و قرمز شد؛ یک شیلد کم شد و ${fa(Q.shields)} شیلد باقی ماند. گزینهٔ دیگری را امتحان کن.`);
      renderMode(); updateHud();
      await persistUiState();
      return;
    }
    Q.running = false; clearInterval(Q.timer);
    status(timedOut ? "زمان این دور تمام شد؛ گزینهٔ نادرست با رنگ قرمز مشخص شد."
      : "این گزینه نادرست بود و قرمز شد؛ شیلدی باقی نمانده است و این دور باخت می‌شود.");
    renderMode(); updateHud();
    await new Promise((resolve) => setTimeout(resolve, 420));
    await finishRound(response, true, timedOut ? "time" : "mistake");
  }

  function renderScoreBreakdown(result) {
    const breakdown = result?.score_breakdown;
    const visible = !Q.practice && breakdown && [
      breakdown.base_score, breakdown.time_bonus, breakdown.shield_effect, breakdown.total,
    ].every((value) => Number.isFinite(Number(value)));
    const sections = [$("win-score-breakdown"), $("lose-score-breakdown")].filter(Boolean);
    for (const section of sections) {
      section.hidden = !visible;
      if (!visible) {
        section.querySelectorAll("[data-score-part]").forEach((element) => { element.textContent = ""; });
        continue;
      }
      const put = (part, value) => {
        const element = section.querySelector(`[data-score-part="${part}"]`);
        if (element) element.textContent = value;
      };
      const won = breakdown.win === true;
      const totalUnits = Number(breakdown.total_units ?? result.total_lines ?? 0);
      const correctUnits = Number(breakdown.correct_units ?? result.correct_lines ?? 0);
      const secondsLeft = Number(breakdown.seconds_left ?? result.time_left ?? 0);
      const mistakes = Math.max(0, Number(breakdown.mistakes || 0));
      const shields = Math.max(0, Number(breakdown.shields || 0));
      const shieldsApplicable = breakdown.shields_applicable === true;
      const exhausted = breakdown.shields_exhausted === true;
      const baseFormula = won
        ? `${fa(breakdown.win_base)} پایهٔ برد + ${fa(breakdown.win_per_unit)} × ${fa(totalUnits)} واحد`
        : `${fa(breakdown.partial_per_unit)} × ${fa(correctUnits)} واحد درست`;
      const shieldNote = !shieldsApplicable
        ? "در این بازی شیلد اعمال نمی‌شود؛ خطا کسر مستقیم ندارد."
        : exhausted
          ? `${fa(mistakes)} خطا از حد ${fa(shields)} شیلد گذشت؛ برد و پاداش زمان تعلق نگرفت.`
          : mistakes
            ? `${fa(mistakes)} خطا با ${fa(shields)} شیلد پوشش داده شد؛ کسر مستقیم امتیاز: صفر.`
            : `خطایی ثبت نشد؛ کسر مستقیم امتیاز بابت شیلد/خطا: صفر.`;
      const formulaNote = won
        ? `فرمول برد: ${baseFormula} + ${fa(breakdown.points_per_second)} × ${fa(secondsLeft)} ثانیهٔ باقی‌مانده. ${shieldNote}`
        : `فرمول غیرِبرد: ${baseFormula}؛ پاداش زمان فقط برای برد است. ${shieldNote}`;
      put("base", fa(breakdown.base_score));
      put("time", `${Number(breakdown.time_bonus) > 0 ? "+" : ""}${fa(breakdown.time_bonus)}`);
      put("shield", fa(breakdown.shield_effect));
      put("total", fa(result.score ?? breakdown.total));
      put("note", formulaNote);
    }
  }

  async function presentFinishedResult(result, reason = "") {
    Q.busy = false;
    Q.finishing = false;
    Q.running = false;
    Q.finalized = true;
    const finalScore = Number(result.score);
    if (Number.isFinite(finalScore)) Q.serverScore = Math.max(0, finalScore);
    const finalFixed = Number(result.correct_lines);
    if (Number.isFinite(finalFixed)) Q.serverFixed = Math.max(0, finalFixed);
    Q.responseUnits = Q.serverFixed;
    Q.remaining = Math.max(0, Math.min(MAX_ROUND_SECONDS, Number(result.time_left ?? Q.remaining) || 0));
    Q.timeoutPending = false;
    if (Q.practice) Q.practiceToken = "";
    else window.PTG_ON.roundToken = "";
    if (Q.root && Q.game && Q.data) {
      status("");
      error("");
      renderMode();
      Q.root.inert = true;
    }
    updateHud();
    renderScoreBreakdown(result);
    const progress = Q.practice ? null : await window.PTGSyncStageState?.().catch?.(() => null);
    const nextLabel = Q.practice ? "بازگشت به خانه" : (progress?.next_mode
      ? `ادامهٔ مسابقه · بازی ${fa(progress.next_index)} از ${fa(progress.games_total)}`
      : "بازگشت به مسابقه");
    ["btn-next-vol", "btn-lose-next"].forEach((id) => { if ($(id)) $(id).textContent = nextLabel; });
    const recoveryNote = Q.recovered ? "ادامهٔ دور بازیابی‌شده از سرور · " : "";
    const summary = Q.practice
      ? `${window.PTG_ON.playerName || "بازیکن"} · بازی آزاد · ${fa(result.correct_lines)}/${fa(result.total_lines)} واحد · ${fa(result.score)} امتیاز تمرین · ${result.win ? "این برد" : "این نتیجه"} در جدول مسابقه ثبت نمی‌شود`
      : `${recoveryNote}${window.PTG_ON.playerName || "بازیکن"} · امتیاز تأییدشده: ${fa(result.score)} · ${fa(result.correct_lines)}/${fa(result.total_lines)} واحد`;
    const totalSummary = progress
      ? ` · ${fa(progress.games_played)} از ${fa(progress.games_total)} بازی ثبت شد · مجموع مسابقه ${fa(progress.score)} امتیاز`
      : "";
    const outcome = result.outcome || (result.win ? "win" : result.timed_out ? "timeout" : reason === "mistake" ? "loss" : reason === "quit" ? "quit" : "partial");
    const copy = outcomeCopy(outcome, Q.game?.mode);
    const gameName = Q.game?.name || Q.game?.title || "بازی";
    const explanation = result.explanation || Q.game?.prompt || "پاسخ این دور ثبت شد.";
    const isWin = outcome === "win" && !!result.win;
    const isCodeAnswer = Q.game?.mode === "sort";
    if ($("win-code-wrap")) $("win-code-wrap").style.display = "none";
    if ($("acc-output-label")) {
      $("acc-output-label").style.display = "";
      $("acc-output-label").textContent = isWin ? "راه‌حل و پاسخ تو" : "راه‌حل پیشنهادی";
    }
    const winOutput = $("win-output");
    if (winOutput) {
      winOutput.textContent = explanation;
      winOutput.dataset.code = String(isCodeAnswer);
      const firstStrong = String(explanation).match(/[A-Za-z\u0590-\u08FF]/)?.[0] || "";
      const direction = isCodeAnswer ? "ltr" : /[\u0590-\u08FF]/.test(firstStrong) ? "rtl" : "ltr";
      winOutput.dir = direction;
      winOutput.style.direction = direction;
      winOutput.style.textAlign = direction === "rtl" ? "right" : "left";
      winOutput.style.unicodeBidi = isCodeAnswer ? "isolate" : "";
    }
    const loseOutput = $("lose-output");
    if (loseOutput) {
      loseOutput.textContent = explanation;
      loseOutput.dataset.code = String(isCodeAnswer);
      if (isCodeAnswer) {
        loseOutput.dir = "ltr";
        loseOutput.style.direction = "ltr";
        loseOutput.style.textAlign = "left";
        loseOutput.style.unicodeBidi = "isolate";
      } else {
        loseOutput.removeAttribute("dir");
        loseOutput.style.direction = "";
        loseOutput.style.textAlign = "";
        loseOutput.style.unicodeBidi = "";
      }
    }
    const title = `${copy.title} · ${gameName}`;
    if ($("win-title")) $("win-title").textContent = title;
    if ($("lose-title")) $("lose-title").textContent = title;
    if ($("win-sub")) $("win-sub").textContent = `${copy.line} ${summary}${totalSummary}`;
    if ($("lose-sub")) $("lose-sub").textContent = `${copy.line} ${summary}${totalSummary}`;
    if ($("ov-win")) { $("ov-win").dataset.outcome = outcome; $("ov-win").querySelector(".result-sheet")?.setAttribute("data-outcome", outcome); }
    if ($("ov-lose")) { $("ov-lose").dataset.outcome = outcome; $("ov-lose").querySelector(".result-sheet")?.setAttribute("data-outcome", outcome); }
    setOutcomeIcon("result-emblem-win", copy.icon);
    setOutcomeIcon("result-emblem-lose", copy.icon);
    if ($("btn-lose-same")) $("btn-lose-same").style.display = "none";
    if (isWin) {
      window.ov?.("ov-lose", false); window.ov?.("ov-win", true);
    } else {
      window.ov?.("ov-win", false); window.ov?.("ov-lose", true);
    }
    return true;
  }

  async function resumeFinishedResult(recovery) {
    if (!recovery?.ok || !recovery.result?.ok) return false;
    const context = recovery.context || {};
    const practice = recovery.kind === "practice" || !!context.practice;
    const result = recovery.result;
    const fallbackGame = context.game || { mode: result.mode || "sort", name: "بازی" };
    const payload = context.payload?.game?.mode ? context.payload : {
      active: false, practice, practice_token: recovery.token || "", lang: context.lang || "js",
      level: context.level || 1, line_count: result.total_lines || 1, seconds: result.time_left || 0,
      game_index: context.game_index || result.game_index || 1,
      games_total: context.games_total || result.games_total || 1, game: fallbackGame,
    };
    try {
      prepareRound(payload);
      Q.practice = practice;
      Q.practiceToken = "";
      Q.game = context.game || Q.game || fallbackGame;
      Q.data = context.data || Q.game?.data || null;
      Q.recovered = !practice;
      Q.serverFixed = Math.max(0, Number(result.correct_lines) || 0);
      Q.serverScore = Math.max(0, Number(result.score) || 0);
      Q.responseUnits = Q.serverFixed;
      Q.remaining = Math.max(0, Number(result.time_left) || 0);
      Q.running = false;
      Q.busy = true;
      Q.finalized = false;
      if (context.uiState) restoreUiState(context.uiState);
      window.PTG_ON.roundToken = "";
      window.show?.("scr-game");
      if (Q.root && Q.data) { Q.root.hidden = false; Q.root.style.display = ""; }
      if (Q.data) renderMode();
      updateHud();
      await presentFinishedResult(result, context.reason || "");
      await window.PTG_API?.acknowledgeFinish?.();
      return true;
    } catch (error) {
      Q.busy = false;
      Q.finishing = false;
      errorMessage(error?.message || "نتیجهٔ ذخیره‌شده نمایش داده نشد؛ برای بازیابی دوباره تلاش کن.");
      return false;
    }
  }

  function errorMessage(message) {
    error(message);
    toast(message, 3200);
  }

  function finishRecoveryDialog() {
    let dialog = $("ptg-finish-recovery-dialog");
    if (dialog) return dialog;
    dialog = document.createElement("dialog");
    dialog.id = "ptg-finish-recovery-dialog";
    dialog.setAttribute("aria-labelledby", "ptg-finish-recovery-title");
    dialog.innerHTML = `<form class="ptg-finish-recovery-card" novalidate>
      <span class="ptg-free-play-kicker">RESULT RECOVERY · بازیابی امن</span>
      <h2 id="ptg-finish-recovery-title">نتیجه هنوز تأیید نشده است</h2>
      <p id="ptg-finish-recovery-status" role="status" aria-live="polite"></p>
      <button id="ptg-finish-recovery-retry" type="button">تلاش دوباره برای ثبت/بازیابی نتیجه</button>
      <button id="ptg-finish-recovery-switch" class="ptg-finish-recovery-switch" type="button" hidden>ورود با حساب مرتبط</button>
    </form>`;
    dialog.addEventListener("cancel", (event) => event.preventDefault());
    dialog.addEventListener("click", (event) => { if (event.target === dialog) event.preventDefault(); });
    dialog.querySelector("#ptg-finish-recovery-switch").addEventListener("click", () => {
      if (dialog.dataset.pending === "1") return;
      window.PTG_API?.clearPlayer?.({ preserveRecoverableGame: true });
      dialog.close();
      location.replace("/");
    });
    dialog.querySelector("#ptg-finish-recovery-retry").addEventListener("click", async () => {
      if (dialog.dataset.pending === "1") return;
      dialog.dataset.pending = "1";
      const button = dialog.querySelector("#ptg-finish-recovery-retry");
      const status = dialog.querySelector("#ptg-finish-recovery-status");
      button.disabled = true;
      status.textContent = "در حال بررسی نتیجهٔ ذخیره‌شده با سرور…";
      const recovery = await window.PTG_API?.recoverPendingFinish?.().catch((cause) => ({
        pending: true, ok: false, recoverable: true, error: cause?.message || "اتصال برقرار نشد.",
      }));
      if (recovery?.ok) {
        dialog.close();
        const shown = await resumeFinishedResult(recovery);
        if (!shown) showPendingFinishRecovery({ pending: true,
          error: "نتیجه ذخیره شده است؛ برای نمایش آن دوباره تلاش کن." });
      } else if (recovery?.pending) {
        status.textContent = `${recovery.error || "ارتباط برقرار نشد."} نتیجه حذف نشده؛ با اتصال دوباره تلاش کن.`;
        dialog.querySelector("#ptg-finish-recovery-switch").hidden = !recovery.needsAccountSwitch;
        button.disabled = false;
      } else {
        dialog.close();
        const current = await window.PTG_API?.resumeRound?.().catch(() => null);
        if (current?.active) await resumeRound(current);
        else {
          const practiceSession = await window.PTG_API?.freePlayResume?.().catch(() => null);
          if (practiceSession?.active) await resumePractice(practiceSession);
          else window.show?.("scr-setup");
        }
        toast(recovery?.error || "درخواست بازیابی منقضی شده بود؛ وضعیت بازی تازه‌سازی شد.", 3200);
      }
      delete dialog.dataset.pending;
    });
    document.body.appendChild(dialog);
    return dialog;
  }

  function showPendingFinishRecovery(state) {
    const dialog = finishRecoveryDialog();
    const status = dialog.querySelector("#ptg-finish-recovery-status");
    const retry = dialog.querySelector("#ptg-finish-recovery-retry");
    const accountSwitch = dialog.querySelector("#ptg-finish-recovery-switch");
    status.textContent = `${state?.error || "پاسخ پایان دور دریافت نشد."} نتیجه محفوظ است؛ برای بازیابی به سرور وصل شو و دوباره تلاش کن.`;
    accountSwitch.hidden = !state?.needsAccountSwitch;
    retry.disabled = false;
    if (!dialog.open) dialog.showModal();
  }

  async function finishRound(response = null, forfeit = false, reason = "") {
    if (Q.finishing || Q.busy || !Q.payload || !window.PTG_API) return;
    Q.finishing = true;
    Q.running = false;
    Q.busy = true;
    clearInterval(Q.timer); clearTimeout(Q.previewTimer);
    updateHud();
    const recoveryContext = {
      payload: Q.payload, game: Q.game, data: Q.data, uiState: captureUiState(),
      recovered: Q.recovered, practice: Q.practice, reason,
    };
    let result;
    try {
      result = Q.practice
        ? await window.PTG_API.freePlayFinish(Q.practiceToken, {
          response: response || undefined, forfeit, reason, recoveryContext,
        })
        : await window.PTG_API.finish({ response: response || undefined, forfeit, reason,
          recoveryContext, secondsLeft: Q.remaining, clientScore: Q.serverScore });
    } catch (cause) {
      result = { ok: false, error: cause?.message || "ارتباط پایان دور قطع شد.", recoverable: true };
    }
    Q.busy = false;
    if (!result?.ok) {
      if (result?.status === 409) {
        window.PTG_ON.roundToken = "";
        Q.finishing = false;
        await window.PTG_API.acknowledgeFinish?.();
        toast("این دور قبلاً بسته شده؛ وضعیت مسابقه تازه‌سازی شد.", 2600);
        const progress = await window.PTGSyncStageState?.();
        if (progress) window.show?.("scr-setup");
        return;
      }
      Q.finishing = false;
      error(result?.error || "ثبت نتیجه انجام نشد؛ اتصال را بررسی کن.");
      if (result?.recoverable) {
        showPendingFinishRecovery(result);
        return;
      }
      toast(result?.error || "ثبت نتیجه انجام نشد", 3000);
      if (Q.remaining > 0) { Q.running = true; Q.lastTick = performance.now(); startClock(); }
      return;
    }
    window.PTG_ON.roundToken = "";
    if (Q.practice) Q.practiceToken = "";
    try {
      await presentFinishedResult(result, reason);
      await window.PTG_API.acknowledgeFinish?.();
    } catch (cause) {
      Q.finishing = false;
      Q.busy = false;
      showPendingFinishRecovery({ pending: true, error: cause?.message || "نتیجه ذخیره شد اما نمایش آن کامل نشد." });
    }
  }

  async function continueOrReturn(which = "win") {
    window.ov?.("ov-win", false); window.ov?.("ov-lose", false);
    if (Q.practice) {
      Q.practice = false; Q.practiceToken = "";
      window.show?.("scr-setup");
      return;
    }
    const progress = window.PTG_ON.progress || await window.PTGSyncStageState?.();
    if (progress?.next_mode) {
      try {
        const active = await window.PTG_API.api("/api/active", null, "GET");
        if (active.open) return newRound();
      } catch {}
    }
    window.show?.("scr-setup");
  }
  function stopContest(which) {
    window.ov?.(`ov-${which}`, false);
    if (Q.practice) {
      Q.practice = false; Q.practiceToken = "";
      window.show?.("scr-setup");
      return;
    }
    window.show?.("scr-setup");
    toast("نتایج ثبت‌شده محفوظ است؛ هر زمان خواستی می‌توانی ادامه بدهی.", 2600);
  }
  function backFromReady() {
    if (Q.busy || Q.finishing) return;
    const returnTarget = Q.practice ? "btn-open-free-play" : "btn-play-now";
    window.ov?.("ov-ready", false);
    Q.running = false;
    if (window.S) window.S.running = false;
    if (Q.practice) {
      const token = Q.practiceToken;
      Q.practice = false; Q.practiceToken = "";
      if (token) void window.PTG_API?.freePlayAbandon?.(token).catch?.(() => {});
    }
    window.show?.("scr-setup");
    requestAnimationFrame(() => $(returnTarget)?.focus());
  }
  async function quitRound() {
    if (Q.busy || Q.finishing) return;
    if (!Q.practice && !window.PTG_ON.roundToken) { window.show?.("scr-setup"); return; }
    if (Q.choiceFeedback?.hold) return;
    if (!(await confirmAction(Q.practice
      ? "از بازی آزاد خارج شوی؟ نتیجه‌ای در جدول مسابقه ثبت نمی‌شود."
      : "از مسابقه خارج شوی؟ پیشرفت تأییدشده ثبت می‌شود و صفحهٔ نتیجه را می‌بینی."))) return;
    await finishRound(null, true, "quit");
  }

  async function finishByChoice() {
    if (Q.busy || Q.finishing || !Q.running) return;
    if (!(await confirmAction(Q.practice
      ? "تمرین همین حالا تمام شود؟ نتیجه در جدول مسابقه ثبت نمی‌شود."
      : "این دور با پیشرفت فعلی ثبت و تمام شود؟ این پایان، برد یا باخت محسوب نمی‌شود."))) return;
    await finishRound(Q.currentResponse || null, false, "finish");
  }

  /* ---------- بازی ۱: مرتب‌سازی خط‌های کد ---------- */
  function renderSort() {
    const items = Q.data.items || [];
    const card = panel("خط‌ها را به ترتیب اجرای برنامه بچین؛ با لمس دو خط جای آن‌ها عوض می‌شود.");
    const list = make("div", "q-list");
    Q.sortOrder ||= items.map((item) => item.id);
    Q.sortSelected ??= null;
    const indexById = new Map(items.map((item) => [item.id, item]));
    Q.sortOrder.forEach((id, index) => {
      const item = indexById.get(id);
      if (!item) return;
      const row = make("div", "q-item" + (Q.sortSelected === id ? " selected" : ""));
      row.tabIndex = 0;
      row.setAttribute("role", "button");
      row.setAttribute("aria-pressed", String(Q.sortSelected === id));
      row.dataset.sortId = String(id);
      row.addEventListener("click", (event) => {
        if (event.target.closest("button")) return;
        const keepFocus = document.activeElement === row;
        const restoreFocus = () => {
          const nextRow = [...Q.stage.querySelectorAll(".q-item")].find(candidate => candidate.dataset.sortId === String(id));
          nextRow?.focus({ preventScroll: true });
        };
        if (Q.sortSelected && Q.sortSelected !== id) {
          const other = Q.sortOrder.indexOf(Q.sortSelected);
          [Q.sortOrder[other], Q.sortOrder[index]] = [Q.sortOrder[index], Q.sortOrder[other]];
          Q.sortSelected = null; renderMode();
          if (keepFocus) requestAnimationFrame(restoreFocus);
          void persistUiState();
        } else {
          Q.sortSelected = id; renderMode();
          if (keepFocus) requestAnimationFrame(restoreFocus);
          void persistUiState();
        }
      });
      add(row, make("span", "q-pill", fa(index + 1)));
      add(row, make("code", "q-line", item.text));
      const tools = make("div", "q-tools");
      add(tools, button("↑", "q-tool", (event) => { event.stopPropagation(); moveSort(index, -1); }));
      add(tools, button("↓", "q-tool", (event) => { event.stopPropagation(); moveSort(index, 1); }));
      tools.children[0].disabled = index === 0 || Q.busy;
      tools.children[1].disabled = index === Q.sortOrder.length - 1 || Q.busy;
      add(row, tools); add(list, row);
    });
    add(card, list);
    const actions = make("div", "q-row q-sort-actions");
    add(actions, button("بررسی ترتیب", "q-button", verifySort));
    add(card, actions); add(Q.stage, card);
  }
  function moveSort(index, direction) {
    const other = index + direction;
    if (other < 0 || other >= Q.sortOrder.length || Q.busy) return;
    [Q.sortOrder[index], Q.sortOrder[other]] = [Q.sortOrder[other], Q.sortOrder[index]];
    renderMode();
    void persistUiState();
  }
  async function verifySort() {
    const response = { order: Q.sortOrder.slice() };
    const result = await report(response);
    if (!result || !Q.running) return;
    if (result.full) return finishRound(response, false, "win");
    status(`ترتیب هنوز کامل نیست · ${fa(result.response_units)}/${fa(result.total_units)} خط از ابتدا درست است.`);
    if (Q.timeoutPending) finishRound(null, true, "time");
  }

  /* ---------- بازی‌های چندگزینه‌ای: حدس خروجی و حافظه ---------- */
  function renderChoices() {
    const data = Q.data;
    const stage = Q.stage;
    if (Q.game.mode === "flash" && !Q.flashDone) {
      const card = panel(`کد را حفظ کن: ${fa(data.preview_seconds || 5)} ثانیه دیگر ناپدید می‌شود.`);
      add(card, make("pre", "q-code", data.preview || ""));
      add(stage, card);
      return;
    }
    if (Q.game.mode === "predict") {
      const code = panel("کد را بخوان و خروجی واقعی را انتخاب کن.");
      add(code, make("pre", "q-code", data.code || "")); add(stage, code);
    }
    const choices = make("div", "q-grid");
    (data.choices || []).forEach((choice, index) => {
      const b = button("", "q-choice", () => submitChoice(choice.id));
      const feedback = Q.choiceFeedback?.id === choice.id ? Q.choiceFeedback : null;
      b.setAttribute("aria-label", `گزینهٔ ${fa(index + 1)}${feedback ? (feedback.correct ? "، پاسخ درست" : "، پاسخ نادرست") : ""}`);
      add(b, make("span", "q-key", String.fromCharCode(65 + index)));
      add(b, make("code", "q-choice-text", choice.text));
      b.disabled = Q.busy || !!Q.choiceFeedback?.hold || Q.eliminated.has(choice.id);
      if (feedback) b.classList.add(feedback.correct ? "correct" : "wrong");
      if (Q.eliminated.has(choice.id)) b.classList.add("wrong");
      add(choices, b);
    });
    add(stage, choices);
  }

  /* ---------- بازی ۴: مسیر کم‌هزینه در گراف ---------- */
  function renderGraph() {
    const data = Q.data;
    Q.graph ||= { path: [String(data.start)] };
    const path = Q.graph.path;
    const current = path[path.length - 1];
    const card = panel(`شروع: ${faDigits(data.start)} · مقصد: ${faDigits(data.goal)} · مسیر کم‌هزینه را انتخاب کن.`);
    const pathBox = make("div", "q-row");
    path.forEach((node) => add(pathBox, make("span", "q-pill", faDigits(node))));
    add(card, pathBox);
    const edgesBox = make("div", "q-edge-list");
    (data.edges || []).forEach(([a, b, weight]) => add(edgesBox, make("span", "q-edge", `${faDigits(a)} — ${faDigits(b)} · ${fa(weight)}`)));
    add(card, edgesBox);
    const neighbors = [];
    (data.edges || []).forEach(([a, b, weight]) => {
      const x = String(a), y = String(b);
      if (x === current && !path.includes(y)) neighbors.push({ id: y, weight });
      if (y === current && !path.includes(x)) neighbors.push({ id: x, weight });
    });
    const grid = make("div", "q-node-grid q-graph-node-grid");
    (data.nodes || []).forEach((id) => {
      const name = String(id);
      const isNeighbor = neighbors.some((n) => n.id === name);
      const b = button(faDigits(name), "q-node" + (name === current ? " current" : "") + (path.includes(name) ? " visited" : ""), () => chooseGraphNode(name));
      b.disabled = Q.busy || !isNeighbor;
      if (name === String(data.goal)) b.classList.add("goal");
      add(grid, b);
    });
    add(card, make("p", "q-muted", `گرهٔ فعلی: ${faDigits(current)} · انتخاب بعدی باید به آن وصل باشد.`));
    add(card, grid); add(Q.stage, card);
    if (path.length > 1) add(Q.stage, button("شروع دوبارهٔ مسیر", "q-button secondary", () => {
      Q.graph.path = [String(data.start)]; renderMode(); status("مسیر از نقطهٔ شروع پاک شد."); void persistUiState();
    }));
  }
  async function chooseGraphNode(id) {
    if (Q.busy || !Q.running) return;
    const path = Q.graph.path;
    const previousPath = path.slice();
    path.push(id);
    const response = { path: path.slice() };
    const result = await report(response);
    if (!result) {
      if (Q.graph.path === path && path[path.length - 1] === id) path.pop();
      renderMode();
      return;
    }
    if (!Q.running) return;
    if (result.full) return finishRound(response, false, "win");
    if (result.response_units < path.length - 1 || id === String(Q.data.goal)) {
      return wrongAction(response, () => { Q.graph.path = previousPath; }, "گرهٔ انتخاب‌شده در کوتاه‌ترین مسیر نیست؛ مسیر درست تا اینجا حفظ شد.");
    }
    renderMode();
    status(`مسیر · ${fa(path.length - 1)} یال`);
  }

  /* ---------- بازی ۵: پیمایش درخت ---------- */
  function renderTree() {
    const nodes = Q.data.nodes || [];
    Q.treeOrder ||= [];
    const card = panel(`ترتیب خواسته‌شده: ${Q.data.traversal || "پیمایش درخت"}. لمس گره‌ها را به‌ترتیب انجام بده؛ خط‌ها پیوند والد و فرزند را نشان می‌دهند.`);
    const maxDepth = Math.max(0, ...nodes.map((node) => Number(node.depth || 0)));
    const width = 1000, rowHeight = 88, top = 42;
    const height = top * 2 + maxDepth * rowHeight;
    const layers = Array.from({ length: maxDepth + 1 }, (_, depth) =>
      nodes.filter((node) => Number(node.depth || 0) === depth));
    const positions = new Map();
    layers.forEach((layer, depth) => layer.forEach((node, index) => {
      positions.set(node.id, { x: width * (index + 1) / (layer.length + 1), y: top + depth * rowHeight });
    }));
    const seen = new Set(Q.treeOrder);
    const visual = make("div", "q-tree-visual");
    visual.style.height = `${height}px`;
    visual.setAttribute("role", "group");
    visual.setAttribute("aria-label", "درخت دودویی با گره‌های قابل انتخاب و خط‌های اتصال آشکار");
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.setAttribute("preserveAspectRatio", "none");
    svg.setAttribute("aria-hidden", "true");
    svg.classList.add("q-tree-edges");
    nodes.forEach((node) => [node.left, node.right].forEach((childId) => {
      if (!childId) return;
      const parent = positions.get(node.id), child = positions.get(childId);
      if (!parent || !child) return;
      const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
      line.setAttribute("x1", parent.x); line.setAttribute("y1", parent.y + 18);
      line.setAttribute("x2", child.x); line.setAttribute("y2", child.y - 18);
      line.classList.add("q-tree-edge");
      if (seen.has(node.id) && seen.has(childId)) line.classList.add("visited");
      svg.appendChild(line);
    }));
    add(visual, svg);
    const nodeLayer = make("div", "q-tree-nodes");
    nodes.forEach((node) => {
      const at = Q.treeOrder.indexOf(node.id);
      const position = positions.get(node.id);
      const visibleNodeValue = faDigits(node.value);
      const b = button(visibleNodeValue, "q-node q-tree-node" + (at >= 0 ? " visited" : ""), () => chooseTreeNode(node.id));
      b.style.left = `${position.x / width * 100}%`;
      b.style.top = `${position.y}px`;
      b.disabled = at >= 0 || Q.busy;
      b.setAttribute("role", "treeitem");
      b.setAttribute("aria-level", String(Number(node.depth || 0) + 1));
      b.setAttribute("aria-label", at >= 0
        ? `گره ${visibleNodeValue}، جایگاه انتخاب ${fa(at + 1)}` : `گره ${visibleNodeValue} را انتخاب کن`);
      if (at >= 0) add(b, make("span", "q-tree-order", fa(at + 1)));
      add(nodeLayer, b);
    });
    add(visual, nodeLayer);
    add(card, visual);
    add(Q.stage, card);
  }
  async function chooseTreeNode(id) {
    if (Q.busy || !Q.running) return;
    Q.treeOrder.push(id);
    const response = { order: Q.treeOrder.slice() };
    const pendingCheck = report(response);
    // report sets Q.busy before its first await. Re-render immediately so all
    // remaining tree nodes visibly lock while the server checks the sequence.
    renderMode();
    const result = await pendingCheck;
    if (!result) {
      if (Q.treeOrder[Q.treeOrder.length - 1] === id) Q.treeOrder.pop();
      renderMode();
      return;
    }
    if (!Q.running) return;
    if (result.full) return finishRound(response, false, "win");
    if (result.response_units < Q.treeOrder.length) {
      return wrongAction(response, () => { Q.treeOrder = []; }, "گرهٔ بعدی درست نبود.");
    }
    renderMode();
    status(`${fa(Q.treeOrder.length)} گره از ${fa(result.total_units)} گره`);
  }

  /* ---------- بازی ۶: شبیه‌سازی پشته ---------- */
  function renderStack() {
    Q.stack ||= { opAt: 0, values: [], output: [] };
    const ops = Q.data.operations || [];
    const card = panel("عملیات را به‌ترتیب اجرا کن؛ هنگام POP عددی را که خارج می‌شود انتخاب کن.");
    const opRow = make("div", "q-edge-list");
    ops.forEach((op, index) => {
      const text = op.op === "push" ? `PUSH ${faDigits(op.value)}` : "POP";
      const chip = make("span", "q-edge" + (index === Q.stack.opAt ? " q-selectable" : ""), text);
      if (index < Q.stack.opAt) chip.classList.add("q-muted");
      add(opRow, chip);
    });
    add(card, opRow);
    add(card, make("p", "q-muted", `مهره‌های داخل ساختار: ${fa(Q.stack.values.length)} · خروجی ثبت‌شده: ${Q.stack.output.length ? Q.stack.output.map(faDigits).join("، ") : "—"}`));
    const current = ops[Q.stack.opAt];
    if (!current) {
      add(card, button("ثبت خروجی‌ها", "q-button", async () => {
        const response = { sequence: Q.stack.output.slice() };
        const result = await report(response);
        if (result?.full) finishRound(response, false, "win");
      }));
    } else if (current.op === "push") {
      add(card, button(`اجرای PUSH ${faDigits(current.value)}`, "q-button", () => {
        if (Q.busy) return;
        Q.stack.values.push(current.value); Q.stack.opAt++; renderMode(); void persistUiState();
      }));
    } else {
      const pool = make("div", "q-grid");
      (Q.data.values || []).forEach((value, index) => {
        const b = button("", "q-choice", () => chooseStackValue(value));
        add(b, make("span", "q-key", String.fromCharCode(65 + index)));
        add(b, make("code", "q-choice-text", String(value)));
        b.disabled = Q.busy;
        add(pool, b);
      });
      add(card, make("p", "q-muted", "چه عددی از بالای پشته بیرون می‌آید؟"));
      add(card, pool);
    }
    add(Q.stage, card);
  }
  async function chooseStackValue(value) {
    if (Q.busy || !Q.running) return;
    const previous = { opAt: Q.stack.opAt, values: Q.stack.values.slice(), output: Q.stack.output.slice() };
    Q.stack.output.push(String(value));
    Q.stack.values.pop(); Q.stack.opAt++;
    const response = { sequence: Q.stack.output.slice() };
    const result = await report(response);
    if (!result) { Q.stack = previous; renderMode(); return; }
    if (!Q.running) return;
    if (result.full) return finishRound(response, false, "win");
    if (result.response_units < Q.stack.output.length) {
      return wrongAction(response, () => { Q.stack = previous; }, "عدد انتخاب‌شده خروجی POP نبود؛ عملیات درست قبلی حفظ شد.");
    }
    renderMode();
  }

  /* ---------- بازی ۷: جایگزینی صفحه‌ها ---------- */
  function renderPaging() {
    Q.page ||= { at: 0, frames: [], fifo: [], victims: [] };
    const data = Q.data;
    const card = panel(`سیاست ${data.policy} · هر بار که قاب‌ها پرند، صفحهٔ قربانی را خودت انتخاب کن.`);
    const refs = make("div", "q-row");
    (data.references || []).forEach((value, index) => {
      const chip = make("span", "q-pill", String(value));
      if (index === Q.page.at) chip.classList.add("q-selectable");
      add(refs, chip);
    });
    add(card, refs);
    const page = data.references[Q.page.at];
    add(card, make("p", "q-prompt", page == null ? "همهٔ ارجاع‌ها بررسی شد." : `ارجاع فعلی: صفحهٔ ${page}`));
    const frames = make("div", "q-grid");
    for (let index = 0; index < data.capacity; index++) {
      const value = Q.page.frames[index];
      const frame = make("div", "q-frame" + (value != null ? " filled" : ""), value == null ? "خانهٔ خالی" : String(value));
      add(frames, frame);
    }
    add(card, frames);
    if (page != null) {
      if (Q.page.frames.includes(page)) {
        add(card, make("p", "q-muted", "برخورد حافظه‌ای؛ برای ثبت این گام ادامه بده."));
        add(card, button("ثبت برخورد", "q-button", advancePageHit));
      } else if (Q.page.frames.length < data.capacity) {
        add(card, make("p", "q-muted", "قاب خالی وجود دارد؛ صفحه را بارگذاری کن."));
        add(card, button(`بارگذاری صفحهٔ ${page}`, "q-button", loadPageIntoEmptyFrame));
      } else {
        add(card, make("p", "q-muted", "کدام صفحه باید از قاب خارج شود؟"));
        const victims = make("div", "q-grid");
        Q.page.frames.forEach((value) => add(victims, button(`حذف صفحهٔ ${value}`, "q-button secondary", () => choosePageVictim(value))));
        add(card, victims);
      }
    }
    add(Q.stage, card);
  }
  async function advancePageHit() {
    if (Q.busy || !Q.running) return;
    const page = Q.data.references[Q.page.at];
    if (Q.data.policy === "LRU") {
      Q.page.frames.splice(Q.page.frames.indexOf(page), 1); Q.page.frames.push(page);
    }
    Q.page.at++; await continuePaging();
  }
  async function loadPageIntoEmptyFrame() {
    if (Q.busy || !Q.running) return;
    const page = Q.data.references[Q.page.at];
    Q.page.frames.push(page); Q.page.fifo.push(page); Q.page.at++;
    await continuePaging();
  }
  async function choosePageVictim(victim) {
    if (Q.busy || !Q.running) return;
    const previous = { at: Q.page.at, frames: Q.page.frames.slice(), fifo: Q.page.fifo.slice(), victims: Q.page.victims.slice() };
    Q.page.victims.push(String(victim));
    const response = { victims: Q.page.victims.slice() };
    const result = await report(response);
    if (!result) {
      Q.page.victims.pop();
      renderMode();
      return;
    }
    if (!Q.running) return;
    if (result.response_units < Q.page.victims.length) {
      return wrongAction(response, () => { Q.page = previous; }, "صفحهٔ انتخاب‌شده قربانی درست نبود؛ قاب‌ها و انتخاب‌های درست قبلی حفظ شدند.");
    }
    const page = Q.data.references[Q.page.at];
    Q.page.frames.splice(Q.page.frames.indexOf(victim), 1);
    if (Q.data.policy === "FIFO" || Q.data.policy === "OPT") {
      const pos = Q.page.fifo.indexOf(victim);
      if (pos >= 0) Q.page.fifo.splice(pos, 1);
    }
    Q.page.frames.push(page); Q.page.fifo.push(page); Q.page.at++;
    await continuePaging(result);
  }
  async function continuePaging(verified = null) {
    if (Q.page.at >= Q.data.references.length) {
      const response = { victims: Q.page.victims.slice() };
      const result = verified || await report(response);
      if (result?.full) return finishRound(response, false, "win");
      if (Q.running && !Q.timeoutPending) status("اثر ارجاع‌ها کامل شد؛ نتیجه را دوباره بررسی کن.");
    }
    await persistUiState();
    renderMode(); updateHud();
  }

  /* ---------- بازی ۸: رمزگشایی هافمن ---------- */
  function resetHuffman() { Q.huffman = { text: "", consumed: 0 }; }
  function renderHuffman() {
    Q.huffman ||= { text: "", consumed: 0 };
    const card = panel("از جدول کد برای خواندن رشتهٔ بیتی استفاده کن؛ هر بار یک نویسه انتخاب کن.");
    const table = make("div", "q-row");
    Object.entries(Q.data.codes || {}).forEach(([letter, code]) => add(table, make("span", "q-pill", `${letter} = ${code}`)));
    add(card, table);
    const bits = make("div", "q-bits");
    (Q.data.bits || "").split("").forEach((bit, index) => {
      const item = make("span", "q-bit" + (index < Q.huffman.consumed ? " used" : "") + (index === Q.huffman.consumed ? " current" : ""), bit);
      add(bits, item);
    });
    add(card, bits);
    add(card, make("p", "q-muted", `متن بازسازی‌شده: ${Q.huffman.text || "—"}`));
    const choices = make("div", "q-grid");
    Object.keys(Q.data.codes || {}).forEach((letter, index) => {
      const b = button("", "q-choice", () => chooseHuffman(letter));
      add(b, make("span", "q-key", String.fromCharCode(65 + index)));
      add(b, make("code", "q-choice-text", letter)); b.disabled = Q.busy || Q.huffman.consumed >= Q.data.bits.length;
      add(choices, b);
    });
    add(card, choices); add(Q.stage, card);
  }
  async function chooseHuffman(letter) {
    if (Q.busy || !Q.running || Q.huffman.consumed >= Q.data.bits.length) return;
    const previous = { text: Q.huffman.text, consumed: Q.huffman.consumed };
    Q.huffman.text += letter;
    Q.huffman.consumed += String(Q.data.codes[letter] || "").length;
    const response = { text: Q.huffman.text };
    const result = await report(response);
    if (!result) { Q.huffman = previous; renderMode(); return; }
    if (!Q.running) return;
    if (result.full) return finishRound(response, false, "win");
    if (result.response_units < Q.huffman.text.length || Q.huffman.consumed > Q.data.bits.length) {
      return wrongAction(response, resetHuffman, "رمز این نویسه با رشتهٔ بیت تطبیق نداشت.");
    }
    renderMode();
    if (Q.huffman.consumed === Q.data.bits.length) status("بیت‌ها تمام شدند؛ پاسخ را بررسی می‌کنم.");
  }

  /* ---------- بازی ۹: ماشین حالت متناهی ---------- */
  function resetDfa() { Q.dfa = { at: 0, state: Q.data.start, states: [] }; }
  function renderDfa() {
    Q.dfa ||= { at: 0, state: Q.data.start, states: [] };
    const dfa = Q.data;
    const card = panel("برای هر بیت، حالت بعدی را انتخاب کن؛ در پایان بگو رشته پذیرفته می‌شود یا نه.");
    const bits = make("div", "q-bits");
    dfa.input.split("").forEach((bit, index) => add(bits, make("span", "q-bit" + (index < Q.dfa.at ? " used" : "") + (index === Q.dfa.at ? " current" : ""), bit)));
    add(card, bits);
    add(card, make("p", "q-pill", `حالت فعلی: ${Q.dfa.state} · آغاز: ${dfa.start} · پذیرنده: ${(dfa.accepting || []).join("، ")}`));
    const transitionList = make("div", "q-edge-list");
    Object.entries(dfa.transitions || {}).forEach(([from, row]) => Object.entries(row).forEach(([symbol, to]) => {
      add(transitionList, make("span", "q-edge", `${from} —${symbol}→ ${to}`));
    }));
    add(card, transitionList);
    const grid = make("div", "q-node-grid q-dfa-node-grid");
    (dfa.states || []).forEach((state) => {
      const b = button(state, "q-node" + (state === Q.dfa.state ? " current" : ""), () => chooseDfaState(state));
      b.disabled = Q.busy || Q.dfa.at >= dfa.input.length;
      add(grid, b);
    });
    add(card, grid); add(Q.stage, card);
  }
  async function chooseDfaState(next) {
    if (Q.busy || !Q.running || Q.dfa.at >= Q.data.input.length) return;
    const symbol = Q.data.input[Q.dfa.at];
    const expected = String(Q.data.transitions?.[Q.dfa.state]?.[symbol] ?? "");
    const previous = { at: Q.dfa.at, state: Q.dfa.state, states: Q.dfa.states.slice() };
    Q.dfa.states.push(String(next)); Q.dfa.at++;
    const accepted = (Q.data.accepting || []).includes(String(next));
    const response = { states: Q.dfa.states.slice(), accepted };
    const result = await report(response);
    if (!result) { Q.dfa = previous; renderMode(); return; }
    if (!Q.running) return;
    if (String(next) !== expected) return wrongAction(response, resetDfa, "حالت بعدی با یال DFA هماهنگ نبود.");
    Q.dfa.state = String(next);
    if (Q.dfa.at >= Q.data.input.length) {
      if (result.full) return finishRound(response, false, "win");
      const finalResponse = { states: Q.dfa.states.slice(), accepted: (Q.data.accepting || []).includes(Q.dfa.state) };
      const final = await report(finalResponse);
      if (final?.full) return finishRound(finalResponse, false, "win");
      return wrongAction(finalResponse, resetDfa, "رشته در پایان روی حالت درست قرار نگرفت.");
    }
    await persistUiState();
    renderMode();
  }

  /* ---------- بازی ۱۰: مرتب‌سازی زنده ---------- */
  function firstSortLiveInversion() {
    return Q.values.findIndex((value, index) => index < Q.values.length - 1 && value > Q.values[index + 1]);
  }
  function renderSortLive() {
    Q.values ||= (Q.data.values || []).map(Number);
    Q.selectedBar ??= null;
    const inversion = firstSortLiveInversion();
    const sorted = inversion < 0;
    const card = panel("آرایه را از چپ به راست صعودی مرتب کن؛ برای هر حرکت، دو خانهٔ مجاور را انتخاب کن.");
    const bars = make("div", "q-bar-chart");
    bars.dir = "ltr";
    bars.setAttribute("role", "group");
    bars.setAttribute("aria-label", "آرایهٔ عددی، از خانهٔ چپ به راست");
    const max = Math.max(1, ...Q.values);
    Q.values.forEach((value, index) => {
      const classes = ["q-bar"];
      if (Q.selectedBar === index) classes.push("selected");
      if (sorted) classes.push("sorted");
      if (!sorted && (index === inversion || index === inversion + 1)) classes.push("guide");
      const b = button(fa(value), classes.join(" "), () => chooseSortBar(index));
      b.style.height = `${Math.max(22, 28 + value / max * 68)}%`;
      b.setAttribute("aria-label", `جایگاه ${fa(index + 1)} از چپ، مقدار ${fa(value)}`);
      b.dataset.index = String(index);
      b.disabled = Q.busy;
      add(bars, b);
    });
    add(card, bars);
    const guide = make("p", "q-muted q-sortlive-guide");
    guide.setAttribute("role", "status");
    guide.setAttribute("aria-live", "polite");
    if (Q.selectedBar != null) {
      const left = Q.selectedBar > 0 ? Q.selectedBar - 1 : -1;
      const right = Q.selectedBar + 1 < Q.values.length ? Q.selectedBar + 1 : -1;
      const suggested = [left, right].find((neighbor) => neighbor >= 0
        && Q.values[Math.min(neighbor, Q.selectedBar)] > Q.values[Math.max(neighbor, Q.selectedBar)]);
      guide.textContent = suggested >= 0
        ? `خانهٔ ${fa(Q.selectedBar + 1)} انتخاب شد؛ خانهٔ ${fa(suggested + 1)} کناری را هم انتخاب کن تا عدد بزرگ‌تر به راست برود.`
        : `خانهٔ ${fa(Q.selectedBar + 1)} انتخاب شد؛ حالا یکی از دو خانهٔ مجاورش را انتخاب کن. خانهٔ چپ باید کوچک‌تر یا مساوی خانهٔ راست باشد.`;
    } else if (sorted) {
      guide.textContent = "آرایه از چپ به راست مرتب است؛ برای ثبت پاسخ، «ثبت آرایه» را بزن.";
    } else {
      guide.textContent = `آرایه هنوز مرتب نیست؛ اولین جفت نامرتب خانه‌های ${fa(inversion + 1)} و ${fa(inversion + 2)} از چپ است (${fa(Q.values[inversion])}، ${fa(Q.values[inversion + 1])}). عدد بزرگ‌تر باید به راست برود.`;
    }
    add(card, guide);
    add(card, button("ثبت آرایه", "q-button", submitSortLive));
    add(Q.stage, card);
  }
  async function submitSortLive() {
    if (Q.busy || !Q.running) return;
    const response = { values: Q.values.slice() };
    const result = await report(response);
    if (!result || !Q.running) return;
    if (result.full) return finishRound(response, false, "win");
    status("آرایه هنوز مرتب نشده؛ جابه‌جایی خانه‌های مجاور را ادامه بده و دوباره ثبت کن.");
  }
  async function chooseSortBar(index) {
    if (Q.busy || !Q.running) return;
    if (Q.selectedBar == null) { Q.selectedBar = index; renderMode(); void persistUiState(); return; }
    const first = Q.selectedBar; Q.selectedBar = null;
    if (Math.abs(first - index) !== 1) {
      Q.selectedBar = index; renderMode(); status("فقط دو خانهٔ مجاور را جابه‌جا کن؛ ترتیب از چپ به راست خوانده می‌شود.");
      void persistUiState(); return;
    }
    [Q.values[first], Q.values[index]] = [Q.values[index], Q.values[first]];
    const response = { values: Q.values.slice() };
    const result = await report(response);
    if (!result) {
      [Q.values[first], Q.values[index]] = [Q.values[index], Q.values[first]];
      renderMode();
      return;
    }
    if (!Q.running) return;
    if (result.full) return finishRound(response, false, "win");
    renderMode();
  }

  /* ---------- بازی ۱۱: کوله‌پشتی ۰/۱ ---------- */
  function renderKnapsack() {
    Q.knapsack ||= { selected: new Set() };
    const data = Q.data;
    const selectedItems = data.items.filter((item) => Q.knapsack.selected.has(String(item.id)));
    const weight = selectedItems.reduce((sum, item) => sum + Number(item.weight), 0);
    const value = selectedItems.reduce((sum, item) => sum + Number(item.value), 0);
    const card = panel(`ظرفیت کوله: ${fa(data.capacity)} · ارزش را بیشینه کن، بدون عبور از ظرفیت.`);
    const facts = make("div", "q-row");
    add(facts, make("span", "q-pill", `وزن ${fa(weight)} / ${fa(data.capacity)}`));
    add(facts, make("span", "q-pill", `ارزش ${fa(value)}`)); add(card, facts);
    const grid = make("div", "q-grid");
    data.items.forEach((item) => {
      const id = String(item.id), chosen = Q.knapsack.selected.has(id);
      const b = button("", "q-item" + (chosen ? " selected" : ""), () => {
        if (Q.busy) return;
        if (chosen) Q.knapsack.selected.delete(id); else Q.knapsack.selected.add(id);
        renderMode();
        void persistUiState();
      });
      b.style.display = "grid"; b.style.gridTemplateColumns = "1fr";
      add(b, make("b", "", item.name));
      add(b, make("span", "q-muted", `وزن ${fa(item.weight)} · ارزش ${fa(item.value)}`));
      add(grid, b);
    });
    add(card, grid);
    const submit = button("ثبت ترکیب کوله", "q-button", submitKnapsack);
    submit.disabled = Q.busy || weight > Number(data.capacity);
    add(card, submit);
    if (weight > Number(data.capacity)) add(card, make("p", "q-error", "وزن انتخاب‌شده از ظرفیت بیشتر است."));
    add(Q.stage, card);
  }
  async function submitKnapsack() {
    const selected = [...Q.knapsack.selected];
    const response = { selected };
    const result = await report(response);
    if (!result || !Q.running) return;
    if (result.full) return finishRound(response, false, "win");
    status("این ترکیب داخل ظرفیت است؛ اگر ارزش بیشتری می‌خواهی، آیتم‌ها را تغییر بده.");
    renderMode();
  }

  /* ---------- بازی ۱۲: پل‌های کونیگزبرگ ---------- */
  function renderKonigsberg() {
    Q.konigsberg ||= { odd: new Set(), possible: false };
    const data = Q.data;
    const card = panel("گره‌های با درجهٔ فرد را انتخاب کن و تعیین کن آیا مسیر اویلری وجود دارد.");
    const edges = make("div", "q-edge-list");
    data.edges.forEach(([a, b], index) => add(edges, make("span", "q-edge", `پل ${fa(index + 1)} · ${faDigits(a)}—${faDigits(b)}`)));
    add(card, edges);
    const nodes = make("div", "q-node-grid");
    data.nodes.forEach((id) => {
      const chosen = Q.konigsberg.odd.has(String(id));
      const b = button(faDigits(id), "q-node" + (chosen ? " q-selectable" : ""), () => {
        if (Q.busy) return;
        if (chosen) Q.konigsberg.odd.delete(String(id)); else Q.konigsberg.odd.add(String(id));
        renderMode();
        void persistUiState();
      });
      b.setAttribute("aria-pressed", String(chosen));
      b.disabled = Q.busy; add(nodes, b);
    });
    add(card, make("p", "q-prompt", "مسیر اویلری ممکن است؟"));
    const toggle = make("div", "q-toggle");
    [true, false].forEach((value) => {
      const b = button(value ? "بله، ممکن است" : "نه، ممکن نیست", Q.konigsberg.possible === value ? "on" : "", () => {
        if (Q.busy || !Q.running) return;
        Q.konigsberg.possible = value; renderMode(); void persistUiState();
      });
      b.disabled = Q.busy;
      if (Q.konigsberg.possible === value) b.classList.add("on");
      add(toggle, b);
    });
    add(card, toggle); add(card, nodes);
    add(card, button("ثبت پاسخ", "q-button", submitKonigsberg));
    add(Q.stage, card);
  }
  async function submitKonigsberg() {
    if (Q.busy || !Q.running) return;
    const response = { odd: [...Q.konigsberg.odd], possible: Q.konigsberg.possible };
    const result = await report(response);
    if (!result || !Q.running) return;
    if (result.full) return finishRound(response, false, "win");
    return wrongAction(response, null, "پاسخ نادرست بود؛ گره‌های با درجهٔ فرد یا امکان وجود مسیر اویلری درست تشخیص داده نشده است.");
  }

  /* ---------- بازی ۱۳: زمان‌بندی وزن‌دار ---------- */
  function renderSchedule() {
    Q.schedule ||= { selected: new Set() };
    const data = Q.data;
    const jobs = data.jobs || [];
    const maxTime = Math.max(1, ...jobs.map((job) => Number(job.end)));
    const chosen = jobs.filter((job) => Q.schedule.selected.has(String(job.id)));
    const totalValue = chosen.reduce((sum, job) => sum + Number(job.value), 0);
    const card = panel("کارهای بدون هم‌پوشانی را انتخاب کن تا مجموع ارزش بیشینه شود.");
    add(card, make("div", "q-pill", `ارزش انتخاب‌ها: ${fa(totalValue)}`));
    const list = make("div", "q-timeline");
    jobs.forEach((job) => {
      const id = String(job.id), selected = Q.schedule.selected.has(id);
      const row = button("", "q-job" + (selected ? " selected" : ""), () => {
        if (Q.busy) return;
        if (selected) Q.schedule.selected.delete(id); else Q.schedule.selected.add(id);
        renderMode();
        void persistUiState();
      });
      add(row, make("b", "", `کار ${job.name} · ${fa(job.start)} تا ${fa(job.end)}`));
      add(row, make("span", "q-pill", `ارزش ${fa(job.value)}`));
      const track = make("span", "q-job-track");
      const bar = make("i");
      bar.style.marginInlineStart = `${100 * Number(job.start) / maxTime}%`;
      bar.style.width = `${Math.max(3, 100 * (Number(job.end) - Number(job.start)) / maxTime)}%`;
      add(track, bar); add(row, track); add(list, row);
    });
    add(card, list); add(card, button("ثبت زمان‌بندی", "q-button", submitSchedule)); add(Q.stage, card);
  }
  async function submitSchedule() {
    const selected = [...Q.schedule.selected];
    const response = { selected };
    const jobs = new Map(Q.data.jobs.map((job) => [String(job.id), job]));
    const ordered = selected.map((id) => jobs.get(id)).filter(Boolean).sort((a, b) => a.start - b.start);
    if (ordered.some((job, index) => index && Number(ordered[index - 1].end) > Number(job.start))) {
      status("دو کار هم‌زمان انتخاب شده‌اند؛ برنامه را اصلاح کن."); return;
    }
    const result = await report(response);
    if (!result || !Q.running) return;
    if (result.full) return finishRound(response, false, "win");
    status("این برنامه سازگار است، اما هنوز بهترین ارزش را ندارد؛ زمان‌بندی را تغییر بده.");
  }

  function renderMode() {
    if (!Q.stage || !Q.game) return;
    Q.stage.replaceChildren();
    updateTitle();
    if (isPracticeChoiceMode(Q.game.mode)) return renderChoices();
    switch (Q.game.mode) {
      case "sort": return renderSort();
      case "predict": case "flash": case "math": case "trivia": return renderChoices();
      case "graph": return renderGraph();
      case "tree": return renderTree();
      case "stack": return renderStack();
      case "paging": return renderPaging();
      case "huffman": return renderHuffman();
      case "dfa": return renderDfa();
      case "sortlive": return renderSortLive();
      case "knapsack": return renderKnapsack();
      case "konigsberg": return renderKonigsberg();
      case "schedule": return renderSchedule();
      default: add(Q.stage, make("div", "q-error", "این بازی در رابط کاربری تعریف نشده است."));
    }
  }

  let attached = false;
  function attach() {
    if (attached) return;
    attached = true;
    const go = $("btn-go");
    if (go) go.onclick = startFromReady;
    const readyBack = $("btn-ready-back");
    if (readyBack) readyBack.onclick = backFromReady;
    const quit = $("btn-quit");
    if (quit) quit.onclick = quitRound;
    const finish = $("btn-end-round");
    if (finish) finish.onclick = finishByChoice;
    ["btn-next-vol", "btn-lose-next"].forEach((id) => { if ($(id)) $(id).onclick = () => continueOrReturn(id === "btn-next-vol" ? "win" : "lose"); });
    ["btn-stop-contest-win", "btn-stop-contest-lose"].forEach((id) => {
      const element = $(id);
      if (element) element.onclick = () => stopContest(id.endsWith("win") ? "win" : "lose");
    });
    ["btn-to-board", "btn-lose-board"].forEach((id) => {
      const element = $(id);
      if (element) element.onclick = () => { window.ov?.("ov-win", false); window.ov?.("ov-lose", false); window.show?.("scr-board"); };
    });
    if ($("btn-lose-show")) $("btn-lose-show").style.display = "none";
    if ($("btn-pause")) $("btn-pause").style.display = "none";
    if ($("btn-skip")) $("btn-skip").style.display = "none";
    if ($("btn-output")) $("btn-output").style.display = "none";
    window.newRound = newRound;
    window.PTGContinueGame = continueOrReturn;
    document.addEventListener("keydown", (event) => {
      const ready = $("ov-ready");
      if (!Q.running) {
        if (!ready?.classList.contains("on")) return;
        if (event.key === "Escape") {
          event.preventDefault(); event.stopImmediatePropagation();
          backFromReady();
          return;
        }
        if (event.key === "Tab") {
          const focusable = [...ready.querySelectorAll("button:not([disabled]),a[href],input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex='-1'])")];
          if (!focusable.length) return;
          const first = focusable[0], last = focusable[focusable.length - 1];
          if (event.shiftKey && (document.activeElement === first || !ready.contains(document.activeElement))) {
            event.preventDefault(); last.focus();
          } else if (!event.shiftKey && (document.activeElement === last || !ready.contains(document.activeElement))) {
            event.preventDefault(); first.focus();
          }
        }
        return;
      }
      const tag = String(event.target?.tagName || "").toLowerCase();
      if (tag === "input" || tag === "textarea" || tag === "select") return;
      const sortRow = event.target instanceof Element ? event.target.closest("#ptg-quiz .q-item") : null;
      if (sortRow && (event.key === "Enter" || event.key === " ")) {
        event.preventDefault(); event.stopImmediatePropagation();
        sortRow.click();
        return;
      }
      if (event.key === "Escape" || event.key === " ") {
        event.preventDefault(); event.stopImmediatePropagation();
        return;
      }
      if (isChoiceMode(Q.game?.mode) && /^[1-4]$/.test(event.key)) {
        const choice = Q.data.choices?.[Number(event.key) - 1];
        if (choice && !Q.eliminated.has(choice.id)) {
          event.preventDefault(); event.stopImmediatePropagation(); submitChoice(choice.id);
        }
      }
    }, true);
    if (window.S) window.S.mode = "ptg-online";
  }

  window.PTGQuizClient = {
    attach, newRound, resumeRound, startPractice, resumePractice,
    resumeFinishedResult, showPendingFinishRecovery, clearRoundDisplay,
    isPracticeActive: () => Q.practice,
  };
  window.newRound = newRound;
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", attach, { once: true });
  else attach();
})();
