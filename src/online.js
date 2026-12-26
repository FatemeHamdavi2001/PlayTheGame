/* ============================================================
   PTG ONLINE — لایهٔ اتصال بازی به سرور (PQ1)
   ────────────────────────────────────────────────────────────
   • هر کلیک را سرور تأیید می‌کند (کلاینت خطِ بعدی را نمی‌داند)
   • امتیاز سمت سرور حساب می‌شود
   • درخواست پایان دور تا تأیید سرور امن نگه داشته و پس از reload بازیابی می‌شود
   • خطای اتصال هرگز به‌عنوان برد ثبت‌شدهٔ قلابی نمایش داده نمی‌شود
   ============================================================ */
(() => {
  "use strict";

  const API = (location.protocol === "http:" || location.protocol === "https:") ? location.origin : "";
  const PLAYER_SESSION_KEYS = ["player", "name", "sid", "un", "major"];
  function hideInitialBootScreen() {
    document.getElementById("ptg-boot-screen")?.remove();
    document.body?.classList.remove("auth-pending");
  }
  const toPersianDigits = value => String(value ?? "").replace(/[0-9]/g, digit => "۰۱۲۳۴۵۶۷۸۹"[Number(digit)]);
  const faNumber = (value, options) => Number(value || 0).toLocaleString("fa-IR", options);
  const THEME_KEY = "ptg.theme";
  const ICONS = {
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"/>',
    moon: '<path d="M20.2 15.1A8.5 8.5 0 0 1 8.9 3.8 8.7 8.7 0 1 0 20.2 15.1Z"/><path d="M16.5 4.5v3m-1.5-1.5h3"/>',
    palette: '<path d="M12 3a9 9 0 1 0 0 18h1.2a1.8 1.8 0 0 0 1.2-3.1 1.6 1.6 0 0 1 1.1-2.8H18a3 3 0 0 0 3-3C21 7 17 3 12 3Z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10" cy="7.5" r="1"/><circle cx="15" cy="7.5" r="1"/><circle cx="17" cy="11" r="1"/>',
    person: '<circle cx="12" cy="8" r="3.5"/><path d="M4.5 21a7.5 7.5 0 0 1 15 0"/>',
    board: '<path d="M7 3h10v5a5 5 0 0 1-10 0zM7 5H3v2a5 5 0 0 0 5 5m9-7h4v2a5 5 0 0 1-5 5m-4 3v5m-4 1h8"/>',
    feedback: '<path d="M20 11.5a7.5 7.5 0 0 1-7.5 7.5H6l-3 2v-6.5A7.5 7.5 0 1 1 20 11.5Z"/><path d="M8 11h.01M12 11h.01M16 11h.01"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    chart: '<path d="M4 19V9m5 10V5m5 14v-7m5 7V3"/>',
    code: '<path d="m8 7-5 5 5 5m8-10 5 5-5 5m-3-12-2 14"/>',
    play: '<path d="m8 5 11 7-11 7z"/>',
    arrowBack: '<path d="m10 15-5-5 5-5M5 10h8a6 6 0 0 1 6 6v2"/>',
    gamepad: '<path d="M7 9h10a4 4 0 0 1 3.8 5.2l-1 3.4a2 2 0 0 1-3.2 1l-2.2-1.7h-4.8l-2.2 1.7a2 2 0 0 1-3.2-1l-1-3.4A4 4 0 0 1 7 9Z"/><path d="M8 12v4m-2-2h4m6-1h.01M18 15h.01"/>',
    brain: '<path d="M12 5.2a3.2 3.2 0 0 0-5.8 1.9A3.5 3.5 0 0 0 5 13a3.3 3.3 0 0 0 3 5.6c.8 1.5 2.4 2.1 4 1.3V5.2Z"/><path d="M12 5.2a3.2 3.2 0 0 1 5.8 1.9A3.5 3.5 0 0 1 19 13a3.3 3.3 0 0 1-3 5.6c-.8 1.5-2.4 2.1-4 1.3M8 9c1.5 0 2.2.8 2.2 2M16 9c-1.5 0-2.2.8-2.2 2M8.5 15c1.2-.2 2.4.4 2.7 1.6m4.3-1.6c-1.2-.2-2.4.4-2.7 1.6"/>',
    tree: '<path d="M12 3 5 11h4l-3 5h12l-3-5h4l-7-8Zm0 13v5m-4 0h8"/>',
    book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21V5.5Zm0 0V21m4-14h8m-8 4h8"/>',
    target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
    gift: '<path d="M3 10h18v11H3zM2 6h20v4H2zM12 6v15m0-15H8.8a2.3 2.3 0 1 1 2.3-2.3V6Zm0 0h3.2a2.3 2.3 0 1 0-2.3-2.3V6Z"/>',
    star: '<path d="m12 3 2.7 5.5 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1-4.4-4.3 6.1-.9L12 3Z"/>',
    diamond: '<path d="M6 3h12l4 7-10 11L2 10l4-7Z"/><path d="M2 10h20M6 3l3 7 3 11 3-11 3-7"/>',
    cake: '<path d="M4 11h16v10H4zM3 21h18M7 11V8m5 3V6m5 5V8"/><path d="M4 8a3 3 0 0 1 5-2 3 3 0 0 1 6 0 3 3 0 0 1 5 2c0 2-2 3-4 3H8c-2 0-4-1-4-3Z"/>',
    award: '<circle cx="12" cy="8" r="5"/><path d="m8.5 12-1 9 4.5-2.5 4.5 2.5-1-9"/>',
    crown: '<path d="m3 7 4.2 3.1L12 4l4.8 6.1L21 7l-2 12H5L3 7Z"/><path d="M7 15h10"/>',
    telescope: '<path d="m4 13 10.7-7.6 3.4 4.8L7.4 17.8 4 13Z"/><path d="m12.2 11.2 3.2 4.5m-5.5 1.4-2.4 3.3m6.4-6 4.2 1.2"/><circle cx="19.4" cy="5" r="2.2"/>',
    bookmark: '<path d="M6 4.5A1.5 1.5 0 0 1 7.5 3h9A1.5 1.5 0 0 1 18 4.5V21l-6-4-6 4V4.5Z"/><path d="M9 7h6m-6 3h6"/>',
    shield: '<path d="M12 3 20 6v5c0 5-3.4 8.4-8 10-4.6-1.6-8-5-8-10V6l8-3Z"/><path d="m9 12 2 2 4-4"/>',
    spark: '<path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Zm7 12 .9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15Z"/>',
    leaf: '<path d="M20 4c-8 0-14 3.2-14 9a6 6 0 0 0 6 6c5.8 0 8-6.5 8-15Z"/><path d="M4 21c2.2-5.1 6.4-8.6 12-11"/>',
    orbit: '<circle cx="12" cy="12" r="2"/><ellipse cx="12" cy="12" rx="9" ry="4.5" transform="rotate(-35 12 12)"/><path d="M5 18.5 19 5.5"/>',
    flask: '<path d="M9 3h6m-5 0v6l-5.5 9.3A2.5 2.5 0 0 0 6.6 22h10.8a2.5 2.5 0 0 0 2.1-3.7L14 9V3m-5 12h6"/>',
    laptop: '<rect x="4" y="4" width="16" height="12" rx="1.5"/><path d="M2 20h20l-2-4H4l-2 4Z"/>',
    camera: '<path d="M4 7h3l1.5-2h7L17 7h3v13H4z"/><circle cx="12" cy="13" r="3.5"/>',
    eye: '<path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6-10-6-10-6Z"/><circle cx="12" cy="12" r="2.5"/>',
    eyeOff: '<path d="m3 3 18 18M10.6 6.2A10.9 10.9 0 0 1 12 6c6.5 0 10 6 10 6a17 17 0 0 1-3.1 3.7M6.2 6.2C3.5 7.8 2 12 2 12s3.5 6 10 6c1.2 0 2.3-.2 3.3-.6"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
    rocket: '<path d="M12 21c-2-2-2-5-2-7l2-3 2 3c0 2 0 5-2 7ZM12 3c3 2 5 5 5 9l-3 3h-4l-3-3c0-4 2-7 5-9Z"/><path d="m7 12-3 2-1 4 5-2m9-4 3 2 1 4-5-2"/>',
    paw: '<circle cx="7" cy="7" r="2"/><circle cx="12" cy="5" r="2"/><circle cx="17" cy="7" r="2"/><path d="M5 15c1.5-3 3.5-4 7-4s5.5 1 7 4c1.2 2.5-.5 5-3 5-1.2 0-2.5-.8-4-.8s-2.8.8-4 .8c-2.5 0-4.2-2.5-3-5Z"/>',
    bolt: '<path d="m13 2-9 12h7l-1 8 10-13h-7l1-7Z"/>',
    headphones: '<path d="M3 13v-1a9 9 0 0 1 18 0v1m-18 0v5a2 2 0 0 0 2 2h2v-8H5a2 2 0 0 0-2 1Zm18 0v5a2 2 0 0 1-2 2h-2v-8h2a2 2 0 0 1 2 1Z"/>',
    coffee: '<path d="M4 9h13v7a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4V9Zm13 2h2a2 2 0 0 1 0 4h-2M7 3v3m4-3v3m4-3v3"/>',
  };
  const ptgIcon = (name, className = "") => `<svg${className ? ` class="${className}"` : ""} viewBox="0 0 24 24" aria-hidden="true" focusable="false">${ICONS[name] || ICONS.spark}</svg>`;
  window.PTGIcon = ptgIcon;
  window.PTGIconHas = name => Object.prototype.hasOwnProperty.call(ICONS, name);

  const PTG_THEMES = [
    { id: "candy-robot", label: "Candy Robot" },
    { id: "mint-playground", label: "Mint Playground" },
    { id: "lavender-dream", label: "Lavender Dream" },
    { id: "sky-quest", label: "Sky Quest" },
    { id: "peach-soda", label: "Peach Soda" },
    { id: "forest-buddy", label: "Forest Buddy" },
    { id: "midnight-mascot", label: "Midnight Mascot" },
    { id: "royal-game", label: "Royal Game" },
    { id: "galaxy-violet", label: "Galaxy Violet" },
    { id: "night-emerald", label: "Night Emerald" },
    { id: "charcoal-rose", label: "Charcoal Rose" },
  ];
  const PTG_THEME_IDS = new Set(PTG_THEMES.map(theme => theme.id));
  const PTG_DARK_THEME_IDS = new Set(["midnight-mascot", "galaxy-violet", "night-emerald", "charcoal-rose"]);
  const PTG_THEME_COLORS = Object.freeze({
    "midnight-mascot": "#111827", "galaxy-violet": "#18152b",
    "night-emerald": "#102522", "charcoal-rose": "#211c23",
  });
  const PTG_THEME_ALIASES = Object.freeze({
    brand: "candy-robot", violet: "lavender-dream", ocean: "sky-quest",
    mint: "mint-playground", sunset: "peach-soda",
  });
  function normalizeSiteTheme(theme) {
    const value = String(theme || "");
    return PTG_THEME_IDS.has(value) ? value : (PTG_THEME_ALIASES[value] || "candy-robot");
  }
  function currentSiteTheme() {
    try {
      const saved = localStorage.getItem(THEME_KEY);
      if (saved) return normalizeSiteTheme(saved);
    } catch {}
    return normalizeSiteTheme(document.documentElement.dataset.ptgTheme);
  }
  function hasStoredThemePreference() {
    try {
      const saved = localStorage.getItem(THEME_KEY);
      return PTG_THEME_IDS.has(saved) || Object.prototype.hasOwnProperty.call(PTG_THEME_ALIASES, saved);
    } catch { return false; }
  }
  function applySiteTheme(theme, persist = true) {
    const selected = normalizeSiteTheme(theme);
    const appearance = PTG_DARK_THEME_IDS.has(selected) ? "dark" : "light";
    document.documentElement.dataset.ptgTheme = selected;
    document.documentElement.dataset.ptgAppearance = appearance;
    if (document.body) {
      document.body.dataset.ptgTheme = selected;
      document.body.dataset.ptgAppearance = appearance;
    }
    if (persist) {
      try {
        localStorage.setItem(THEME_KEY, selected);
        localStorage.setItem("ptg.appearance", appearance);
      } catch {}
    }
    document.querySelectorAll("[data-ptg-theme-select]").forEach(select => { select.value = selected; });
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = PTG_THEME_COLORS[selected] || "#fff8fc";
    return selected;
  }
  function createThemeControl() {
    const picker = document.createElement("div");
    picker.className = "ptg-theme-picker";
    picker.innerHTML = `${ptgIcon("palette")}<span class="ptg-theme-label">تم</span><span class="ptg-theme-swatch" aria-hidden="true"></span>`;
    const choice = document.createElement("div");
    choice.dataset.ptgChoice = "true";
    choice.dataset.ptgThemeSelect = "true";
    choice.dataset.label = "انتخاب یکی از یازده تم رنگی";
    choice.dataset.value = currentSiteTheme();
    choice.title = "رنگ‌بندی همهٔ بخش‌های سایت";
    choice.dir = "ltr";
    picker.append(choice);
    window.PTGChoiceControl?.enhance(choice, {
      options: PTG_THEMES.map(theme => [theme.id, theme.label]),
      value: currentSiteTheme(),
    });
    picker.querySelector(".ptg-theme-label")?.addEventListener("click", () => {
      choice.querySelector(".ptg-choice-trigger")?.focus({ preventScroll: true });
      choice.open?.();
    });
    return picker;
  }
  const robotSvg = (className = "", options = {}) => window.PTGMascotSvg?.(className, options) || "";
  const authRobotSvg = () => robotSvg("ptg-robot-access ptg-auth-robot", {
    pose: "wave", prop: "none", section: "auth",
  });
  function installAuthMascot(el) {
    const robot = el.querySelector(".ptg-auth-robot");
    if (!robot) return null;
    const passwordInputs = [...el.querySelectorAll("#in-pass, #su-pass")];
    const basePose = robot.dataset.poseBase || "wave";
    let focusResetTimer = 0;
    let celebrationTimer = 0;
    let thoughtTimer = 0;
    let cleaned = false;

    const isSignupField = target => target instanceof Element
      && !!target.closest("#pane-signup")
      && target.matches('input:not([type="password"]), textarea');
    const restorePose = () => {
      if (cleaned || robot.dataset.passwordActive === "true") return;
      robot.dataset.thinking = "false";
      robot.dataset.pose = basePose;
      robot.dataset.expression = "neutral";
    };
    const showThinking = () => {
      if (cleaned || robot.dataset.passwordActive === "true") return;
      window.clearTimeout(focusResetTimer);
      window.clearTimeout(thoughtTimer);
      focusResetTimer = 0;
      thoughtTimer = 0;
      robot.dataset.thinking = "true";
      robot.dataset.pose = "think";
      robot.dataset.expression = "thinking";
    };
    const onFocusIn = event => {
      if (passwordInputs.includes(event.target)) {
        window.clearTimeout(focusResetTimer);
        window.clearTimeout(thoughtTimer);
        focusResetTimer = thoughtTimer = 0;
        robot.dataset.thinking = "false";
        robot.dataset.pose = basePose;
        robot.dataset.expression = "neutral";
        robot.dataset.passwordActive = "true";
        robot.dataset.blink = "false";
        return;
      }
      if (isSignupField(event.target)) showThinking();
    };
    const onSignupEdit = event => {
      if (isSignupField(event.target)) showThinking();
    };
    const onFocusOut = event => {
      if (!passwordInputs.includes(event.target) && !isSignupField(event.target)) return;
      window.clearTimeout(focusResetTimer);
      focusResetTimer = window.setTimeout(() => {
        focusResetTimer = 0;
        if (cleaned) return;
        if (passwordInputs.includes(document.activeElement)) {
          robot.dataset.passwordActive = "true";
          return;
        }
        robot.dataset.passwordActive = "false";
        if (isSignupField(document.activeElement)) showThinking();
        else {
          window.clearTimeout(thoughtTimer);
          thoughtTimer = window.setTimeout(() => {
            thoughtTimer = 0;
            if (!isSignupField(document.activeElement) && !passwordInputs.includes(document.activeElement)) restorePose();
          }, 420);
        }
      }, 0);
    };
    const celebrate = () => {
      if (!robot.isConnected || cleaned) return Promise.resolve();
      window.clearTimeout(focusResetTimer);
      window.clearTimeout(thoughtTimer);
      window.clearTimeout(celebrationTimer);
      focusResetTimer = thoughtTimer = 0;
      robot.dataset.passwordActive = "false";
      robot.dataset.thinking = "false";
      robot.dataset.blink = "false";
      robot.dataset.expression = "happy";
      robot.dataset.pose = "celebrate";
      robot.dataset.celebrating = "true";
      return new Promise(resolve => {
        celebrationTimer = window.setTimeout(() => {
          celebrationTimer = 0;
          robot.dataset.celebrating = "false";
          robot.dataset.pose = basePose;
          robot.dataset.expression = "happy";
          resolve();
        }, 760);
      });
    };
    const cleanup = () => {
      if (cleaned) return;
      cleaned = true;
      window.clearTimeout(focusResetTimer);
      window.clearTimeout(thoughtTimer);
      window.clearTimeout(celebrationTimer);
      focusResetTimer = thoughtTimer = celebrationTimer = 0;
      el.removeEventListener("focusin", onFocusIn, true);
      el.removeEventListener("focusout", onFocusOut, true);
      el.removeEventListener("input", onSignupEdit, true);
      el.removeEventListener("change", onSignupEdit, true);
    };

    el.addEventListener("focusin", onFocusIn, true);
    el.addEventListener("focusout", onFocusOut, true);
    el.addEventListener("input", onSignupEdit, true);
    el.addEventListener("change", onSignupEdit, true);
    el._ptgCelebrateAuthMascot = celebrate;
    el._ptgCleanupAuthMascot = cleanup;
    return { celebrate, cleanup };
  }
  window.PTGRobotSvg = robotSvg;
  let lobbyEmblemSequence = 0;
  const LOBBY_EMBLEM_PLATES = {
    contest: {
      shell: "M44 4 78 17v29c0 24-13 42-34 53C23 88 10 70 10 46V17L44 4Z",
      inset: "M44 12 70 22v23c0 18-10 32-26 41-16-9-26-23-26-41V22l26-10Z",
      ornament: '<path d="M20 42c-4 4-5 10-3 15m51-15c4 4 5 10 3 15"/><circle cx="18" cy="61" r="1.8"/><circle cx="70" cy="61" r="1.8"/>',
    },
    "free-play": {
      shell: "M44 4 78 23v38L44 96 10 61V23L44 4Z",
      inset: "M44 13 70 28v30L44 85 18 58V28l26-15Z",
      ornament: '<path d="M21 68h13m20 0h13"/><circle cx="22" cy="43" r="1.8"/><circle cx="66" cy="43" r="1.8"/>',
    },
    learning: {
      shell: "M44 5 77 22v31c0 20-12 35-33 46C23 88 11 73 11 53V22L44 5Z",
      inset: "M44 14 69 27v26c0 15-9 27-25 36-16-9-25-21-25-36V27l25-13Z",
      ornament: '<path d="M20 68h17m14 0h17M44 66v6"/>',
    },
    leaderboard: {
      shell: "M44 4 78 17v29c0 24-13 42-34 53C23 88 10 70 10 46V17L44 4Z",
      inset: "M44 12 70 22v23c0 18-10 32-26 41-16-9-26-23-26-41V22l26-10Z",
      ornament: '<path d="M22 72V64h6v8m5 0V58h6v14m5 0V62h6v10m5 0V55h6v17"/>',
    },
    badge: {
      shell: "M44 3 79 17v30c0 25-12 42-35 54C21 89 9 72 9 47V17L44 3Z",
      inset: "M44 12 71 23v24c0 18-10 32-27 41-17-9-27-23-27-41V23l27-11Z",
      ornament: '<path d="m34 75-2 16 12-7 12 7-2-16"/>',
    },
    empty: {
      shell: "M44 5 77 23v38L44 95 11 61V23L44 5Z",
      inset: "M44 14 69 28v29L44 84 19 57V28l25-14Z",
      ornament: '<ellipse cx="44" cy="48" rx="27" ry="14" transform="rotate(-28 44 48)"/><circle cx="67" cy="36" r="2.1"/>',
    },
  };
  const lobbyEmblemSvg = (name, variant = "badge") => {
    const plate = LOBBY_EMBLEM_PLATES[variant] || LOBBY_EMBLEM_PLATES.badge;
    const glyph = ICONS[name] || ICONS.spark;
    const modifier = LOBBY_EMBLEM_PLATES[variant] ? ` is-${variant}` : " is-badge";
    const id = `ptg-emblem-${++lobbyEmblemSequence}`;
    return `<svg class="ptg-lobby-emblem${modifier}" viewBox="0 0 88 100" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id="${id}-shell" x1="4" y1="2" x2="78" y2="96" gradientUnits="userSpaceOnUse">
          <stop class="ptg-emblem-stop-a" offset="0"/><stop class="ptg-emblem-stop-b" offset="1"/>
        </linearGradient>
        <linearGradient id="${id}-face" x1="14" y1="12" x2="72" y2="86" gradientUnits="userSpaceOnUse">
          <stop class="ptg-emblem-face-a" offset="0"/><stop class="ptg-emblem-face-b" offset="1"/>
        </linearGradient>
      </defs>
      <path class="ptg-emblem-shadow" d="${plate.shell}" transform="translate(0 2)"/>
      <path class="ptg-emblem-shell" d="${plate.shell}" fill="url(#${id}-shell)"/>
      <path class="ptg-emblem-inset" d="${plate.inset}" fill="url(#${id}-face)"/>
      <path class="ptg-emblem-inner-line" d="${plate.inset}"/>
      <path class="ptg-emblem-highlight" d="M18 22 44 12l25 9M18 30v14"/>
      <g class="ptg-lobby-emblem-glyph" transform="translate(29 34) scale(1.25)">${glyph}</g>
      <g class="ptg-emblem-ornament">${plate.ornament}</g>
      <path class="ptg-emblem-spark" d="m69 9 2 5 5 2-5 2-2 5-2-5-5-2 5-2 2-5Z"/>
      <circle class="ptg-emblem-node" cx="18" cy="68" r="2.2"/>
    </svg>`;
  };
  window.PTGLobbyEmblemSvg = lobbyEmblemSvg;
  const PTG_ARTWORK = Object.freeze({
    contest: `<ellipse class="pta-ground" cx="56" cy="92" rx="34" ry="5"/>
      <path class="pta-track" d="M20 78V39q0-8 8-8h11m45 0h8q8 0 8 8v39"/>
      <rect class="pta-panel" x="35" y="21" width="42" height="39" rx="11"/>
      <path class="pta-line" d="m49 34-6 6 6 6m14-12 6 6-6 6m-5-16-4 20"/>
      <path class="pta-line" d="M29 70h54M43 77v-8m26 8v-8"/>
      <circle class="pta-node" cx="20" cy="82" r="4"/><circle class="pta-node pta-node-alt" cx="92" cy="82" r="4"/>`,
    freePlay: `<path class="pta-halo" d="M56 9 70 15l12-2 7 11 11 7-2 13 6 12-7 11 2 13-13 4-9 10-13-4-12 4-8-10-13-4 2-13-7-11 6-12-2-13 11-7 7-11 12 2 13-6Z"/>
      <path class="pta-controller" d="M27 41q2-8 10-8h38q8 0 10 8l6 25q2 10-7 13-5 2-10-3l-7-7H45l-7 7q-5 5-10 3-9-3-7-13l6-25Z"/>
      <path class="pta-line" d="M39 47v14m-7-7h14"/><circle class="pta-node" cx="70" cy="49" r="3.5"/><circle class="pta-node-alt" cx="80" cy="58" r="3.5"/>
      <path class="pta-line pta-detail" d="M56 52h.1"/><circle class="pta-dot" cx="28" cy="84" r="2"/><circle class="pta-dot" cx="88" cy="28" r="2"/>`,
    learning: `<path class="pta-book" d="M16 25q19-8 40 4 21-12 40-4v54q-20-7-40 5-21-12-40-5V25Z"/>
      <path class="pta-page" d="M22 31q15-5 29 3v42q-15-8-29-3V31Zm68 0q-15-5-29 3v42q15-8 29-3V31Z"/>
      <path class="pta-line" d="M56 29v54m-28-41q10-3 18 1m-18 8q10-3 18 1m20-10q8-4 18-1m-18 10q8-4 18-1"/>
      <path class="pta-ribbon" d="M48 24q8 5 16 0v9q-8 5-16 0v-9Z"/><circle class="pta-node" cx="82" cy="17" r="4"/>`,
    leaderboard: `<ellipse class="pta-ground" cx="56" cy="96" rx="34" ry="5"/>
      <path class="pta-ribbon" d="m43 58-8 37 21-12 21 12-8-37"/>
      <path class="pta-empty-sheet" d="M34 17h44v16c0 18-9 30-22 37-13-7-22-19-22-37V17Z"/>
      <path class="pta-line" d="M34 27H22v8c0 11 8 18 18 18m32-26h18v8c0 11-8 18-18 18M56 70v13"/>
      <path class="pta-stand" d="M41 89h30m-25-6h20"/><circle class="pta-node" cx="56" cy="29" r="4"/>`,
    badge: `<path class="pta-ribbon" d="m38 58-7 35 25-14 25 14-7-35"/>
      <path class="pta-medal" d="M56 12c5 0 8 6 13 7 5 2 12-1 15 3 3 4 0 10 2 15 2 5 8 9 7 14-1 5-7 8-9 13-2 5 1 12-3 15-4 3-10 0-15 2-5 2-9 8-14 8s-9-6-14-8c-5-2-11 1-15-2-4-3-1-10-3-15-2-5-8-8-9-13-1-5 5-9 7-14 2-5-1-11 2-15 3-4 10-1 15-3 5-1 8-7 13-7Z"/>
      <circle class="pta-medal-face" cx="56" cy="47" r="22"/><path class="pta-stitch" d="M40 48q2-14 16-16 14 2 16 16-2 14-16 16-14-2-16-16Z"/>`,
    record: `<path class="pta-record-card" d="M19 18h74q6 0 6 6v56q0 6-6 6H19q-6 0-6-6V24q0-6 6-6Z"/>
      <path class="pta-gridline" d="M27 67h58M27 53h58M27 39h58"/>
      <path class="pta-line" d="m29 65 15-13 12 5 16-20 12 6"/><circle class="pta-node" cx="29" cy="65" r="3"/><circle class="pta-node-alt" cx="44" cy="52" r="3"/><circle class="pta-node" cx="56" cy="57" r="3"/><circle class="pta-node-alt" cx="72" cy="37" r="3"/>
      <path class="pta-line pta-detail" d="M69 37h7v7"/><path class="pta-stand" d="M47 87v7m18-7v7m-25 1h32"/>`,
    emptyBoard: `<ellipse class="pta-ground" cx="56" cy="94" rx="39" ry="6"/>
      <path class="pta-ribbon" d="m41 62-5 28 20-10 20 10-5-28"/>
      <path class="pta-empty-sheet" d="M34 19h44v17c0 16-9 27-22 33-13-6-22-17-22-33V19Z"/>
      <path class="pta-line" d="M34 29H22v9c0 11 8 18 17 18m39-27h12v9c0 11-8 18-17 18M56 69v14m-18 1h36"/>
      <path class="pta-line pta-detail" d="M49 86h14"/>
      <path class="pta-dot" d="m84 12 2 5 5 2-5 2-2 5-2-5-5-2 5-2 2-5Z"/><circle class="pta-node" cx="20" cy="71" r="3"/>`,
    emptyBadges: `<path class="pta-medal-empty" d="M56 17c5 0 8 5 13 7 4 2 11-1 14 3 3 4 0 9 2 14 2 5 7 8 7 13s-5 8-7 13c-2 5 1 10-2 14-3 4-10 1-14 3-5 2-8 7-13 7s-8-5-13-7c-4-2-11 1-14-3-3-4 0-9-2-14-2-5-7-8-7-13s5-8 7-13c2-5-1-10 2-14 3-4 10-1 14-3 5-2 8-7 13-7Z"/>
      <circle class="pta-medal-face" cx="56" cy="54" r="22"/><path class="pta-line pta-dash" d="M46 54h20m-10-10v20"/>
      <path class="pta-ribbon" d="m39 84-4 20 21-12 21 12-4-20"/>`,
    emptyRecords: `<path class="pta-empty-chart" d="M25 19h58q6 0 6 6v48q0 6-6 6H25q-6 0-6-6V25q0-6 6-6Z"/>
      <path class="pta-gridline" d="M29 61h50M29 47h50M29 33h50"/><path class="pta-line pta-dash" d="M32 61 45 51l11 5 14-17"/>
      <circle class="pta-node-soft" cx="71" cy="39" r="5"/><path class="pta-stand" d="M47 79v8m14-8v8m-23 1h32"/>
      <path class="pta-dot" d="m82 17 2.2 4.5 5 .8-3.6 3.5.9 5-4.5-2.4-4.5 2.4.9-5-3.6-3.5 5-.8 2.2-4.5Z"/>`,
  });
  const ptgArtworkSvg = (kind, detail = "") => {
    const safeKind = Object.prototype.hasOwnProperty.call(PTG_ARTWORK, kind) ? kind : "emptyBoard";
    const safeClass = safeKind.replace(/[^a-z0-9-]/gi, "");
    const glyph = typeof detail === "string" ? ICONS[detail] : "";
    const glyphMarkup = glyph
      ? `<g class="pta-glyph" transform="translate(44 35) scale(1)">${glyph}</g>` : "";
    return `<svg class="ptg-artwork ptg-artwork-${safeClass}" viewBox="0 0 112 112" aria-hidden="true" focusable="false">${PTG_ARTWORK[safeKind]}${glyphMarkup}</svg>`;
  };
  window.PTGArtworkSvg = ptgArtworkSvg;
  window.PTGTheme = {
    themes: PTG_THEMES.map(theme => ({ ...theme })),
    aliases: { ...PTG_THEME_ALIASES },
    normalize: normalizeSiteTheme,
    current: currentSiteTheme,
    hasStoredPreference: hasStoredThemePreference,
    apply: applySiteTheme,
    createControl: createThemeControl,
  };
  applySiteTheme(currentSiteTheme(), false);
  let themeSaveQueue = Promise.resolve();
  document.addEventListener("change", event => {
    const select = event.target.closest?.("[data-ptg-theme-select]");
    if (!select) return;
    const selected = applySiteTheme(select.value);
    window.dispatchEvent(new CustomEvent("ptg:profile-theme-state", { detail: { theme: selected } }));
    if (ON.playerToken) {
      themeSaveQueue = themeSaveQueue.catch(() => {}).then(() => api("/api/profile", {
        player_token: ON.playerToken, theme: selected,
      })).then(() => {
        window.dispatchEvent(new CustomEvent("ptg:profile-theme-state", { detail: { theme: selected, saved: true } }));
      }).catch(() => {
        window.dispatchEvent(new CustomEvent("ptg:profile-theme-state", { detail: { theme: selected, saved: false } }));
      });
    }
  });

  let passwordToggleSequence = 0;
  function installPasswordVisibilityControls(root = document) {
    root.querySelectorAll?.('input[type="password"]').forEach(input => {
      if (input.dataset.ptgPasswordVisibility === "ready") return;
      input.dataset.ptgPasswordVisibility = "ready";
      if (!input.id) input.id = `ptg-password-${++passwordToggleSequence}`;
      const wrapper = document.createElement("span");
      wrapper.className = "ptg-password-control";
      wrapper.dir = "ltr";
      const parent = input.parentNode;
      parent.insertBefore(wrapper, input);
      wrapper.append(input);
      const toggle = document.createElement("button");
      toggle.type = "button";
      toggle.className = "ptg-password-toggle";
      toggle.setAttribute("aria-controls", input.id);
      toggle.setAttribute("aria-pressed", "false");
      toggle.setAttribute("aria-label", "نمایش رمز عبور");
      toggle.title = "نمایش رمز عبور";
      toggle.innerHTML = ptgIcon("eye");
      toggle.addEventListener("keydown", event => {
        if (event.key === " " || event.code === "Space") event.stopPropagation();
      });
      const toggleVisibility = () => {
        const visible = input.type === "password";
        input.type = visible ? "text" : "password";
        toggle.setAttribute("aria-pressed", String(visible));
        toggle.setAttribute("aria-label", visible ? "پنهان کردن رمز عبور" : "نمایش رمز عبور");
        toggle.title = visible ? "پنهان کردن رمز عبور" : "نمایش رمز عبور";
        toggle.innerHTML = ptgIcon(visible ? "eyeOff" : "eye");
        input.focus({ preventScroll: true });
      };
      // Toggle on pointerdown for a responsive tap, then consume its matching click.
      let pointerActivation = false;
      let pointerActivationTimer = 0;
      toggle.addEventListener("pointerdown", event => {
        if (event.isPrimary === false || (event.button !== undefined && event.button !== 0)) return;
        event.preventDefault();
        event.stopPropagation();
        pointerActivation = true;
        clearTimeout(pointerActivationTimer);
        pointerActivationTimer = 0;
        toggleVisibility();
      });
      toggle.addEventListener("pointerup", () => {
        clearTimeout(pointerActivationTimer);
        pointerActivationTimer = window.setTimeout(() => {
          pointerActivation = false;
          pointerActivationTimer = 0;
        }, 1000);
      });
      toggle.addEventListener("pointercancel", () => {
        pointerActivation = false;
        clearTimeout(pointerActivationTimer);
        pointerActivationTimer = 0;
      });
      toggle.addEventListener("click", event => {
        event.preventDefault();
        event.stopPropagation();
        if (pointerActivation) {
          pointerActivation = false;
          clearTimeout(pointerActivationTimer);
          pointerActivationTimer = 0;
          return;
        }
        toggleVisibility();
      });
      wrapper.append(toggle);
    });
  }
  window.PTGInstallPasswordVisibilityControls = installPasswordVisibilityControls;
  installPasswordVisibilityControls(document);
  if (document.body && window.MutationObserver) {
    new MutationObserver(records => records.forEach(record => record.addedNodes.forEach(node => {
      if (node.nodeType === Node.ELEMENT_NODE) installPasswordVisibilityControls(node);
    }))).observe(document.body, { childList: true, subtree: true });
  }
  window.PTGCreateSiteFooter = () => {
    const footer = document.createElement("footer");
    footer.className = "ptg-site-footer";
    footer.innerHTML = `<div class="ptg-footer-inner">
      <span class="ptg-footer-brand"><span class="ptg-footer-mark" aria-hidden="true">${robotSvg("ptg-robot-footer")}</span>
        <span class="ptg-footer-brand-copy"><b class="ptg-footer-brand-name" dir="ltr">PLAY THE GAME</b><small>انجمن علمی علوم کامپیوتر دانشگاه ملایر</small></span></span>
      <span class="ptg-footer-line">بازی، یادگیری و رقابت</span>
      <span class="ptg-footer-learning" aria-label="آموزش و تمرین">
        <span class="ptg-footer-emblem" aria-hidden="true">${ptgArtworkSvg("learning")}</span>
        <span class="ptg-footer-learning-copy"><b>آموزش</b><small>درس‌ها و تمرین‌ها</small></span>
      </span>
    </div>`;
    return footer;
  };
  const PRACTICE_TOKEN_KEY = "ptg.practiceToken";
  const PENDING_FINISH_KEY = "ptg.finishPending";
  const PLAYER_AUTH_ERRORS = new Set([
    "اول وارد حساب کاربری شو", "اول وارد شو", "ورود مجدد لازم است", "شرکت‌کننده نامعتبر",
  ]);
  const isPlayerAuthFailure = (error) => error?.status === 401
    && PLAYER_AUTH_ERRORS.has(String(error?.data?.error || ""));
  const isPlayerRemembered = () => localStorage.getItem("ptg.remember") === "1";
  const readPracticeToken = () => localStorage.getItem(PRACTICE_TOKEN_KEY) || sessionStorage.getItem(PRACTICE_TOKEN_KEY) || "";
  function savePracticeToken(token) {
    const target = ON.remember ? localStorage : sessionStorage;
    const other = ON.remember ? sessionStorage : localStorage;
    if (token) target.setItem(PRACTICE_TOKEN_KEY, String(token));
    else target.removeItem(PRACTICE_TOKEN_KEY);
    other.removeItem(PRACTICE_TOKEN_KEY);
  }
  function clearPracticeTokenIfCurrent(token) {
    if (token && readPracticeToken() === String(token)) savePracticeToken("");
  }
  const readPlayerField = (key) => {
    if (isPlayerRemembered()) return localStorage.getItem(`ptg.${key}`) || sessionStorage.getItem(`ptg.${key}`) || "";
    return sessionStorage.getItem(`ptg.${key}`) || "";
  };

  const ON = {
    playerToken: readPlayerField("player"),
    playerName: readPlayerField("name"),
    studentId: readPlayerField("sid"),
    username: readPlayerField("un"),
    major: readPlayerField("major"),
    remember: isPlayerRemembered(),
    playerId: null,
    roundToken: "",
    roundId: null,
    progress: null,
    fixed: 0,
    total: 0,
    mistakes: 0,
    seq: [],          // جای کلیک‌های درستِ تأییدشده (برای audit)
    startedAt: 0,
    online: !!API,
    lastError: "",
  };
  window.PTG_ON = ON;

  let finishRecoveryPromise = null;
  function finishStores() {
    return ON.remember ? [localStorage, sessionStorage] : [sessionStorage, localStorage];
  }
  function writePendingFinish(record) {
    const stores = finishStores();
    let serialized;
    try {
      serialized = JSON.stringify({
        ...record, owner: record.owner || ON.username || "", saved_at: Date.now(),
      });
    } catch { return false; }
    for (const target of stores) {
      try {
        target.setItem(PENDING_FINISH_KEY, serialized);
        for (const store of stores) {
          if (store !== target) { try { store.removeItem(PENDING_FINISH_KEY); } catch {} }
        }
        return true;
      } catch {}
    }
    return false;
  }
  function readPendingFinish() {
    for (const store of finishStores()) {
      let raw = "";
      try { raw = store.getItem(PENDING_FINISH_KEY) || ""; } catch { continue; }
      if (!raw) continue;
      try {
        const record = JSON.parse(raw);
        if (["contest", "practice"].includes(record?.kind)
            && typeof record.token === "string" && record.token.length >= 32
            && record.body && typeof record.body === "object" && !Array.isArray(record.body)) return record;
      } catch {}
      try { store.removeItem(PENDING_FINISH_KEY); } catch {}
    }
    return null;
  }
  function clearPendingFinish(token = "") {
    for (const store of [localStorage, sessionStorage]) {
      let raw = "";
      try { raw = store.getItem(PENDING_FINISH_KEY) || ""; } catch { continue; }
      if (!raw) continue;
      if (!token) { try { store.removeItem(PENDING_FINISH_KEY); } catch {} continue; }
      try {
        if (JSON.parse(raw)?.token === String(token)) store.removeItem(PENDING_FINISH_KEY);
      } catch { try { store.removeItem(PENDING_FINISH_KEY); } catch {} }
    }
  }

  function createActionDialog() {
    const create = () => {
      let dialog = document.getElementById("ptg-action-dialog");
      if (dialog) return dialog;
      dialog = document.createElement("dialog");
      dialog.id = "ptg-action-dialog";
      dialog.className = "ptg-action-dialog";
      dialog.setAttribute("aria-labelledby", "ptg-action-title");
      dialog.setAttribute("aria-describedby", "ptg-action-message");
      dialog.innerHTML = `
        <form class="ptg-action-card" method="dialog" autocomplete="off" novalidate>
          <div class="ptg-action-layout">
            <div class="ptg-action-content">
              <div class="ptg-action-top"><span class="ptg-action-kicker">PLAY THE GAME · پیام سامانه</span>
                <span class="ptg-action-icon" aria-hidden="true">!</span></div>
              <h2 id="ptg-action-title">تأیید عملیات</h2>
              <p id="ptg-action-message"></p>
              <input id="ptg-action-input" class="ptg-action-input" type="text" autocomplete="off" hidden>
              <div class="ptg-action-buttons">
                <button type="button" id="ptg-action-cancel" class="ptg-action-button ghost">انصراف</button>
                <button type="button" id="ptg-action-accept" class="ptg-action-button primary">تأیید</button>
              </div>
            </div>
            <span class="ptg-action-mascot" aria-hidden="true">${robotSvg("ptg-robot-dialog")}</span>
          </div>
        </form>`;
      dialog.addEventListener("click", (event) => {
        if (event.target === dialog && dialog.open) dialog.close("cancel");
      });
      dialog.addEventListener("cancel", (event) => {
        event.preventDefault();
        if (dialog.open) dialog.close("cancel");
      });
      dialog.querySelector("form").addEventListener("submit", (event) => {
        event.preventDefault();
        if (dialog.open) dialog.close("accept");
      });
      document.body.appendChild(dialog);
      return dialog;
    };

    const open = (kind, message, options = {}) => {
      const dialog = create();
      if (dialog.open) return Promise.resolve(kind === "alert" ? undefined : kind === "prompt" ? null : false);
      const input = dialog.querySelector("#ptg-action-input");
      const cancel = dialog.querySelector("#ptg-action-cancel");
      const accept = dialog.querySelector("#ptg-action-accept");
      dialog.dataset.kind = kind;
      dialog.dataset.tone = options.tone === "neutral" ? "neutral" : "danger";
      dialog.querySelector("#ptg-action-title").textContent = options.title ||
        (kind === "alert" ? "پیام سامانه" : kind === "prompt" ? "ورود اطلاعات" : "تأیید عملیات");
      dialog.querySelector("#ptg-action-message").textContent = String(message || "");
      input.hidden = kind !== "prompt";
      input.value = kind === "prompt" ? String(options.value ?? "") : "";
      input.setAttribute("aria-label", options.inputLabel || "متن");
      cancel.hidden = kind === "alert";
      cancel.textContent = options.cancelText || "انصراف";
      accept.textContent = options.acceptText || (kind === "alert" ? "باشه" : "تأیید");
      accept.onclick = () => dialog.close("accept");
      cancel.onclick = () => dialog.close("cancel");
      return new Promise((resolve) => {
        dialog.addEventListener("close", () => {
          if (kind === "prompt") resolve(dialog.returnValue === "accept" ? input.value : null);
          else if (kind === "alert") resolve(undefined);
          else resolve(dialog.returnValue === "accept");
        }, { once: true });
        dialog.showModal();
        requestAnimationFrame(() => (kind === "prompt" ? input : accept).focus());
      });
    };

    window.PTGDialog = {
      confirm: (message, options) => open("confirm", message, options),
      alert: (message, options) => open("alert", message, options),
      prompt: (message, value = "", options = {}) => open("prompt", message, { ...options, value }),
    };
  }
  createActionDialog();

  async function api(path, body, method = "POST", keepalive = false) {
    if (!API) throw new Error("offline");
    const r = await fetch(API + path, {
      method,
      headers: { "Content-Type": "application/json",
        ...(ON.playerToken ? { Authorization: `Bearer ${ON.playerToken}` } : {}) },
      body: body ? JSON.stringify(body) : undefined,
      cache: "no-store", keepalive: !!keepalive,
    });
    const data = await r.json().catch(() => ({}));
    const authError = r.status === 401 && PLAYER_AUTH_ERRORS.has(String(data.error || ""));
    if (authError && ON.playerToken && path !== "/api/login") {
      clearPlayer({ preserveRecoverableGame: true });
      location.replace("/");
    }
    if (!r.ok) throw Object.assign(new Error(data.error || "HTTP " + r.status), { status: r.status, data });
    return data;
  }

  /* ---------------- فرم ورود / ثبت‌نام (دو تب) ---------------- */
  const EDUCATION_LEVELS = ["کارشناسی", "کارشناسی ارشد", "دکتری", "دانشجو نیستم"];
  const STUDENT_EDUCATION_LEVELS = EDUCATION_LEVELS.slice(0, 3);
  const NON_STUDENT_EDUCATION_LEVEL = EDUCATION_LEVELS[3];
  const RESERVED_USERNAMES = new Set(["admin", "administrator", "organizer", "support", "system", "playthegame", "مدیر", "ادمین"]);
  const normalizedSignupUsername = value => String(value ?? "").trim().toLocaleLowerCase("en-US");
  let SITE_INFO = null;
  let LOGIN_FORM_STATE = { username: "", password: "" };
  const htmlEscape = (value) => String(value ?? "").replace(/[&<>\"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const normalizeMajorText = value => String(value ?? "").replace(/\s+/g, " ").trim();
  function educationLevelRadioMarkup(idPrefix, name, selected = "") {
    return EDUCATION_LEVELS.map((level, index) => {
      const id = `${idPrefix}-${index}`;
      const checked = level === selected;
      return `<label class="ptg-degree-option" for="${id}"><input id="${id}" type="radio" name="${name}" value="${htmlEscape(level)}" aria-checked="${checked}"${checked ? " checked" : ""} required><span>${htmlEscape(level)}</span></label>`;
    }).join("");
  }
  function selectedRadioValue(group) {
    return group?.querySelector('input[type="radio"]:checked')?.value || "";
  }
  function syncRadioGroupAria(group) {
    if (!group) return "";
    const selected = selectedRadioValue(group);
    group.querySelectorAll('input[type="radio"]').forEach(radio => {
      radio.setAttribute("aria-checked", String(radio.value === selected));
    });
    return selected;
  }
  window.PTGEducationLevelRadioGroup = Object.freeze({
    values: Object.freeze(EDUCATION_LEVELS.slice()),
    nonStudentValue: NON_STUDENT_EDUCATION_LEVEL,
    markup: educationLevelRadioMarkup,
    value: selectedRadioValue,
    syncAria: syncRadioGroupAria,
  });
  const stageScheduleDateFormat = new Intl.DateTimeFormat("fa-IR", {
    calendar: "persian", timeZone: "Asia/Tehran", weekday: "long",
    day: "numeric", month: "long", year: "numeric",
  });
  function stageScheduleLabel(value) {
    const timestamp = Number(value || 0);
    if (!Number.isFinite(timestamp) || timestamp <= 0) return "";
    const date = new Date(timestamp * 1000);
    const time = new Intl.DateTimeFormat("fa-IR", {
      timeZone: "Asia/Tehran", hour: "2-digit", minute: "2-digit",
      ...(Math.trunc(timestamp) % 60 !== 0 ? { second: "2-digit" } : {}),
      hourCycle: "h23",
    }).format(date);
    return `${stageScheduleDateFormat.format(date)} · ساعت ${time}`;
  }
  function paintAccessContest(contest) {
    const stageLabel = document.getElementById("access-contest-stage");
    const title = document.getElementById("access-contest-title");
    const start = document.getElementById("access-contest-time");
    const gamesList = document.getElementById("access-contest-games");
    if (!stageLabel || !title || !start || !gamesList) return;
    const stageNumber = Number(contest?.stage);
    const stageName = Number.isFinite(stageNumber) && stageNumber > 0
      ? `مرحلهٔ ${faNumber(stageNumber)}` : "مرحلهٔ مسابقه";
    stageLabel.textContent = stageName;
    title.textContent = String(contest?.title || "جزئیات مسابقه");
    const state = String(contest?.state || "");
    const startAt = Number(contest?.start_at || 0);
    const endAt = Number(contest?.end_at || 0);
    if (state === "open") {
      start.textContent = endAt > 0
        ? `پایان مسابقه: ${stageScheduleLabel(endAt)} به وقت تهران`
        : `${stageName} باز است؛ وارد شو و بازی کن.`;
    } else if (state === "soon" && Number.isFinite(startAt) && startAt > 0) {
      start.textContent = `شروع: ${stageScheduleLabel(startAt)} به وقت تهران`;
    } else if (state === "closed" && contest?.finished === true) {
      start.textContent = `${stageName} به پایان رسیده است.`;
    } else {
      start.textContent = "زمان شروع پس از تعیین زمان‌بندی اعلام می‌شود.";
    }
    const games = Array.isArray(contest?.games)
      ? contest.games.map(value => String(value || "").trim()).filter(Boolean) : [];
    gamesList.replaceChildren(...games.map((name, index) => {
      const item = document.createElement("span");
      item.className = "access-game-chip";
      item.textContent = `${faNumber(index + 1)} · ${name}`;
      return item;
    }));
    gamesList.hidden = !games.length;
  }
  function applySiteSettings(site) {
    if (!site || typeof site !== "object") return;
    SITE_INFO = site;
    const title = String(site.site_title || "PLAY THE GAME").trim();
    const subtitle = String(site.site_subtitle || "").trim();
    document.title = title + " — مسابقهٔ برنامه‌نویسی";
    document.querySelectorAll(".login-brand").forEach((el) => { el.textContent = title; });
    document.querySelectorAll(".lobby-brand").forEach((el) => {
      const name = el.querySelector(".lobby-brand-name");
      if (name) name.textContent = title;
      else el.textContent = title;
      el.setAttribute("aria-label", `بازگشت به صفحهٔ اصلی ${title}`);
    });
    document.querySelectorAll(".ptg-footer-brand-name").forEach((el) => { el.textContent = title; });
    paintAccessContest(site.contest);
    const authSubtitle = document.getElementById("site-auth-subtitle");
    if (authSubtitle) {
      authSubtitle.textContent = subtitle;
      const compactCopy = value => String(value || "").replace(/\s+/g, " ").trim();
      const organization = document.querySelector("#ov-login .access-organization")?.textContent || "";
      authSubtitle.classList.toggle("is-organization-copy", !!subtitle && compactCopy(subtitle) === compactCopy(organization));
    }
    const lobbySubtitle = document.getElementById("site-subtitle");
    if (lobbySubtitle) lobbySubtitle.textContent = subtitle;
    const meta = document.querySelector('meta[name="description"]');
    if (meta) meta.content = subtitle || title;
    const signupTab = document.getElementById("tab-signup");
    if (signupTab) signupTab.hidden = site.registration_open === false;
  }

  const inputCss = "width:100%;padding:.72em .9em;border-radius:0;border:1px solid rgba(70,160,255,.34);background:rgba(2,9,26,.92);color:var(--txt);font-family:var(--f-body,inherit);font-size:15px;text-align:center;outline:none;transition:border-color .2s, box-shadow .2s;box-shadow:inset 0 0 0 1px rgba(34,211,255,.06)";
  const labelCss = "font-size:.8em;color:var(--muted);text-align:right;display:block;margin-top:8px";

  function loginSheet() {
    let el = document.getElementById("ov-login");
    if (el) return el;
    el = document.createElement("div");
    el.id = "ov-login";
    el.tabIndex = 0;
    el.setAttribute("role", "region");
    el.setAttribute("aria-label", "ورود یا ثبت‌نام");
    document.documentElement.classList.add("ptg-auth-open");
    document.body.classList.add("ptg-auth-open");
    el.innerHTML = `
      <main class="access-card">
        <section class="access-art" aria-label="معرفی مسابقه">
          <div class="access-brand-lockup">
            <span class="access-brand-mark" aria-hidden="true">${ptgIcon("code")}</span>
            <div><div class="login-brand" dir="ltr">PLAY THE GAME</div>
              <p class="access-organization">انجمن علمی علوم کامپیوتر دانشگاه ملایر</p></div>
          </div>
          <div class="ptg-mascot-stage" aria-hidden="true">${authRobotSvg()}</div>
          <div class="access-contest" aria-labelledby="access-contest-title">
            <div class="access-contest-top"><span>مسابقهٔ برنامه‌نویسی</span><span id="access-contest-stage">مرحلهٔ مسابقه</span></div>
            <h1 id="access-contest-title">جزئیات مسابقه</h1>
            <p id="access-contest-time" class="access-contest-time">در حال دریافت زمان‌بندی…</p>
            <div id="access-contest-games" class="access-contest-games" aria-label="بازی‌های این مرحله"></div>
          </div>
        </section>
        <div class="access-form">
        <div class="access-toolbar"><span>حساب کاربری</span></div>
        <p id="site-auth-subtitle" style="color:var(--muted);font-size:.82em;text-align:center;margin:.2em 0 .7em"></p>
        <div style="display:flex;gap:8px;margin:14px 0 6px">
          <button class="btn small" id="tab-login" style="flex:1">ورود</button>
          <button class="btn small ghost" id="tab-signup" style="flex:1">ثبت‌نام</button>
        </div>

        <!-- ورود -->
        <form id="pane-login" autocomplete="on" novalidate style="display:grid">
          <div class="access-field">
            <label for="in-user" style="${labelCss}">نام کاربری</label>
            <input id="in-user" name="username" autocomplete="username" placeholder="نام کاربری" required aria-describedby="in-user-hint in-user-error" aria-invalid="false" style="${inputCss}" dir="ltr">
            <small id="in-user-hint" class="access-field-hint">نام کاربری حساب را وارد کن.</small>
            <small id="in-user-error" class="access-field-error" role="alert" hidden></small>
          </div>
          <div class="access-field">
            <label for="in-pass" style="${labelCss}">رمز عبور</label>
            <input id="in-pass" name="password" type="password" autocomplete="current-password" placeholder="رمز عبور حساب" required aria-describedby="in-pass-hint in-pass-error" aria-invalid="false" style="${inputCss}" dir="ltr">
            <small id="in-pass-hint" class="access-field-hint">رمز حساب خود را وارد کن.</small>
            <small id="in-pass-error" class="access-field-error" role="alert" hidden></small>
          </div>
          <label for="remember-me" class="ptg-remember-row"><input id="remember-me" name="remember" type="checkbox" value="1"> مرا به خاطر بسپار</label>
          <button class="btn" type="submit" disabled style="width:100%;margin-top:14px">ورود</button>
        </form>

        <!-- ثبت‌نام -->
        <form id="pane-signup" class="signup-form" autocomplete="off" novalidate style="display:none;grid-template-columns:1fr 1fr;gap:0 10px">
          <div id="signup-stepper" class="signup-stepper" role="status" aria-live="polite" aria-atomic="true">
            <span id="signup-step-caption">مرحلهٔ ۱ از ۲ · مشخصات فردی</span>
            <span class="signup-step-indicators" aria-hidden="true"><i class="is-current"></i><i></i></span>
          </div>
          <section id="signup-step-identity" class="signup-step" data-signup-step="1" aria-labelledby="signup-step-caption">
            <div class="access-field"><label for="su-first" style="${labelCss}">نام <span aria-hidden="true">*</span></label>
              <input id="su-first" name="register-first-name" autocomplete="off" autocapitalize="words" maxlength="24" placeholder="نام" required aria-describedby="su-first-hint su-first-error" aria-invalid="false" style="${inputCss}">
              <small id="su-first-hint" class="access-field-hint">نام را با دست‌کم ۲ نویسه بنویس.</small><small id="su-first-error" class="access-field-error" role="alert" hidden></small></div>
            <div class="access-field"><label for="su-last" style="${labelCss}">نام خانوادگی <span aria-hidden="true">*</span></label>
              <input id="su-last" name="register-last-name" autocomplete="off" autocapitalize="words" maxlength="32" placeholder="نام خانوادگی" required aria-describedby="su-last-hint su-last-error" aria-invalid="false" style="${inputCss}">
              <small id="su-last-hint" class="access-field-hint">نام خانوادگی را با دست‌کم ۲ نویسه بنویس.</small><small id="su-last-error" class="access-field-error" role="alert" hidden></small></div>
            <div class="access-field span-all"><label for="su-user" style="${labelCss}">نام کاربری برای ورود بعدی <span aria-hidden="true">*</span></label>
              <input id="su-user" name="register-handle" type="text" autocomplete="off" autocorrect="off" spellcheck="false" data-lpignore="true" data-1p-ignore="true" placeholder="negar.a" dir="ltr" required aria-describedby="su-user-hint su-user-error" aria-invalid="false" style="${inputCss}">
              <small id="su-user-hint" class="access-field-hint">۳ تا ۲۰ نویسه: حروف انگلیسی، عدد، نقطه یا زیرخط.</small><small id="su-user-status" class="access-availability" aria-live="polite"></small><small id="su-user-error" class="access-field-error" role="alert" hidden></small></div>
          </section>
          <section id="signup-step-details" class="signup-step" data-signup-step="2" aria-labelledby="signup-step-caption" hidden>
            <fieldset id="su-degree-group" class="access-field span-all ptg-degree-group" role="radiogroup" aria-labelledby="su-degree-label" aria-describedby="su-degree-group-error" aria-required="true" aria-invalid="false">
              <legend id="su-degree-label" class="ptg-degree-legend">مقطع تحصیلی <span class="ptg-required-mark" aria-hidden="true">*</span></legend>
              <div class="ptg-degree-options">${educationLevelRadioMarkup("su-degree", "register-education-level")}</div>
              <small id="su-degree-group-error" class="access-field-error" role="alert" hidden></small>
            </fieldset>
            <div class="access-field span-all"><label for="su-major" style="${labelCss}"><span id="su-major-label-text">رشتهٔ تحصیلی</span> <span id="su-major-required-mark" aria-hidden="true">*</span></label>
              <input id="su-major" name="register-major" type="text" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" maxlength="80" placeholder="مثلاً علوم کامپیوتر" dir="auto" required aria-required="true" aria-describedby="su-major-error" aria-invalid="false" style="${inputCss}">
              <small id="su-major-error" class="access-field-error" role="alert" hidden></small></div>
            <div id="su-sid-field" class="access-field" hidden><label for="su-sid" style="${labelCss}">شمارهٔ دانشجویی <span aria-hidden="true">*</span></label>
              <input id="su-sid" name="register-student-id" autocomplete="off" inputmode="numeric" maxlength="15" placeholder="۴۰۰۱۲۳۴۵" dir="ltr" disabled aria-describedby="su-sid-hint su-sid-error" aria-invalid="false" style="${inputCss}">
              <small id="su-sid-hint" class="access-field-hint">۶ تا ۱۵ رقم وارد کن.</small><small id="su-sid-status" class="access-availability" aria-live="polite"></small><small id="su-sid-error" class="access-field-error" role="alert" hidden></small></div>
            <div class="access-field"><label for="su-phone" style="${labelCss}">شمارهٔ تلفن همراه <span aria-hidden="true">*</span></label>
              <input id="su-phone" name="register-phone" inputmode="tel" autocomplete="tel-national" maxlength="18" placeholder="09 1234 56789" dir="ltr" required aria-describedby="su-phone-hint su-phone-error" aria-invalid="false" style="${inputCss}">
              <small id="su-phone-hint" class="access-field-hint">نمونه: <bdi dir="ltr">09123456789</bdi></small><small id="su-phone-error" class="access-field-error" role="alert" hidden></small></div>
            <div class="access-field"><label for="su-pass" style="${labelCss}">رمز عبور <span aria-hidden="true">*</span></label>
              <input id="su-pass" name="register-secret" type="password" autocomplete="new-password" autocapitalize="off" data-lpignore="true" data-1p-ignore="true" placeholder="حداقل ۸ نویسه" dir="ltr" required aria-describedby="su-pass-hint su-pass-error" aria-invalid="false" style="${inputCss}">
              <small id="su-pass-hint" class="access-field-hint">دست‌کم ۸ نویسه و ترکیبی از حروف یا نشانه‌ها؛ فقط عدد نباشد.</small><small id="su-pass-error" class="access-field-error" role="alert" hidden></small>
              <div id="pw-strength" class="pw-strength" hidden><div id="pw-bar"></div></div></div>
            <div class="access-field"><label for="su-pass-confirm" style="${labelCss}">تکرار رمز عبور <span aria-hidden="true">*</span></label>
              <input id="su-pass-confirm" name="register-secret-confirm" type="password" autocomplete="new-password" autocapitalize="off" data-lpignore="true" data-1p-ignore="true" placeholder="دوباره بنویس" dir="ltr" required aria-describedby="su-pass-confirm-error" aria-invalid="false" style="${inputCss}">
              <small id="su-pass-confirm-error" class="access-field-error" role="alert" hidden></small></div>
          </section>
          <div class="signup-actions">
            <button class="btn ghost" id="signup-back" type="button" hidden>بازگشت</button>
            <button class="btn" id="signup-continue" type="button">ادامه</button>
            <button class="btn" id="signup-submit" type="submit" hidden>ساخت حساب</button>
          </div>
        </form>

        <div id="lg-err" role="alert" aria-live="assertive" style="color:#ff7a9a;font-size:.85em;min-height:1.4em;margin-top:10px;text-align:center"></div>
        <p class="access-feedback-note">برای ارسال بازخورد، پس از ورود از دکمهٔ «بازخورد» استفاده کن.</p>
        <p class="access-credit">
          <span>طراح</span><span class="access-credit-separator" aria-hidden="true">·</span>
          <a class="access-credit-link" href="https://github.com/FatemeHamdavi2001" target="_blank" rel="noopener noreferrer" dir="ltr" aria-label="نمایهٔ GitHub">
            <svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path fill="currentColor" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38l-.01-1.49c-2.23.48-2.7-.95-2.7-.95-.36-.92-.89-1.16-.89-1.16-.73-.5.06-.49.06-.49.8.06 1.22.82 1.22.82.71 1.21 1.87.86 2.33.66.07-.52.28-.86.51-1.06-1.78-.2-3.64-.89-3.64-3.96 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.65 7.65 0 0 1 4 0c1.53-1.03 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.28.82 2.15 0 3.08-1.87 3.76-3.65 3.96.29.25.54.73.54 1.48l-.01 2.19c0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/></svg>
            <span>GitHub</span>
          </a>
        </p>
        </div>
      </main>`;
    const footer = window.PTGCreateSiteFooter();
    footer.classList.add("access-footer");
    const footerInner = footer.querySelector(".ptg-footer-inner");
    const footerOrganization = footer.querySelector(".ptg-footer-brand-copy small")?.cloneNode(true);
    if (footerOrganization) {
      footerOrganization.classList.add("access-footer-organization");
      footerInner?.insertBefore(footerOrganization, footerInner.querySelector(".ptg-footer-line"));
    }
    const accessCredit = el.querySelector(".access-credit");
    const footerCredit = accessCredit?.cloneNode(true);
    if (footerCredit) {
      footerCredit.classList.add("access-footer-credit");
      footerInner?.append(footerCredit);
    }
    el.append(footer);
    document.body.appendChild(el);
    hideInitialBootScreen();
    installPasswordVisibilityControls(el);
    installAuthMascot(el);
    if (SITE_INFO) applySiteSettings(SITE_INFO);

    // Escape فرم را نمی‌بندد؛ خود ناحیهٔ auth نیز با کلیدهای صفحه پیمایش‌پذیر است.
    el.addEventListener("keydown", (event) => {
      const target = event.target;
      if (event.key === "Escape") {
        event.stopPropagation();
        event.preventDefault();
        return;
      }
      if (event.altKey || event.ctrlKey || event.metaKey || event.defaultPrevented) return;
      const nativeControl = target instanceof Element
        && target.closest('input, textarea, [contenteditable="true"]');
      if (nativeControl) return;
      const pageStep = Math.max(120, Math.round(el.clientHeight * .82));
      let nextTop = null;
      switch (event.key) {
        case "PageDown": nextTop = el.scrollTop + pageStep; break;
        case "PageUp": nextTop = el.scrollTop - pageStep; break;
        case "ArrowDown": nextTop = el.scrollTop + 48; break;
        case "ArrowUp": nextTop = el.scrollTop - 48; break;
        case "Home": nextTop = 0; break;
        case "End": nextTop = el.scrollHeight; break;
        case " ":
          if (target !== el || target.closest?.("button, a")) return;
          nextTop = el.scrollTop + (event.shiftKey ? -pageStep : pageStep);
          break;
        default: return;
      }
      event.preventDefault();
      el.scrollTop = nextTop;
    }, true);
    el.addEventListener("wheel", (event) => {
      if (event.ctrlKey || event.defaultPrevented || el.scrollHeight <= el.clientHeight) return;
      const target = event.target;
      if (target instanceof Element && target.closest('textarea, [contenteditable="true"]')) return;
      const maxTop = el.scrollHeight - el.clientHeight;
      const nextTop = Math.max(0, Math.min(maxTop, el.scrollTop + event.deltaY));
      if (nextTop === el.scrollTop) return;
      event.preventDefault();
      el.scrollTop = nextTop;
    }, { passive: false });

    const tabLogin = el.querySelector("#tab-login");
    const tabSignup = el.querySelector("#tab-signup");
    const paneLogin = el.querySelector("#pane-login");
    const paneSignup = el.querySelector("#pane-signup");
    const errBox = el.querySelector("#lg-err");

    const loginForm = el.querySelector("#pane-login");
    const signupForm = el.querySelector("#pane-signup");
    const loginSubmit = loginForm.querySelector('button[type="submit"]');
    const signupSubmit = signupForm.querySelector("#signup-submit");
    const signupContinue = signupForm.querySelector("#signup-continue");
    const signupBack = signupForm.querySelector("#signup-back");
    const signupStepIdentity = signupForm.querySelector("#signup-step-identity");
    const signupStepDetails = signupForm.querySelector("#signup-step-details");
    const signupStepCaption = signupForm.querySelector("#signup-step-caption");
    const signupStepIndicators = signupForm.querySelectorAll(".signup-step-indicators i");
    const signupStepFields = {
      1: ["su-first", "su-last", "su-user"],
      2: ["su-degree-group", "su-major", "su-sid", "su-phone", "su-pass", "su-pass-confirm"],
    };
    const signupState = { step: 1, pending: false };
    const signupDegreeGroup = signupForm.querySelector("#su-degree-group");
    const signupMajorInput = signupForm.querySelector("#su-major");
    const signupMajorLabelText = signupForm.querySelector("#su-major-label-text");
    const signupMajorRequiredMark = signupForm.querySelector("#su-major-required-mark");
    const signupStudentIdField = signupForm.querySelector("#su-sid-field");
    const signupStudentIdInput = signupForm.querySelector("#su-sid");
    const signupUsernameInput = signupForm.querySelector("#su-user");
    const signupAvailability = {
      username: { timer: 0, sequence: 0, value: "", status: "" },
      student_id: { timer: 0, sequence: 0, value: "", status: "" },
    };
    const resetSignupAvailability = kind => {
      const state = signupAvailability[kind];
      if (!state) return;
      clearTimeout(state.timer);
      state.timer = 0;
      state.sequence += 1;
      state.value = "";
      state.status = "";
      const statusId = kind === "username" ? "su-user-status" : "su-sid-status";
      const status = signupForm.querySelector(`#${statusId}`);
      if (status) { status.textContent = ""; status.classList.remove("is-success"); }
    };
    const syncSignupDegree = () => {
      const selectedLevel = syncRadioGroupAria(signupDegreeGroup);
      const isStudent = STUDENT_EDUCATION_LEVELS.includes(selectedLevel);
      const isNonStudent = selectedLevel === NON_STUDENT_EDUCATION_LEVEL;
      signupMajorLabelText.textContent = isNonStudent ? "رشته یا حوزهٔ فعالیت" : "رشتهٔ تحصیلی";
      signupMajorInput.required = true;
      signupMajorInput.setAttribute("aria-required", "true");
      signupMajorRequiredMark.hidden = false;
      signupStudentIdField.hidden = !isStudent;
      signupStudentIdInput.disabled = !isStudent;
      signupStudentIdInput.required = isStudent;
      if (!isStudent) {
        signupStudentIdInput.value = "";
        signupStudentIdInput.dataset.ptgTouched = "false";
        resetSignupAvailability("student_id");
      }
      return selectedLevel;
    };
    syncSignupDegree();
    const loginFieldRefs = {
      username: { input: loginForm.elements.namedItem("username"), error: loginForm.querySelector("#in-user-error") },
      password: { input: loginForm.elements.namedItem("password"), error: loginForm.querySelector("#in-pass-error") },
    };
    const clearLoginFieldError = (fieldName) => {
      const field = loginFieldRefs[fieldName];
      if (!field?.input || !field.error) return;
      field.input.setAttribute("aria-invalid", "false");
      field.input.classList.remove("is-invalid");
      field.error.textContent = "";
      field.error.hidden = true;
    };
    const clearLoginFieldErrors = () => Object.keys(loginFieldRefs).forEach(clearLoginFieldError);
    const setLoginFieldError = (fieldName, message) => {
      const field = loginFieldRefs[fieldName];
      if (!field?.input || !field.error) return;
      field.input.setAttribute("aria-invalid", "true");
      field.input.classList.add("is-invalid");
      field.error.textContent = message;
      field.error.hidden = false;
    };
    el._ptgClearLoginFieldErrors = clearLoginFieldErrors;
    el._ptgSetLoginFieldError = setLoginFieldError;
    const readLoginCredentials = form => {
      const usernameInput = form.elements.namedItem("username");
      const passwordInput = form.elements.namedItem("password");
      const nativeValueGetter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.get;
      let values = null;
      try { values = new FormData(form); } catch {}
      const readValue = (input, fieldName) => {
        const candidates = [];
        if (input) {
          try { candidates.push(input.value); } catch {}
          try { candidates.push(nativeValueGetter?.call(input)); } catch {}
          try { candidates.push(input.defaultValue); } catch {}
          try { candidates.push(input.getAttribute("value")); } catch {}
        }
        const value = candidates.map(candidate => String(candidate ?? "")).find(candidate => candidate.length > 0);
        if (value !== undefined) return value;
        try { return String(values?.get(fieldName) ?? ""); } catch { return ""; }
      };
      return {
        username: readValue(usernameInput, "username"),
        password: readValue(passwordInput, "password"),
        usernameInput,
        passwordInput,
      };
    };
    // askLogin() is outside this function's lexical scope; keep the reader on
    // the sheet so submits read the same native autofill values as the poller.
    el._ptgReadLoginCredentials = readLoginCredentials;
    const browserAutofilled = input => {
      if (!input?.matches) return false;
      try { if (input.matches(":autofill")) return true; } catch {}
      try { if (input.matches(":-webkit-autofill")) return true; } catch {}
      return false;
    };
    const loginState = { pending: false };
    const scheduleSignupAvailability = kind => {
      const state = signupAvailability[kind];
      const input = kind === "username" ? signupUsernameInput : signupStudentIdInput;
      const status = signupForm.querySelector(kind === "username" ? "#su-user-status" : "#su-sid-status");
      clearTimeout(state.timer);
      state.timer = 0;
      state.sequence += 1;
      const requestSequence = state.sequence;
      const value = kind === "username"
        ? normalizedSignupUsername(input.value)
        : normalizeSignupDigits(input.value.trim());
      state.value = value;
      state.status = "";
      if (status) { status.textContent = ""; status.classList.remove("is-success"); }
      const valid = kind === "username"
        ? /^[A-Za-z0-9._]{3,20}$/.test(value) && !RESERVED_USERNAMES.has(value)
        : /^\d{6,15}$/.test(value);
      if (!valid) {
        syncAccessSubmitButtons();
        return;
      }
      state.timer = window.setTimeout(async () => {
        state.status = "checking";
        if (status) { status.textContent = "در حال بررسی…"; status.classList.remove("is-success"); }
        syncAccessSubmitButtons();
        try {
          const body = kind === "username" ? { username: value } : { student_id: value };
          const result = await api("/api/signup-availability", body);
          const currentValue = kind === "username"
            ? normalizedSignupUsername(input.value)
            : normalizeSignupDigits(input.value.trim());
          if (state.sequence !== requestSequence || currentValue !== value || !signupForm.isConnected) return;
          const available = kind === "username" ? result.username_available : result.student_id_available;
          state.status = available ? "available" : "taken";
          if (status) {
            status.textContent = available
              ? (kind === "username" ? "این نام کاربری آزاد است." : "این شمارهٔ دانشجویی آزاد است.")
              : "";
            status.classList.toggle("is-success", available);
          }
        } catch {
          if (state.sequence !== requestSequence) return;
          state.status = "unknown";
          if (status) {
            status.textContent = "بررسی انجام نشد؛ هنگام ثبت‌نام دوباره بررسی می‌شود.";
            status.classList.remove("is-success");
          }
        }
        syncAccessSubmitButtons();
      }, 400);
      syncAccessSubmitButtons();
    };
    const syncAccessSubmitButtons = (forceSignupErrors = false) => {
      const credentials = readLoginCredentials(loginForm);
      const browserCredentialAutofill = browserAutofilled(credentials.usernameInput) || browserAutofilled(credentials.passwordInput);
      const credentialsReady = (!!credentials.username.trim() && !!credentials.password) || browserCredentialAutofill;
      // Keep the empty state actionable too: some password providers write only at submit time
      // and never expose a value or emit a DOM event. Submission re-reads native values before
      // it reaches the API; the loading state still locks duplicate requests.
      loginSubmit.dataset.state = loginState.pending ? "pending" : credentialsReady ? "ready" : "empty";
      loginSubmit.disabled = loginState.pending;
      const signupData = collectSignup();
      const errors = signupFieldErrors(signupData, signupAvailability);
      signupSubmit.disabled = signupState.pending;
      signupContinue.disabled = signupState.pending;
      signupBack.disabled = signupState.pending;
      const activeStepFields = new Set(signupStepFields[signupState.step]);
      Object.entries(errors).forEach(([id, message]) => {
        const field = signupForm.querySelector(`#${id}`);
        const error = signupForm.querySelector(`#${id}-error`);
        if (!field || !error) return;
        if (forceSignupErrors && activeStepFields.has(id)) field.dataset.ptgTouched = "true";
        const hasValue = field.getAttribute("role") === "radiogroup"
          ? !!selectedRadioValue(field) : String(field.value || "").length > 0;
        const touched = field.dataset.ptgTouched === "true" || hasValue;
        const visible = activeStepFields.has(id) && !!message && touched
          && !(field.type === "hidden" || field.closest("[hidden]"));
        field.setAttribute("aria-invalid", String(visible));
        field.classList.toggle("is-invalid", visible);
        error.textContent = visible ? message : "";
        error.hidden = !visible;
      });
    };
    el._ptgLoginState = loginState;
    el._ptgSyncAccessSubmitButtons = syncAccessSubmitButtons;
    el._ptgValidateSignup = data => validateSignup(data, signupAvailability);
    el._ptgSignupFieldErrors = data => signupFieldErrors(data, signupAvailability);
    ["input", "change", "keyup", "paste", "focusin", "focusout", "animationstart", "transitionstart"].forEach(eventName => {
      loginForm.addEventListener(eventName, (event) => {
        const fieldName = event.target?.id === "in-user" ? "username" : event.target?.id === "in-pass" ? "password" : "";
        if (fieldName && (fieldName === "username" ? event.target.value.trim() : event.target.value)) clearLoginFieldError(fieldName);
        syncAccessSubmitButtons();
      }, true);
    });
    const markSignupFieldTouched = target => {
      if (!(target instanceof Element) || !target.matches("input,textarea")) return;
      const field = target.closest("#su-degree-group") || target;
      field.dataset.ptgTouched = "true";
    };
    const syncSignupDegreeFromEvent = target => {
      if (target instanceof Element && target.closest("#su-degree-group")) syncSignupDegree();
    };
    signupForm.addEventListener("input", (event) => {
      markSignupFieldTouched(event.target);
      syncSignupDegreeFromEvent(event.target);
      if (event.target === signupUsernameInput) scheduleSignupAvailability("username");
      else if (event.target === signupStudentIdInput && !signupStudentIdInput.disabled) scheduleSignupAvailability("student_id");
      syncAccessSubmitButtons();
    });
    signupForm.addEventListener("change", (event) => {
      markSignupFieldTouched(event.target);
      syncSignupDegreeFromEvent(event.target);
      if (event.target === signupUsernameInput) scheduleSignupAvailability("username");
      else if (event.target === signupStudentIdInput && !signupStudentIdInput.disabled) scheduleSignupAvailability("student_id");
      syncAccessSubmitButtons();
    });
    signupForm.addEventListener("focusout", (event) => {
      markSignupFieldTouched(event.target);
      if (event.target === signupMajorInput) signupMajorInput.value = normalizeMajorText(signupMajorInput.value);
      syncAccessSubmitButtons();
    }, true);
    signupForm.addEventListener("submit", () => syncAccessSubmitButtons(true));
    const firstSignupErrorField = (step) => {
      const errors = signupFieldErrors(collectSignup(), signupAvailability);
      return signupStepFields[step].find(id => errors[id]) || "";
    };
    const focusSignupField = (id) => {
      const field = signupForm.querySelector(`#${id}`);
      if (!field || field.closest("[hidden]")) return;
      if (field.getAttribute("role") === "radiogroup") {
        field.querySelector('input[type="radio"]')?.focus({ preventScroll: true });
        return;
      }
      field.focus({ preventScroll: true });
    };
    const setSignupStep = (step, focus = false) => {
      signupState.step = step === 2 ? 2 : 1;
      const isDetails = signupState.step === 2;
      signupForm.dataset.step = String(signupState.step);
      signupStepIdentity.hidden = isDetails;
      signupStepDetails.hidden = !isDetails;
      signupStepCaption.textContent = isDetails
        ? "مرحلهٔ ۲ از ۲ · اطلاعات تکمیلی و امنیتی"
        : "مرحلهٔ ۱ از ۲ · مشخصات فردی";
      signupStepIndicators.forEach((indicator, index) => {
        indicator.classList.toggle("is-current", index === signupState.step - 1);
        indicator.classList.toggle("is-complete", index < signupState.step - 1);
      });
      signupBack.hidden = !isDetails;
      signupContinue.hidden = isDetails;
      signupSubmit.hidden = !isDetails;
      errBox.textContent = "";
      syncAccessSubmitButtons();
      if (focus) requestAnimationFrame(() => {
        const firstField = signupStepFields[signupState.step].find(id => {
          const field = signupForm.querySelector(`#${id}`);
          return field && !field.closest("[hidden]");
        });
        if (firstField) focusSignupField(firstField);
      });
    };
    const advanceSignup = () => {
      const invalidField = firstSignupErrorField(1);
      syncAccessSubmitButtons(true);
      if (invalidField) {
        focusSignupField(invalidField);
        return;
      }
      setSignupStep(2, true);
    };
    el._ptgSignupState = signupState;
    el._ptgFindSignupErrorField = firstSignupErrorField;
    el._ptgFocusSignupField = focusSignupField;
    el._ptgSetSignupStep = setSignupStep;
    signupContinue.addEventListener("click", advanceSignup);
    signupBack.addEventListener("click", () => setSignupStep(1, true));
    const showTab = (which) => {
      const isLogin = which === "login" || (SITE_INFO && SITE_INFO.registration_open === false);
      paneLogin.style.display = isLogin ? "grid" : "none";
      paneSignup.style.display = isLogin ? "none" : "grid";
      tabLogin.classList.toggle("ghost", !isLogin);
      tabSignup.classList.toggle("ghost", isLogin);
      errBox.textContent = "";
      syncAccessSubmitButtons();
      if (!isLogin) {
        el.scrollTop = 0;
        requestAnimationFrame(() => { if (el.isConnected) el.scrollTop = 0; });
      }
    };
    tabLogin.onclick = () => showTab("login");
    let signupWasOpened = false;
    tabSignup.onclick = () => {
      if (!signupWasOpened) {
        signupWasOpened = true;
        const clearSignupCredentials = () => {
          const signupUser = el.querySelector("#su-user");
          const signupPass = el.querySelector("#su-pass");
          const signupPassConfirm = el.querySelector("#su-pass-confirm");
          if (signupUser) signupUser.value = "";
          if (signupPass) signupPass.value = "";
          if (signupPassConfirm) signupPassConfirm.value = "";
          resetSignupAvailability("username");
        };
        clearSignupCredentials();
      }
      showTab("signup");
    };
    const lastUser = localStorage.getItem("ptg.lastUsername");
    if (lastUser) { el.querySelector("#in-user").value = lastUser; }
    const rememberInput = loginForm.querySelector("#remember-me");
    if (rememberInput) rememberInput.checked = !!ON.remember;
    const syncLoginFormState = () => {
      const credentials = readLoginCredentials(loginForm);
      LOGIN_FORM_STATE = { username: credentials.username, password: credentials.password };
    };
    ["input", "change", "focusout", "animationstart", "transitionstart"].forEach((eventName) => {
      loginForm.addEventListener(eventName, syncLoginFormState, true);
    });
    const syncAutofilledLogin = () => {
      syncLoginFormState();
      syncAccessSubmitButtons();
    };
    let nativeCredentialRequest = null;
    const requestNativeCredential = () => {
      const manager = navigator.credentials;
      if (!window.isSecureContext || typeof manager?.get !== "function"
        || typeof window.PasswordCredential !== "function") return Promise.resolve(null);
      if (nativeCredentialRequest) return nativeCredentialRequest;
      nativeCredentialRequest = Promise.resolve()
        .then(() => manager.get({ password: true, mediation: "silent" }))
        .then((credential) => {
          if (!el.isConnected || credential?.type !== "password") return null;
          const current = readLoginCredentials(loginForm);
          const nativeSetter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
          if (!current.username.trim() && credential.id) nativeSetter?.call(current.usernameInput, String(credential.id));
          if (!current.password && credential.password) nativeSetter?.call(current.passwordInput, String(credential.password));
          syncAutofilledLogin();
          return readLoginCredentials(loginForm);
        })
        .catch(() => null)
        .finally(() => { nativeCredentialRequest = null; });
      return nativeCredentialRequest;
    };
    el._ptgAutofillSync = syncAutofilledLogin;
    el._ptgNativeCredentialSync = requestNativeCredential;
    requestAnimationFrame(() => { syncAutofilledLogin(); requestNativeCredential(); });
    window.setTimeout(syncAutofilledLogin, 40);
    window.addEventListener("pageshow", syncAutofilledLogin);
    window.addEventListener("popstate", syncAutofilledLogin);
    window.addEventListener("focus", syncAutofilledLogin);
    document.addEventListener("visibilitychange", syncAutofilledLogin);
    el._ptgAutofillTimer = window.setInterval(() => {
      if (!el.isConnected) {
        clearInterval(el._ptgAutofillTimer);
        el._ptgAutofillTimer = 0;
        return;
      }
      syncAutofilledLogin();
    }, 100);
    syncAutofilledLogin();

    // قدرت رمز
    const pw = el.querySelector("#su-pass");
    const bar = el.querySelector("#pw-bar");
    const strength = el.querySelector("#pw-strength");
    if (pw) pw.addEventListener("input", () => {
      const v = pw.value;
      let sc = 0;
      if (v.length >= 8) sc += 40;
      if (/[A-Za-z]/.test(v) && /\d/.test(v)) sc += 30;
      if (/[^A-Za-z0-9]/.test(v)) sc += 15;
      if (v.length >= 12) sc += 15;
      if (strength) strength.hidden = !v.length;
      if (bar) bar.style.width = Math.min(100, sc) + "%";
    });
    return el;
  }

  function fieldError(msg) { const e = document.getElementById("lg-err"); if (e) e.textContent = msg; }

  function normalizeSignupDigits(raw) {
    return String(raw || "")
      .replace(/[۰-۹]/g, digit => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit)))
      .replace(/[٠-٩]/g, digit => String("٠١٢٣٤٥٦٧٨٩".indexOf(digit)));
  }

  function normalizeIranPhone(raw) {
    const compact = normalizeSignupDigits(raw).replace(/\s+/g, "");
    return /^09\d{9}$/.test(compact) ? compact : "";
  }

  function collectSignup() {
    const g = (id) => (document.getElementById(id)?.value || "").trim();
    const rawPhone = g("su-phone");
    const educationLevel = selectedRadioValue(document.getElementById("su-degree-group"));
    const student = STUDENT_EDUCATION_LEVELS.includes(educationLevel);
    return {
      first_name: g("su-first"), last_name: g("su-last"), username: g("su-user"),
      student_id: student ? normalizeSignupDigits(g("su-sid")) : "",
      phone: normalizeIranPhone(rawPhone) || rawPhone,
      education_level: educationLevel,
      major: normalizeMajorText(document.getElementById("su-major")?.value),
      password: g("su-pass"), password_confirm: g("su-pass-confirm"),
    };
  }

  function signupFieldErrors(d, availability = {}) {
    const majorLength = Array.from(d.major).length;
    const isStudent = STUDENT_EDUCATION_LEVELS.includes(d.education_level);
    const isNonStudent = d.education_level === NON_STUDENT_EDUCATION_LEVEL;
    const usernameKey = normalizedSignupUsername(d.username);
    const usernameAvailability = availability.username || {};
    const sidAvailability = availability.student_id || {};
    const reserved = RESERVED_USERNAMES.has(usernameKey);
    const usernameTaken = usernameAvailability.value === usernameKey && usernameAvailability.status === "taken";
    const sidTaken = isStudent && sidAvailability.value === d.student_id && sidAvailability.status === "taken";
    return {
      "su-first": d.first_name.length < 2 ? "نام را با دست‌کم ۲ نویسه کامل کن."
        : d.first_name.length > 24 ? "نام نباید بیش از ۲۴ نویسه باشد." : "",
      "su-last": d.last_name.length < 2 ? "نام خانوادگی را با دست‌کم ۲ نویسه کامل کن."
        : d.last_name.length > 32 ? "نام خانوادگی نباید بیش از ۳۲ نویسه باشد." : "",
      "su-user": reserved ? "این نام کاربری قابل استفاده نیست."
        : !/^[A-Za-z0-9._]{3,20}$/.test(d.username) ? "نام کاربری باید ۳ تا ۲۰ نویسهٔ انگلیسی، عدد، نقطه یا زیرخط باشد."
          : usernameTaken ? "این نام کاربری قبلاً گرفته شده است." : "",
      "su-degree-group": EDUCATION_LEVELS.includes(d.education_level) ? "" : "مقطع تحصیلی را انتخاب کن.",
      "su-major": !d.major ? (isNonStudent ? "رشته یا حوزهٔ فعالیت را وارد کن." : "رشتهٔ تحصیلی را وارد کن.")
        : majorLength > 80 ? "رشته یا حوزهٔ فعالیت باید حداکثر ۸۰ نویسه باشد." : "",
      "su-sid": !isStudent ? "" : !/^\d{6,15}$/.test(d.student_id) ? "شمارهٔ دانشجویی را درست وارد کن."
        : sidTaken ? "این شمارهٔ دانشجویی قبلاً ثبت شده است." : "",
      "su-phone": normalizeIranPhone(d.phone) ? "" : "شمارهٔ تلفن همراه را درست وارد کن.",
      "su-pass": d.password.length < 8 ? "رمز عبور باید دست‌کم ۸ نویسه باشد."
        : (/^\d+$/.test(d.password) ? "رمز عبور نباید فقط از عدد تشکیل شود." : ""),
      "su-pass-confirm": d.password_confirm === d.password && d.password_confirm ? "" : "رمز عبور و تکرار آن یکسان نیستند.",
    };
  }

  function validateSignup(d, availability = {}) {
    return Object.values(signupFieldErrors(d, availability)).find(Boolean) || null;
  }

  function askLogin() {
    LOGIN_FORM_STATE = { username: "", password: "" };
    return new Promise((resolve) => {
      const el = loginSheet();
      const done = (d) => {
        LOGIN_FORM_STATE = { username: "", password: "" };
        if (el._ptgAutofillTimer) clearInterval(el._ptgAutofillTimer);
        if (el._ptgAutofillSync) {
          window.removeEventListener("focus", el._ptgAutofillSync);
          window.removeEventListener("pageshow", el._ptgAutofillSync);
          window.removeEventListener("popstate", el._ptgAutofillSync);
          document.removeEventListener("visibilitychange", el._ptgAutofillSync);
        }
        el._ptgAutofillTimer = 0;
        el._ptgCleanupAuthMascot?.();
        el.remove();
        document.documentElement.classList.remove("ptg-auth-open");
        document.body.classList.remove("ptg-auth-open");
        resolve(d);
      };

      const fail = (e) => { fieldError(e.message || "ثبت نشد"); };
      const failLogin = (error) => {
        const status = Number(error?.status);
        const serverMessage = typeof error?.data?.error === "string" ? error.data.error.trim() : "";
        if (!Number.isFinite(status) || status <= 0 || status >= 500) {
          fieldError("ارتباط با سرور برقرار نشد؛ لطفاً دوباره تلاش کن.");
          return;
        }
        fieldError(serverMessage || (status === 401
          ? "نام کاربری یا رمز عبور اشتباه است"
          : "ورود انجام نشد؛ لطفاً دوباره تلاش کن."));
      };

      el.querySelector("#pane-login").onsubmit = async (ev) => {
        ev.preventDefault();
        if (el._ptgLoginState.pending) return;
        const form = ev.currentTarget;
        const btn = form.querySelector('button[type="submit"]');
        const releaseSubmit = () => {
          el._ptgLoginState.pending = false;
          btn.removeAttribute("aria-busy");
          btn.textContent = "ورود";
          el._ptgSyncAccessSubmitButtons();
        };
        el._ptgLoginState.pending = true;
        btn.disabled = true;
        btn.setAttribute("aria-busy", "true");
        btn.textContent = "در حال ورود…";
        fieldError("");
        el._ptgClearLoginFieldErrors?.();
        const captureLoginValues = () => {
          const credentials = el._ptgReadLoginCredentials(form);
          LOGIN_FORM_STATE = { username: credentials.username, password: credentials.password };
        };
        try {
          captureLoginValues();
          // A few browser stores do not expose a silent credential until a form
          // submission starts. Query the native credential store where supported,
          // then sample the real controls for a short, bounded window without
          // stealing focus or asking the user to touch either field.
          await Promise.race([
            el._ptgNativeCredentialSync?.() || Promise.resolve(null),
            new Promise((resolve) => window.setTimeout(resolve, 350)),
          ]);
          for (let frame = 0; frame < 8 && !(LOGIN_FORM_STATE.username.trim() && LOGIN_FORM_STATE.password); frame += 1) {
            await new Promise((resolve) => requestAnimationFrame(resolve));
            if (!el.isConnected) return;
            captureLoginValues();
          }
          if (!el.isConnected) return;
          captureLoginValues();
          const username = LOGIN_FORM_STATE.username.trim();
          const password = LOGIN_FORM_STATE.password;
          if (!username || !password) {
            if (!username) el._ptgSetLoginFieldError?.("username", "نام کاربری را وارد کن.");
            if (!password) el._ptgSetLoginFieldError?.("password", "رمز عبور را وارد کن.");
            releaseSubmit();
            return;
          }
          const d = await api("/api/login", { username, password });
          if (!el.isConnected) return;
          if (!d || typeof d !== "object" || d.ok !== true) {
            throw Object.assign(new Error("پاسخ ورود از سرور کامل نبود"), { status: 502 });
          }
          if (d.role === "admin") {
            if (typeof d.token !== "string" || !d.token.trim()) {
              throw Object.assign(new Error("پاسخ ورود از سرور کامل نبود"), { status: 502 });
            }
            clearPlayer();
            sessionStorage.setItem("ptg.admin", d.token);
            await el._ptgCelebrateAuthMascot?.();
            if (!el.isConnected) return;
            done(d);
            return;
          }
          if (typeof d.player_token !== "string" || !d.player_token.trim()
            || typeof d.name !== "string" || !d.name.trim()
            || !Number.isSafeInteger(d.player_id) || d.player_id < 1) {
            throw Object.assign(new Error("پاسخ ورود از سرور کامل نبود"), { status: 502 });
          }
          sessionStorage.removeItem("ptg.admin");
          const remember = form.querySelector("#remember-me")?.checked === true;
          saveSession(d, remember);
          await el._ptgCelebrateAuthMascot?.();
          if (!el.isConnected) return;
          done(d);
        } catch (error) {
          if (!el.isConnected) return;
          releaseSubmit();
          failLogin(error);
        }
      };

      el.querySelector("#pane-signup").onsubmit = async (ev) => {
        ev.preventDefault();
        const signupState = el._ptgSignupState;
        if (signupState.pending) return;
        if (signupState.step === 1) {
          const invalidField = el._ptgFindSignupErrorField(1);
          el._ptgSyncAccessSubmitButtons(true);
          if (invalidField) el._ptgFocusSignupField(invalidField);
          else el._ptgSetSignupStep(2, true);
          return;
        }
        const invalidIdentityField = el._ptgFindSignupErrorField(1);
        if (invalidIdentityField) {
          el._ptgSetSignupStep(1);
          el._ptgSyncAccessSubmitButtons(true);
          el._ptgFocusSignupField(invalidIdentityField);
          return;
        }
        const invalidDetailsField = el._ptgFindSignupErrorField(2);
        if (invalidDetailsField) {
          el._ptgSyncAccessSubmitButtons(true);
          el._ptgFocusSignupField(invalidDetailsField);
          return;
        }
        const d = collectSignup();
        const err = el._ptgValidateSignup(d);
        if (err) {
          const errorMap = el._ptgSignupFieldErrors(d);
          const invalidField = Object.keys(errorMap).find(id => errorMap[id]) || "";
          const invalidStep = ["su-first", "su-last", "su-user"].includes(invalidField) ? 1 : 2;
          el._ptgSetSignupStep(invalidStep);
          el._ptgSyncAccessSubmitButtons(true);
          el._ptgFocusSignupField(invalidField);
          return;
        }
        const btn = ev.currentTarget.querySelector("#signup-submit");
        signupState.pending = true;
        btn.setAttribute("aria-busy", "true");
        btn.textContent = "در حال ساخت…";
        fieldError("");
        el._ptgSyncAccessSubmitButtons();
        try {
          const res = await api("/api/register", d);
          if (!el.isConnected) return;
          saveSession(res);
          await el._ptgCelebrateAuthMascot?.();
          if (!el.isConnected) return;
          done(res);
        } catch (e) {
          if (!el.isConnected) return;
          signupState.pending = false;
          btn.removeAttribute("aria-busy");
          btn.textContent = "ساخت حساب";
          el._ptgSyncAccessSubmitButtons();
          fail(e);
        }
      };
    });
  }

  function showAdminShellError(root, message) {
    root.replaceChildren();
    const panel = document.createElement("section");
    panel.className = "admin-mount-error";
    panel.setAttribute("role", "alert");
    panel.style.cssText = "position:fixed;inset:0;z-index:9999;display:grid;place-items:center;padding:20px;background:#090f1d;color:#eef6ff";
    const card = document.createElement("div");
    card.className = "admin-mount-error-card";
    card.style.cssText = "width:min(520px,100%);padding:28px;border:1px solid #375477;border-radius:18px;background:#122444;text-align:center";
    const title = document.createElement("h1");
    title.textContent = "پنل مدیریت بارگذاری نشد";
    const detail = document.createElement("p");
    detail.textContent = message || "اتصال به سرور برقرار نشد.";
    const retry = document.createElement("button");
    retry.type = "button"; retry.className = "btn primary"; retry.textContent = "تلاش دوباره";
    retry.style.cssText = "min-height:44px;padding:8px 14px;border:0;border-radius:10px;background:#60d8f6;color:#081629;font-weight:800";
    const back = document.createElement("button");
    back.type = "button"; back.className = "btn ghost"; back.textContent = "بازگشت به بازی";
    back.style.cssText = "min-height:44px;padding:8px 14px;border:1px solid #496386;border-radius:10px;background:#1b3153;color:#eef6ff;font-weight:800";
    retry.onclick = () => openAdminPanel();
    back.onclick = () => {
      sessionStorage.removeItem("ptg.admin");
      location.reload();
    };
    const actions = document.createElement("div");
    actions.className = "row";
    actions.append(retry, back);
    card.append(title, detail, actions);
    panel.append(card);
    root.append(panel);
  }

  async function openAdminPanel() {
    if (!sessionStorage.getItem("ptg.admin")) return false;
    // Keep the organizer UI on its own route and document, never over the player lobby.
    location.replace("/organizer");
    return true;
  }

  function persistPlayerSession() {
    const fields = {
      player: ON.playerToken, name: ON.playerName, sid: ON.studentId,
      un: ON.username, major: ON.major,
    };
    const target = ON.remember ? localStorage : sessionStorage;
    const other = ON.remember ? sessionStorage : localStorage;
    for (const key of PLAYER_SESSION_KEYS) {
      const value = String(fields[key] ?? "");
      if (value) target.setItem(`ptg.${key}`, value);
      else target.removeItem(`ptg.${key}`);
      other.removeItem(`ptg.${key}`);
    }
    if (ON.remember) localStorage.setItem("ptg.remember", "1");
    else localStorage.removeItem("ptg.remember");
  }

  function clearPlayer({ preserveRecoverableGame = false } = {}) {
    ON.playerToken = ""; ON.playerName = ""; ON.playerId = null;
    ON.username = ""; ON.studentId = ""; ON.major = ""; ON.remember = false;
    for (const key of PLAYER_SESSION_KEYS) {
      sessionStorage.removeItem(`ptg.${key}`);
      localStorage.removeItem(`ptg.${key}`);
    }
    localStorage.removeItem("ptg.remember");
    if (!preserveRecoverableGame) {
      sessionStorage.removeItem(PRACTICE_TOKEN_KEY);
      localStorage.removeItem(PRACTICE_TOKEN_KEY);
      clearPendingFinish();
    }
    document.querySelectorAll('input[type="password"], input[data-ptg-password-visibility="ready"]').forEach((input) => {
      input.value = "";
      input.type = "password";
      const toggle = input.closest(".ptg-password-control")?.querySelector(".ptg-password-toggle");
      if (toggle) {
        toggle.setAttribute("aria-pressed", "false");
        toggle.setAttribute("aria-label", "نمایش رمز عبور");
        toggle.title = "نمایش رمز عبور";
        toggle.innerHTML = ptgIcon("eye");
      }
    });
  }

  function saveSession(d, remember = false) {
    ON.playerToken = d.player_token;
    ON.playerName = d.name;
    ON.playerId = d.player_id;
    ON.username = d.username || "";
    ON.studentId = d.student_id || "";
    ON.major = d.major || "";
    ON.remember = !!remember;
    persistPlayerSession();
    localStorage.setItem("ptg.lastUsername", ON.username);   // فقط برای پرکردن فیلد ورود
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
    await ensurePlayer();
    const d = await api("/api/begin-round", {});
    ON.roundToken = d.round_token;
    ON.roundId = d.round_id;
    ON.roundMode = d.mode;
    ON.roundGameIndex = d.game_index || 1;
    ON.roundGamesTotal = d.games_total || 1;
    ON.game = d.game || null;
    ON.total = d.line_count || 0;
    ON.fixed = Number(d.progress?.fixed || 0);
    ON.mistakes = Number(d.progress?.mistakes || 0);
    ON.seq = [];
    ON.startedAt = d.started ? Date.now() : 0;
    return d;
  }

  async function freePlayGames() {
    await ensurePlayer();
    let lastError;
    for (let attempt = 0; attempt < 2; attempt++) {
      try { return await api("/api/free-play/games", undefined, "GET"); }
      catch (error) {
        lastError = error;
        const retryable = !error.status || error.status === 429 || error.status >= 500;
        if (!retryable || attempt === 1) throw error;
        await new Promise((resolve) => setTimeout(resolve, 350));
      }
    }
    throw lastError || new Error("فهرست بازی‌ها دریافت نشد");
  }

  async function freePlayStart({ mode, lang = "js", level = 2 } = {}) {
    await ensurePlayer();
    const selectedLanguage = String(mode || "").startsWith("practice_") ? "math" : lang;
    const result = await api("/api/free-play/start", { mode, lang: selectedLanguage, level });
    savePracticeToken(result.practice_token || "");
    return result;
  }

  async function freePlayResume() {
    const token = readPracticeToken();
    if (!token || !ON.playerToken) return null;
    try { return await api("/api/free-play/resume", { practice_token: token }); }
    catch (error) {
      if (error.status === 410 || error.status === 403) clearPracticeTokenIfCurrent(token);
      if (error.status === 410) return null;
      throw error;
    }
  }

  async function freePlayRoundStart(practiceToken) {
    return api("/api/free-play/round-start", { practice_token: practiceToken });
  }

  async function freePlaySaveState(practiceToken, uiState) {
    return api("/api/free-play/state", { practice_token: practiceToken, ui_state: uiState }, "POST", true);
  }

  async function freePlayProgress(practiceToken, response, uiState) {
    return api("/api/free-play/progress", { practice_token: practiceToken, response, ui_state: uiState });
  }

  async function freePlayAbandon(practiceToken) {
    try {
      const result = await api("/api/free-play/abandon", { practice_token: practiceToken });
      clearPracticeTokenIfCurrent(practiceToken);
      return result;
    } catch (error) {
      if (error.status === 410) clearPracticeTokenIfCurrent(practiceToken);
      throw error;
    }
  }

  async function freePlayFinish(practiceToken, { response, forfeit, reason, recoveryContext } = {}) {
    const body = { practice_token: String(practiceToken || ""), response, forfeit: !!forfeit, reason };
    writePendingFinish({ kind: "practice", token: body.practice_token, body, context: recoveryContext || null });
    try {
      const result = await api("/api/free-play/finish", body);
      if (result?.ok) clearPracticeTokenIfCurrent(practiceToken);
      return result;
    } catch (error) {
      const authFailure = isPlayerAuthFailure(error);
      const needsAccountSwitch = error.status === 403;
      if (error.status && error.status !== 429 && error.status < 500 && !authFailure && !needsAccountSwitch) {
        clearPendingFinish(practiceToken);
      }
      ON.lastError = String(error.message || error);
      return { ok: false, error: ON.lastError, status: error.status, needsAccountSwitch,
        recoverable: authFailure || needsAccountSwitch || !error.status || error.status === 429 || error.status >= 500 };
    }
  }

  async function resumeRound() {
    if (!API || !ON.playerToken) return null;
    const d = await api("/api/current-round", undefined, "GET");
    if (!d?.active) return null;
    ON.roundToken = d.round_token;
    ON.roundId = d.round_id;
    ON.roundMode = d.mode;
    ON.roundGameIndex = d.game_index || 1;
    ON.roundGamesTotal = d.games_total || 1;
    ON.game = d.game || null;
    ON.total = d.line_count || 0;
    ON.fixed = Number(d.progress?.fixed || 0);
    ON.mistakes = Number(d.progress?.mistakes || 0);
    ON.startedAt = d.started ? Date.now() : 0;
    return d;
  }

  async function startRound() {
    if (!API || !ON.roundToken) throw new Error("دور فعالی وجود ندارد");
    const d = await api("/api/round-start", { round_token: ON.roundToken });
    ON.startedAt = Date.now();
    ON.serverStart = d.started_at;
    return d;
  }

  async function progress(response, uiState = undefined) {
    if (!API || !ON.roundToken) throw new Error("دور فعالی وجود ندارد");
    const payload = { round_token: ON.roundToken, response };
    if (uiState !== undefined) payload.ui_state = uiState;
    const d = await api("/api/round-progress", payload);
    ON.fixed = Number(d.correct_units || 0);
    ON.mistakes = Number(d.mistakes || 0);
    return d;
  }

  async function saveRoundState(uiState) {
    if (!API || !ON.roundToken) throw new Error("دور فعالی وجود ندارد");
    // A short same-origin fetch with keepalive survives an immediate page reload.
    return api("/api/round-state", { round_token: ON.roundToken, ui_state: uiState }, "POST", true);
  }

  /* ---------------- هر کلیک legacy ---------------- */
  async function click(index) {
    if (!API || !ON.roundToken) return null;
    try {
      const d = await api("/api/click", { round_token: ON.roundToken, index });
      if (d.correct) {
        ON.fixed = d.fixed;
        ON.seq.push(index);
      } else {
        ON.mistakes = d.mistakes || ON.mistakes + 1;
        ON.fixed = 0;
        ON.seq = [];                        // خطا ترتیب تأییدشده را از نو آغاز می‌کند
      }
      return d;                             // { correct, fixed, total, done, mistakes }
    } catch (e) {
      ON.lastError = String(e.message || e);
      return { correct: null, error: ON.lastError };
    }
  }

  /* ---------------- پایان دور ---------------- */
  async function finish({ response, secondsLeft, clientScore, choice, forfeit, reason, recoveryContext } = {}) {
    if (!API || !ON.roundToken) return null;
    const roundToken = String(ON.roundToken);
    const body = {
      round_token: roundToken, response, choice, forfeit: !!forfeit, reason,
      client_score: clientScore,
      seconds_left: Math.max(0, Math.round(Number(secondsLeft) || 0)),
    };
    writePendingFinish({ kind: "contest", token: roundToken, body, context: recoveryContext || null });
    try { return await api("/api/finish-round", body); }
    catch (error) {
      const authFailure = isPlayerAuthFailure(error);
      const needsAccountSwitch = error.status === 403;
      if (error.status && error.status !== 429 && error.status < 500 && !authFailure && !needsAccountSwitch) {
        clearPendingFinish(roundToken);
      }
      ON.lastError = String(error.message || error);
      return { ok: false, error: ON.lastError, status: error.status, needsAccountSwitch,
        recoverable: authFailure || needsAccountSwitch || !error.status || error.status === 429 || error.status >= 500 };
    }
  }

  async function recoverPendingFinish() {
    if (finishRecoveryPromise) return finishRecoveryPromise;
    const pending = readPendingFinish();
    if (!pending) return null;
    if (!ON.playerToken) return { pending: true, ok: false, recoverable: true, error: "برای بازیابی نتیجه، دوباره وارد حساب شو." };
    if (pending.owner && ON.username && pending.owner !== ON.username) {
      return { pending: true, ok: false, recoverable: true, needsAccountSwitch: true,
        error: `این نتیجه متعلق به حساب «${pending.owner}» است؛ با همان حساب وارد شو.` };
    }
    finishRecoveryPromise = (async () => {
      const practice = pending.kind === "practice";
      const context = pending.context || null;
      const recovered = (result) => ({ pending: true, ok: true, kind: pending.kind,
        token: pending.token, context, result });
      if (!practice) {
        const roundId = Number(context?.payload?.round_id);
        if (Number.isSafeInteger(roundId) && roundId > 0) {
          try {
            const saved = await api(`/api/round-result?round_id=${encodeURIComponent(roundId)}`, undefined, "GET");
            if (saved?.finished && saved.result?.ok) return recovered(saved.result);
          } catch (error) {
            if (isPlayerAuthFailure(error)) return { pending: true, ok: false, recoverable: true,
              error: String(error.message || error), status: error.status };
            if (error.status === 403) return { pending: true, ok: false, recoverable: true,
              needsAccountSwitch: true, error: String(error.message || error), status: error.status };
            // A transient lookup failure must not prevent an idempotent finish retry.
          }
        }
      }
      const path = practice ? "/api/free-play/finish" : "/api/finish-round";
      const tokenField = practice ? "practice_token" : "round_token";
      const body = { ...pending.body, [tokenField]: pending.token };
      try {
        const result = await api(path, body);
        if (result?.ok) return recovered(result);
        return { pending: true, ok: false, recoverable: true, error: "سرور هنوز نتیجه را تأیید نکرده است." };
      } catch (error) {
        const authFailure = isPlayerAuthFailure(error);
        const needsAccountSwitch = error.status === 403;
        const retryable = !error.status || error.status === 429 || error.status >= 500;
        const keepPending = retryable || authFailure || needsAccountSwitch;
        if (!keepPending) clearPendingFinish(pending.token);
        return { pending: keepPending, ok: false, recoverable: keepPending,
          needsAccountSwitch, error: String(error.message || error), status: error.status };
      }
    })();
    try { return await finishRecoveryPromise; }
    finally { finishRecoveryPromise = null; }
  }

  function acknowledgeFinish() {
    const pending = readPendingFinish();
    if (!pending) return false;
    clearPendingFinish(pending.token);
    if (pending.kind === "practice") clearPracticeTokenIfCurrent(pending.token);
    return true;
  }

  async function leaderboard() {
    if (!API) return null;
    try { return await api("/api/scores", null, "GET"); } catch { return null; }
  }

  /* ---------------- جدول: همیشه از سرور ---------------- */
  function sectionPage(title, id, showMainHeader = false) {
    const setup = document.getElementById("scr-setup");
    window.PTGClearProfileThemeSync?.();
    setup.querySelector(".member-page")?.remove();
    const sharedFooter = setup.querySelector(":scope > .ptg-site-footer");
    sharedFooter?.removeAttribute("hidden");
    const mainHeader = setup.querySelector(":scope > .lobby-nav");
    if (showMainHeader) mainHeader?.removeAttribute("hidden");
    else mainHeader?.setAttribute("hidden", "");
    setup.classList.add("lobby-active");
    setup.querySelector(".lobby-main").hidden = true;
    const page = document.createElement("main");
    page.className = "member-page";
    page.id = id;
    page.innerHTML = `<header class="member-page-heading"><div><span class="member-page-kicker">PLAY THE GAME</span><h1></h1></div><button id="btn-back-home" type="button">${ptgIcon("arrowBack")}<span>بازگشت به صفحهٔ اصلی</span></button></header>`;
    page.querySelector("h1").textContent = title;
    page.querySelector("#btn-back-home").onclick = home;
    setup.append(page);
    if (sharedFooter) setup.append(sharedFooter);
    setup.scrollTop = 0;
    return page;
  }

  function clearReturnedRoundDisplay() {
    if (window.PTGQuizClient?.clearRoundDisplay) {
      window.PTGQuizClient.clearRoundDisplay();
      return;
    }
    ["board", "alt-stage", "alt-hud", "graph-stage", "predict-code", "predict-choices", "win-code", "lose-code"]
      .forEach((id) => document.getElementById(id)?.replaceChildren());
    ["alt-hint", "g-hint", "out-strip-txt", "win-title", "win-sub", "win-output", "lose-title", "lose-sub", "lose-output"]
      .forEach((id) => { const element = document.getElementById(id); if (element) element.textContent = ""; });
    ["flash-bar", "out-strip", "board", "alt-stage-wrap", "graph-stage-wrap", "predict-stage"]
      .forEach((id) => { const element = document.getElementById(id); if (element) {
        element.hidden = true; element.style.setProperty("display", "none", "important");
      } });
    ["win-code-wrap", "lose-code", "btn-lose-show", "btn-lose-same", "acc-output-label"]
      .forEach((id) => { const element = document.getElementById(id); if (element) element.style.display = "none"; });
    ["ov-ready", "ov-win", "ov-lose", "ov-output"].forEach((id) => ov(id, false));
    ["ov-win", "ov-lose"].forEach((id) => {
      const element = document.getElementById(id);
      if (element) { delete element.dataset.outcome; element.querySelector(".result-sheet")?.removeAttribute("data-outcome"); }
    });
    const defaults = { "hud-progress-lbl": "خط‌های درست", "hud-progress": "0/0", "hud-score": "0",
      "hud-mult": "×1", "hud-lang": "—", "hud-level": "—", "hud-clock": "00:00" };
    Object.entries(defaults).forEach(([id, value]) => { const element = document.getElementById(id); if (element) element.textContent = value; });
    ["g-budget", "g-left", "g-hops", "g-record"].forEach((id) => {
      const element = document.getElementById(id); if (element) element.textContent = "0";
    });
    const minHops = document.getElementById("g-minhops"); if (minHops) minHops.textContent = "6";
    const flashCount = document.getElementById("flash-n"); if (flashCount) flashCount.textContent = "۸";
    const flashFill = document.getElementById("flash-fill"); if (flashFill) flashFill.style.width = "0%";
    const hudFill = document.getElementById("hud-fill");
    if (hudFill) { hudFill.textContent = "کدِ درست را می‌بینی — فقط بگو خروجی چیست (کلید ۱ تا ۴)"; hudFill.style.display = "none"; }
    const bar = document.getElementById("hud-bar"); if (bar) bar.style.width = "0%";
    const progress = document.querySelector(".prog"); if (progress) progress.style.display = "none";
  }

  function home() {
    clearReturnedRoundDisplay();
    window.PTGClearProfileThemeSync?.();
    document.querySelector(".member-page")?.remove();
    const setup = document.getElementById("scr-setup");
    setup.classList.add("lobby-active");
    setup.querySelector(":scope > .lobby-nav")?.removeAttribute("hidden");
    setup.querySelector(".lobby-main").hidden = false;
    setup.querySelector(":scope > .ptg-site-footer")?.removeAttribute("hidden");
    fetchActive().then(paintActiveCard);
  }

  async function refreshBoard() {
    const page = sectionPage("جدول افتخار", "rankings", true);
    const card = document.createElement("section");
    card.className = "member-card rank-card";
    card.setAttribute("aria-busy", "true");
    card.innerHTML = `<div class="rank-loading" role="status" aria-label="در حال دریافت رتبه‌ها">
      <span class="rank-loading-mascot" aria-hidden="true">${robotSvg("ptg-robot-status")}</span>
      <span class="rank-skeleton rank-skeleton-title"></span>
      <span class="rank-skeleton"></span><span class="rank-skeleton"></span><span class="rank-skeleton"></span>
    </div>`;
    page.append(card);
    const rows = await leaderboard();
    card.setAttribute("aria-busy", "false");
    if (!rows?.length) {
      const empty = document.createElement("div");
      empty.className = rows ? "rank-empty" : "rank-empty rank-error";
      empty.innerHTML = `<div class="rank-empty-scene" aria-hidden="true">
          <span class="rank-empty-icon">${ptgArtworkSvg("emptyBoard")}</span>
          <span class="rank-empty-robot">${robotSvg("ptg-robot-board")}</span>
        </div>
        <div class="rank-empty-copy"><span class="rank-empty-kicker">جدول افتخار</span>
          <h2>${rows ? "هنوز نتیجه‌ای برای این مرحله ثبت نشده است" : "دریافت رتبه‌ها ممکن نشد"}</h2>
          <p>${rows ? "پس از ثبت نخستین بازی، رتبه‌ها و امتیازها در این بخش نمایش داده می‌شوند." : "اتصال را بررسی کن و دوباره تلاش کن."}</p></div>`;
      if (!rows) {
        const retry = document.createElement("button");
        retry.className = "rank-retry";
        retry.type = "button";
        retry.textContent = "تلاش دوباره";
        retry.onclick = () => refreshBoard();
        empty.append(retry);
      }
      card.replaceChildren(empty);
      return;
    }
    const podium = document.createElement("div");
    podium.className = "rank-podium";
    podium.dataset.count = String(Math.min(rows.length, 3));
    podium.setAttribute("role", "list");
    podium.setAttribute("aria-label", "سه رتبهٔ نخست جدول افتخار");
    rows.slice(0, 3).forEach((row, i) => {
      const rankValue = i + 1;
      const entry = document.createElement("article");
      entry.className = "rank-podium-card";
      entry.dataset.rank = String(rankValue);
      entry.setAttribute("role", "listitem");
      const rank = document.createElement("span");
      rank.className = "rank-podium-rank rank-number";
      rank.textContent = faNumber(rankValue);
      rank.setAttribute("aria-label", `رتبهٔ ${faNumber(rankValue)}`);
      const avatar = document.createElement("span");
      avatar.className = "rank-avatar rank-podium-avatar";
      avatar.setAttribute("aria-hidden", "true");
      window.PTGRenderAvatar?.(avatar, { avatar: row.avatar || "", name: row.name });
      const name = document.createElement("span");
      name.className = "rank-podium-name";
      name.textContent = row.name || "بازیکن";
      const metrics = document.createElement("span");
      metrics.className = "rank-podium-metrics";
      const score = document.createElement("span");
      score.className = "rank-podium-stat";
      const scoreValue = document.createElement("b");
      scoreValue.className = "rank-podium-score";
      scoreValue.textContent = faNumber(row.score);
      const scoreLabel = document.createElement("small");
      scoreLabel.textContent = "امتیاز";
      score.append(scoreValue, scoreLabel);
      const games = document.createElement("span");
      games.className = "rank-podium-stat rank-podium-games";
      const gamesValue = document.createElement("b");
      gamesValue.className = "rank-podium-games-value";
      gamesValue.textContent = toPersianDigits(row.lines || "—");
      const gamesLabel = document.createElement("small");
      gamesLabel.textContent = "بازی";
      games.append(gamesValue, gamesLabel);
      metrics.append(score, games);
      entry.append(rank, avatar, name, metrics);
      podium.append(entry);
    });
    card.replaceChildren(podium);
    if (rows.length <= 3) return;

    const list = document.createElement("div");
    list.className = "rank-list";
    list.setAttribute("role", "table");
    list.setAttribute("aria-label", "ادامهٔ جدول رتبه‌ها");
    const head = document.createElement("div");
    head.className = "rank-row rank-head";
    head.setAttribute("role", "row");
    head.innerHTML = `<span role="columnheader">رتبه</span><span aria-hidden="true"></span><span role="columnheader">بازیکن</span><span role="columnheader">بازی‌ها</span><span role="columnheader">امتیاز</span>`;
    list.append(head);
    rows.slice(3).forEach((row, offset) => {
      const line = document.createElement("div");
      line.className = "rank-row rank-player";
      line.setAttribute("role", "row");
      const rank = document.createElement("span");
      rank.className = "rank-number";
      rank.setAttribute("role", "cell");
      rank.textContent = faNumber(offset + 4);
      const avatar = document.createElement("span");
      avatar.className = "rank-avatar";
      avatar.setAttribute("aria-hidden", "true");
      window.PTGRenderAvatar?.(avatar, { avatar: row.avatar || "", name: row.name });
      const name = document.createElement("span");
      name.className = "rank-player-name";
      name.setAttribute("role", "cell");
      name.textContent = row.name || "بازیکن";
      const games = document.createElement("span");
      games.className = "rank-player-games";
      games.setAttribute("role", "cell");
      games.textContent = toPersianDigits(row.lines || "—");
      const score = document.createElement("span");
      score.className = "rank-player-score";
      score.setAttribute("role", "cell");
      score.textContent = faNumber(row.score);
      line.append(rank, avatar, name, games, score);
      list.append(line);
    });
    card.append(list);
  }

  /* ---------------- فرم خصوصیِ بازخورد برای اعضای واردشده ---------------- */
  function feedbackSheet() {
    let el = document.getElementById("ov-feedback");
    if (el) return el;
    el = document.createElement("div");
    el.id = "ov-feedback";
    el.hidden = true;
    el.innerHTML = `
      <section class="feedback-sheet" role="dialog" aria-modal="true" aria-labelledby="feedback-title" tabindex="-1">
        <header><div><span class="feedback-kicker">صدای تو مهم است</span><h2 id="feedback-title">بازخورد برای برگزارکننده</h2></div>
          <div class="feedback-head-actions"><button type="button" class="feedback-close" aria-label="بستن">×</button></div></header>
        <div class="feedback-hero"><div class="feedback-mascot" aria-hidden="true">${robotSvg("ptg-robot-feedback")}</div>
          <p class="feedback-intro">ایده، انتقاد یا گزارش باگت را بنویس؛ پیام با نام حسابت به پنل مدیریت می‌رسد.</p></div>
        <form id="feedback-form">
          <label for="feedback-kind">موضوع پیام</label>
          <div id="feedback-kind" data-ptg-choice data-label="موضوع پیام" data-options='[["bug","گزارش باگ"],["idea","پیشنهاد"],["other","انتقاد یا پیام دیگر"]]' data-value="bug" data-default-value="bug"></div>
          <label for="feedback-message">پیامت</label>
          <textarea id="feedback-message" minlength="8" maxlength="2000" rows="5" required placeholder="چه چیزی را می‌توانیم بهتر کنیم؟"></textarea>
          <div class="feedback-counter"><span id="feedback-count">۰ / ۲٬۰۰۰</span><span>حداقل ۸ نویسه</span></div>
          <p id="feedback-status" class="feedback-status" role="status" aria-live="polite"></p>
          <div class="feedback-actions"><button type="button" class="feedback-cancel">انصراف</button><button type="submit" class="feedback-submit">ارسال پیام</button></div>
        </form>
      </section>`;
    document.body.appendChild(el);
    window.PTGChoiceControl?.enhanceAll(el);
    const form = el.querySelector("#feedback-form");
    const text = el.querySelector("#feedback-message");
    const count = el.querySelector("#feedback-count");
    const status = el.querySelector("#feedback-status");
    const submit = el.querySelector(".feedback-submit");
    let closeTimer = 0;
    let submitting = false;
    const syncSubmitState = () => {
      submit.disabled = submitting || text.value.trim().length < 8 || text.value.length > 2000;
    };
    const close = () => { clearTimeout(closeTimer); el.hidden = true; };
    el.querySelector(".feedback-close").onclick = close;
    el.querySelector(".feedback-cancel").onclick = close;
    el.addEventListener("click", (event) => { if (event.target === el) close(); });
    el.addEventListener("keydown", (event) => {
      if (event.key === "Escape") { event.preventDefault(); close(); }
    });
    text.addEventListener("input", () => {
      count.textContent = `${text.value.length.toLocaleString("fa-IR")} / ۲٬۰۰۰`;
      syncSubmitState();
    });
    form.addEventListener("change", syncSubmitState);
    syncSubmitState();
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (text.value.trim().length < 8) { syncSubmitState(); return; }
      if (!ON.playerToken) { status.textContent = "برای ارسال پیام دوباره وارد حسابت شو."; status.className = "feedback-status error"; return; }
      submitting = true;
      syncSubmitState();
      status.textContent = "در حال ارسال…";
      status.className = "feedback-status";
      try {
        const result = await api("/api/feedback", {
          kind: el.querySelector("#feedback-kind").value,
          message: text.value,
        });
        status.textContent = result.message || "پیامت با موفقیت ارسال شد. ممنون!";
        status.className = "feedback-status success";
        form.reset();
        count.textContent = "۰ / ۲٬۰۰۰";
        closeTimer = setTimeout(close, 1200);
      } catch (error) {
        status.textContent = error.message || "پیام ارسال نشد؛ دوباره تلاش کن.";
        status.className = "feedback-status error";
      } finally {
        submitting = false;
        syncSubmitState();
      }
    });
    return el;
  }

  function openFeedback() {
    if (!ON.playerToken) { toast("برای ارسال بازخورد ابتدا وارد حساب کاربری شو", 2600); return; }
    const el = feedbackSheet();
    el.hidden = false;
    el.querySelector("#feedback-message").focus();
  }

  /* ---------------- وضعیت مسابقه ---------------- */
  let _activeCache = null;

  async function fetchActive() {
    try {
      _activeCache = await api("/api/active", null, "GET");
      if (_activeCache && _activeCache.now) {
        _serverSkew = _activeCache.now - Math.floor(Date.now() / 1000);
      }
      return _activeCache;
    } catch { return null; }
  }

  function paintActiveCard() {
    const a = _activeCache;
    const card = document.getElementById("today-card");
    if (card) {
      card.classList.remove("is-loading");
      card.setAttribute("aria-busy", "false");
    }
    if (!a) {
      const openEl = document.getElementById("act-open");
      openEl.textContent = "ارتباط با سرور برقرار نشد";
      openEl.dataset.state = "error";
      const start = document.getElementById("btn-play-now");
      if (start) start.disabled = true;
      return;
    }
    const set = (id, v) => { const el = document.getElementById(id); if (el && v != null) el.textContent = v; };
    set("act-stage", a.title || ("مرحلهٔ " + faNumber(a.stage)));
    const gameNames = Array.isArray(a.games_names) && a.games_names.length
      ? a.games_names : [a.mode_name || "—"];
    set("act-mode", gameNames.length > 1 ? `${faNumber(gameNames.length)} بازی در این مسابقه` : gameNames[0]);
    const gameList = document.getElementById("act-games");
    if (gameList) {
      gameList.replaceChildren(...gameNames.map((name, i) => {
        const chip = document.createElement("span");
        chip.className = "lobby-game-chip";
        const mode = Array.isArray(a.games) ? String(a.games[i] || "") : "";
        const artwork = window.PTGArtworkImage?.(mode, `نماد ${String(name)}`, "ptg-image-artwork ptg-lobby-game-artwork");
        if (artwork) chip.append(artwork);
        const label = document.createElement("span");
        label.className = "lobby-game-chip-label";
        label.textContent = `${faNumber(i + 1)} · ${name}`;
        chip.append(label);
        return chip;
      }));
    }
    set("act-lang", ({ js: "JavaScript", py: "Python", cpp: "C++", java: "Java" })[a.lang] || a.lang || "—");
    set("act-level", ({ 1: "آسان", 2: "متوسط", 3: "سخت" })[a.level] || a.level || "—");

    set("act-time", a.time != null ? `${faNumber(a.time)} ثانیه` : "—");

    const btn = document.getElementById("btn-play-now");
    const openEl = document.getElementById("act-open");
    const cd = document.getElementById("act-countdown");

    document.getElementById("act-played").hidden = true;
    if (a.state === "soon" && a.starts_in > 0) {
      if (openEl) { openEl.textContent = "به‌زودی"; openEl.dataset.state = "soon"; }
      if (btn) { btn.disabled = true; btn.textContent = "در انتظار شروع…"; }
      if (cd) { cd.hidden = false; cd.dataset.state = "soon"; startCountdown(cd, a.now + a.starts_in); }
    } else if (a.open) {
      if (openEl) { openEl.textContent = "فعال"; openEl.dataset.state = "active"; }
      if (btn) { btn.disabled = false; btn.textContent = "شروع مسابقه"; }
      if (cd) {
        clearInterval(_cdTimer);
        _cdTimer = 0;
        const endAt = Number(a.end_at || 0);
        if (endAt > 0) {
          cd.hidden = false;
          cd.dataset.state = "closing";
          cd.textContent = `پایان مسابقه: ${stageScheduleLabel(endAt)} به وقت تهران`;
        } else {
          cd.hidden = true;
          delete cd.dataset.state;
        }
      }
    } else {
      if (openEl) { openEl.textContent = "پایان یافته"; openEl.dataset.state = "closed"; }
      if (btn) { btn.disabled = true; btn.textContent = "این مرحله بسته است"; }
      if (cd) { clearInterval(_cdTimer); _cdTimer = 0; cd.hidden = true; }
    }
    syncStageState();
  }

  /* آیا این بازیکن مرحلهٔ فعلی را بازی کرده؟ (هر مرحله یک‌بار) */
  async function syncStageState() {
    if (!ON.playerToken) return null;
    try {
      const d = await api("/api/my-stage", null, "GET");
      if (!d?.ok) return null;
      ON.progress = d;
      const btn = document.getElementById("btn-play-now");
      const chip = document.getElementById("act-played");
      const open = !!_activeCache?.open;
      const progress = d.progress || [];
      if (chip) {
        chip.hidden = !d.games_played;
        chip.textContent = d.games_total > 1
          ? `پیشرفت مسابقه: ${faNumber(d.games_played)} از ${faNumber(d.games_total)} بازی · امتیاز ثبت‌شده: ${faNumber(d.score)}`
          : (d.games_played ? `امتیاز ثبت‌شده: ${faNumber(d.score)}${d.win ? " · برنده" : ""}` : "");
      }
      if (d.played) {
        if (btn) { btn.disabled = true; btn.textContent = "همهٔ بازی‌ها ثبت شد"; }
        const state = document.getElementById("act-open");
        if (state) { state.textContent = "مسابقه تکمیل شد"; state.dataset.state = "complete"; }
      } else if (btn && open) {
        btn.disabled = false;
        btn.textContent = d.games_played
          ? `ادامهٔ مسابقه · بازی ${faNumber(d.next_index)} از ${faNumber(d.games_total)}`
          : (d.games_total > 1 ? `شروع مسابقه · ${faNumber(d.games_total)} بازی` : "شروع مسابقه");
      } else if (btn && !open) {
        btn.disabled = true;
      }
      // نشانه‌گذاری بازی‌های تکمیل‌شده در فهرست خود مسابقه
      const gameList = document.getElementById("act-games");
      if (gameList) [...gameList.children].forEach((el, i) => {
        const item = progress[i];
        const name = (_activeCache?.games_names || [])[i] || "";
        el.classList.toggle("done", !!item?.played);
        const label = el.querySelector(".lobby-game-chip-label");
        if (label) label.textContent = `${faNumber(i + 1)} · ${name}${item?.played ? " · انجام شد" : ""}`;
        else el.textContent = `${faNumber(i + 1)} · ${name}${item?.played ? " · انجام شد" : ""}`;
      });
      return d;
    } catch { return null; }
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

  function freePlayDialog() {
    let dialog = document.getElementById("ptg-free-play-dialog");
    if (dialog) return dialog;
    dialog = document.createElement("dialog");
    dialog.id = "ptg-free-play-dialog";
    dialog.className = "ptg-free-play-dialog";
    dialog.setAttribute("aria-labelledby", "ptg-free-play-title");
    dialog.innerHTML = `
      <div class="ptg-free-play-head">
        <div class="ptg-free-play-title"><span class="ptg-free-play-kicker">FREE PLAY · PRACTICE</span><h2 id="ptg-free-play-title">بازی آزاد</h2></div>
        <span class="ptg-free-play-mascot" aria-hidden="true">${robotSvg("ptg-robot-dialog ptg-robot-free-play", { pose: "gamepad", prop: "gamepad", section: "free-play" })}</span>
        <button id="ptg-free-play-close" type="button" class="ptg-free-play-close" aria-label="بستن">×</button>
      </div>
      <p class="ptg-free-play-copy">یک بازی را برای تمرین انتخاب کن. امتیاز و رکورد تمرین جدا ذخیره می‌شوند و هیچ نتیجه‌ای در جدول مسابقه ثبت نمی‌شود.</p>
      <div class="ptg-free-play-picker">
        <span id="ptg-free-play-mode-label" class="ptg-free-play-label">نوع بازی</span>
        <button id="ptg-free-play-mode-trigger" class="ptg-free-play-picker-trigger" type="button"
                aria-haspopup="listbox" aria-expanded="false" aria-controls="ptg-free-play-mode-list"
                aria-labelledby="ptg-free-play-mode-label ptg-free-play-selected-name" disabled>
          <span id="ptg-free-play-selected-icon" class="ptg-free-play-selected-icon" aria-hidden="true"></span>
          <span id="ptg-free-play-selected-name" class="ptg-free-play-selected-name">در حال دریافت فهرست بازی‌ها…</span>
          <svg class="ptg-free-play-chevron" viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>
        </button>
        <div id="ptg-free-play-mode-panel" class="ptg-free-play-picker-panel" hidden>
          <div id="ptg-free-play-mode-list" class="ptg-free-play-picker-list" role="listbox" tabindex="0"
               aria-labelledby="ptg-free-play-mode-label" aria-activedescendant=""></div>
          <span id="ptg-free-play-scroll-track" class="ptg-free-play-scroll-track" aria-hidden="true"><span></span></span>
          <div id="ptg-free-play-scroll-hint" class="ptg-free-play-scroll-hint" aria-live="polite">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>
            <span>برای دیدن بازی‌های بعدی، فهرست را پیمایش کن</span>
          </div>
        </div>
        <input id="ptg-free-play-mode" type="hidden" value="" disabled>
      </div>
      <p id="ptg-free-play-description" class="ptg-free-play-description" aria-live="polite"></p>
      <div class="ptg-free-play-options">
        <fieldset id="ptg-free-play-lang-wrap" class="ptg-free-play-chip-field" disabled hidden>
          <legend id="ptg-free-play-lang-label" class="ptg-free-play-label">زبان</legend>
          <div id="ptg-free-play-lang" class="ptg-free-play-chip-group" role="radiogroup" aria-labelledby="ptg-free-play-lang-label" aria-disabled="true"></div>
        </fieldset>
        <fieldset id="ptg-free-play-level-wrap" class="ptg-free-play-chip-field" disabled>
          <legend id="ptg-free-play-level-label" class="ptg-free-play-label">سطح</legend>
          <div id="ptg-free-play-level" class="ptg-free-play-chip-group" role="radiogroup" aria-labelledby="ptg-free-play-level-label" aria-disabled="true"></div>
        </fieldset>
      </div>
      <p id="ptg-free-play-status" class="ptg-free-play-status" role="status" aria-live="polite"></p>
      <div class="ptg-free-play-actions"><button id="ptg-free-play-retry" class="ptg-free-play-retry" type="button" hidden>تلاش دوباره برای دریافت فهرست</button><button id="ptg-free-play-start" type="button" disabled>شروع تمرین</button><button id="ptg-free-play-cancel" type="button">انصراف</button></div>`;
    document.body.appendChild(dialog);
    const close = () => dialog.close();
    dialog.querySelector("#ptg-free-play-close").onclick = close;
    dialog.querySelector("#ptg-free-play-cancel").onclick = close;
    dialog.querySelector("#ptg-free-play-retry").onclick = () => { void loadFreePlayCatalog(dialog); };
    dialog.addEventListener("close", () => { dialog._ptgCatalogRequestId = (dialog._ptgCatalogRequestId || 0) + 1; });
    const modeSelect = dialog.querySelector("#ptg-free-play-mode");
    const modeTrigger = dialog.querySelector("#ptg-free-play-mode-trigger");
    const modePanel = dialog.querySelector("#ptg-free-play-mode-panel");
    const modeList = dialog.querySelector("#ptg-free-play-mode-list");
    const selectedName = dialog.querySelector("#ptg-free-play-selected-name");
    const selectedIcon = dialog.querySelector("#ptg-free-play-selected-icon");
    const scrollHint = dialog.querySelector("#ptg-free-play-scroll-hint");
    const scrollTrack = dialog.querySelector("#ptg-free-play-scroll-track");
    const languageWrap = dialog.querySelector("#ptg-free-play-lang-wrap");
    const levelWrap = dialog.querySelector("#ptg-free-play-level-wrap");
    const languageGroup = dialog.querySelector("#ptg-free-play-lang");
    const levelGroup = dialog.querySelector("#ptg-free-play-level");
    const description = dialog.querySelector("#ptg-free-play-description");
    let activeChoiceIndex = -1;
    let typeahead = "";
    let typeaheadTimer = 0;
    const optionRows = () => [...modeList.querySelectorAll('[role="option"]')];
    const iconForGame = game => window.PTGArtworkMarkup?.(
      String(game?.mode || ""),
      game?.name ? `نماد ${String(game.name)}` : "نماد بازی آزاد",
      "ptg-image-artwork ptg-free-play-game-artwork",
    ) || "";
    const updateScrollAffordance = () => {
      const maxScroll = Math.max(0, modeList.scrollHeight - modeList.clientHeight);
      const scrollable = maxScroll > 2;
      scrollHint.hidden = !scrollable;
      scrollTrack.hidden = !scrollable;
      if (!scrollable) return;
      const atStart = modeList.scrollTop <= 2;
      const atEnd = modeList.scrollTop > 2 && maxScroll - modeList.scrollTop <= 10;
      scrollHint.dataset.edge = atEnd ? "end" : atStart ? "start" : "middle";
      scrollHint.querySelector("span").textContent = atEnd
        ? "پایان فهرست بازی‌ها"
        : atStart ? "برای دیدن بازی‌های بعدی، فهرست را پیمایش کن" : "بازی‌های بیشتری پایین‌تر هستند";
      const thumb = scrollTrack.firstElementChild;
      const trackHeight = scrollTrack.clientHeight;
      const thumbHeight = Math.max(18, Math.round(trackHeight * modeList.clientHeight / modeList.scrollHeight));
      const thumbTravel = Math.max(0, trackHeight - thumbHeight);
      thumb.style.height = `${thumbHeight}px`;
      thumb.style.transform = `translateY(${Math.round(thumbTravel * modeList.scrollTop / maxScroll)}px)`;
    };
    const setActiveChoice = (index, scroll = true) => {
      const rows = optionRows();
      if (!rows.length) {
        activeChoiceIndex = -1;
        modeList.removeAttribute("aria-activedescendant");
        return;
      }
      activeChoiceIndex = Math.max(0, Math.min(rows.length - 1, index));
      rows.forEach((row, rowIndex) => {
        const active = rowIndex === activeChoiceIndex;
        row.classList.toggle("is-active", active);
        if (active) modeList.setAttribute("aria-activedescendant", row.id);
      });
      if (scroll) rows[activeChoiceIndex].scrollIntoView({ block: "nearest" });
      updateScrollAffordance();
    };
    const syncSelectedChoice = () => {
      const games = dialog._ptgGames || [];
      const selected = games.find(game => String(game.mode) === modeSelect.value);
      selectedName.textContent = selected?.name || (games.length ? "یک بازی را انتخاب کن" : "فهرست بازی‌ها آماده نیست");
      selectedIcon.innerHTML = selected ? iconForGame(selected) : "";
      optionRows().forEach(row => {
        const isSelected = row.dataset.mode === modeSelect.value;
        row.setAttribute("aria-selected", String(isSelected));
        row.classList.toggle("is-selected", isSelected);
      });
      const selectedIndex = optionRows().findIndex(row => row.dataset.mode === modeSelect.value);
      if (selectedIndex >= 0) setActiveChoice(selectedIndex, false);
    };
    const refreshGameDescription = () => {
      const mode = modeSelect.value;
      const selected = (dialog._ptgGames || []).find(game => String(game.mode) === mode);
      const usesLanguage = !String(mode).startsWith("practice_");
      description.textContent = selected?.description || "";
      languageWrap.hidden = !usesLanguage;
      languageWrap.disabled = !dialog._ptgGames?.length || !usesLanguage;
      levelWrap.disabled = !dialog._ptgGames?.length;
      languageGroup.setAttribute("aria-disabled", String(languageWrap.disabled));
      levelGroup.setAttribute("aria-disabled", String(levelWrap.disabled));
      syncSelectedChoice();
    };
    const closeGamePicker = (returnFocus = false) => {
      if (modePanel.hidden) return;
      modePanel.hidden = true;
      modeTrigger.setAttribute("aria-expanded", "false");
      if (returnFocus && !modeTrigger.disabled) modeTrigger.focus();
    };
    const openGamePicker = () => {
      if (modeTrigger.disabled || !optionRows().length) return;
      modePanel.hidden = false;
      modeTrigger.setAttribute("aria-expanded", "true");
      modeList.scrollTop = 0;
      const selectedIndex = optionRows().findIndex(row => row.dataset.mode === modeSelect.value);
      setActiveChoice(selectedIndex >= 0 ? selectedIndex : 0);
      requestAnimationFrame(() => {
        if (!dialog.open || modePanel.hidden) return;
        modeList.focus({ preventScroll: true });
        modePanel.scrollIntoView({ block: "nearest", inline: "nearest" });
        updateScrollAffordance();
      });
    };
    const selectGame = (row) => {
      if (!row || !modeList.contains(row)) return;
      modeSelect.value = row.dataset.mode || "";
      modeSelect.dispatchEvent(new Event("change", { bubbles: true }));
      closeGamePicker(true);
    };
    modeTrigger.addEventListener("click", () => {
      if (modePanel.hidden) openGamePicker();
      else closeGamePicker();
    });
    modeTrigger.addEventListener("keydown", event => {
      if (["ArrowDown", "ArrowUp", "Home", "End"].includes(event.key)) {
        event.preventDefault();
        openGamePicker();
        if (event.key === "Home") setActiveChoice(0);
        else if (event.key === "End") setActiveChoice(optionRows().length - 1);
        else if (event.key === "ArrowUp") setActiveChoice(Math.max(0, activeChoiceIndex - 1));
      }
    });
    modeList.addEventListener("click", event => {
      const row = event.target.closest?.('[role="option"]');
      if (row) selectGame(row);
    });
    modeList.addEventListener("keydown", event => {
      const count = optionRows().length;
      if (!count) return;
      if (event.key === "Escape") {
        event.preventDefault();
        closeGamePicker(true);
      } else if (event.key === "Tab") {
        event.preventDefault();
        closeGamePicker();
        const nextGroup = languageWrap.hidden ? levelGroup : languageGroup;
        const nextControl = event.shiftKey
          ? modeTrigger
          : nextGroup.querySelector('input[type="radio"]:checked')
            || nextGroup.querySelector('input[type="radio"]')
            || dialog.querySelector("#ptg-free-play-start");
        nextControl?.focus();
      } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        setActiveChoice(activeChoiceIndex + (event.key === "ArrowDown" ? 1 : -1));
      } else if (event.key === "Home" || event.key === "End") {
        event.preventDefault();
        setActiveChoice(event.key === "Home" ? 0 : count - 1);
      } else if (event.key === "PageDown" || event.key === "PageUp") {
        event.preventDefault();
        const pageSize = Math.max(1, Math.floor(modeList.clientHeight / 46));
        setActiveChoice(activeChoiceIndex + (event.key === "PageDown" ? pageSize : -pageSize));
      } else if (event.key === "Enter" || event.key === " " || event.key === "Spacebar") {
        event.preventDefault();
        selectGame(optionRows()[activeChoiceIndex]);
      } else if (event.key.length === 1 && !event.ctrlKey && !event.metaKey && !event.altKey) {
        typeahead += event.key.toLocaleLowerCase();
        window.clearTimeout(typeaheadTimer);
        typeaheadTimer = window.setTimeout(() => { typeahead = ""; }, 650);
        const rows = optionRows();
        const start = (activeChoiceIndex + 1) % rows.length;
        const ordered = [...rows.slice(start), ...rows.slice(0, start)];
        const match = ordered.find(row => row.querySelector(".ptg-free-play-choice-name")?.textContent.trim().toLocaleLowerCase().startsWith(typeahead));
        const matchIndex = rows.indexOf(match);
        if (matchIndex >= 0) { event.preventDefault(); setActiveChoice(matchIndex); }
      }
    });
    modeList.addEventListener("scroll", updateScrollAffordance, { passive: true });
    modeSelect.addEventListener("change", refreshGameDescription);
    dialog._ptgRefreshGameDescription = refreshGameDescription;
    dialog._ptgGameIconMarkup = iconForGame;
    dialog._ptgUpdateScrollAffordance = updateScrollAffordance;
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) { close(); return; }
      if (!dialog.querySelector(".ptg-free-play-picker").contains(event.target)) closeGamePicker();
    });
    dialog.addEventListener("close", () => closeGamePicker());
    dialog.querySelector("#ptg-free-play-start").onclick = async () => {
      const start = dialog.querySelector("#ptg-free-play-start");
      const status = dialog.querySelector("#ptg-free-play-status");
      const mode = dialog.querySelector("#ptg-free-play-mode").value;
      const lang = dialog.querySelector('#ptg-free-play-lang input[type="radio"]:checked')?.value || "js";
      const level = Number(dialog.querySelector('#ptg-free-play-level input[type="radio"]:checked')?.value || "2");
      start.disabled = true;
      status.textContent = "در حال ساخت بازی تمرینی…";
      try {
        const payload = await freePlayStart({ mode, lang, level });
        const opened = await window.PTGQuizClient?.startPractice(payload);
        if (!opened) throw new Error("رابط بازی آزاد آماده نیست؛ صفحه را تازه‌سازی و دوباره تلاش کن.");
        dialog.close();
      } catch (error) {
        status.textContent = error.message || "بازی آزاد شروع نشد.";
        start.disabled = false;
      }
    };
    return dialog;
  }

  async function loadFreePlayCatalog(dialog) {
    const requestId = (dialog._ptgCatalogRequestId || 0) + 1;
    dialog._ptgCatalogRequestId = requestId;
    const status = dialog.querySelector("#ptg-free-play-status");
    const modeSelect = dialog.querySelector("#ptg-free-play-mode");
    const modeTrigger = dialog.querySelector("#ptg-free-play-mode-trigger");
    const modePanel = dialog.querySelector("#ptg-free-play-mode-panel");
    const modeList = dialog.querySelector("#ptg-free-play-mode-list");
    const selectedName = dialog.querySelector("#ptg-free-play-selected-name");
    const selectedIcon = dialog.querySelector("#ptg-free-play-selected-icon");
    const languageWrap = dialog.querySelector("#ptg-free-play-lang-wrap");
    const levelWrap = dialog.querySelector("#ptg-free-play-level-wrap");
    const langGroup = dialog.querySelector("#ptg-free-play-lang");
    const levelGroup = dialog.querySelector("#ptg-free-play-level");
    const start = dialog.querySelector("#ptg-free-play-start");
    const retry = dialog.querySelector("#ptg-free-play-retry");
    const previousMode = modeSelect.value;
    const previousLanguage = langGroup.querySelector('input[type="radio"]:checked')?.value || "";
    const previousLevel = levelGroup.querySelector('input[type="radio"]:checked')?.value || "";
    status.textContent = "در حال دریافت فهرست بازی‌ها…";
    selectedName.textContent = "در حال دریافت فهرست بازی‌ها…";
    selectedIcon.replaceChildren();
    modeTrigger.disabled = true;
    modeTrigger.setAttribute("aria-expanded", "false");
    modePanel.hidden = true;
    modeList.replaceChildren();
    modeSelect.disabled = true;
    languageWrap.disabled = levelWrap.disabled = true;
    langGroup.setAttribute("aria-disabled", "true");
    levelGroup.setAttribute("aria-disabled", "true");
    start.disabled = true;
    retry.hidden = true;
    retry.disabled = true;
    try {
      const catalog = await freePlayGames();
      if (!dialog.isConnected || !dialog.open || requestId !== dialog._ptgCatalogRequestId) return;
      if (!Array.isArray(catalog?.games) || !Array.isArray(catalog?.languages) || !Array.isArray(catalog?.levels)) {
        throw new Error("پاسخ فهرست بازی‌ها کامل نیست؛ دوباره تلاش کن.");
      }
      dialog._ptgGames = catalog.games;
      const listGroups = new Map();
      catalog.games.forEach((game, index) => {
        const category = String(game.category || "بازی‌های آزاد");
        if (!listGroups.has(category)) {
          const listGroup = document.createElement("div");
          listGroup.className = "ptg-free-play-choice-group";
          listGroup.setAttribute("role", "group");
          listGroup.setAttribute("aria-label", category);
          const groupLabel = document.createElement("span");
          groupLabel.className = "ptg-free-play-choice-group-label";
          groupLabel.textContent = category;
          groupLabel.setAttribute("aria-hidden", "true");
          listGroup.append(groupLabel);
          listGroups.set(category, listGroup);
        }
        const choice = document.createElement("div");
        choice.id = `ptg-free-play-choice-${index + 1}`;
        choice.className = "ptg-free-play-choice";
        choice.dataset.mode = String(game.mode || "");
        choice.setAttribute("role", "option");
        choice.setAttribute("aria-selected", "false");
        choice.setAttribute("aria-posinset", String(index + 1));
        choice.setAttribute("aria-setsize", String(catalog.games.length));
        const icon = document.createElement("span");
        icon.className = "ptg-free-play-choice-icon";
        icon.setAttribute("aria-hidden", "true");
        icon.innerHTML = dialog._ptgGameIconMarkup?.(game) || "";
        const name = document.createElement("span");
        name.className = "ptg-free-play-choice-name";
        name.textContent = String(game.name || game.mode || "بازی تمرینی");
        choice.append(icon, name);
        listGroups.get(category).append(choice);
      });
      const modeStillAvailable = catalog.games.some(game => String(game.mode) === previousMode);
      modeSelect.value = modeStillAvailable ? previousMode : String(catalog.games[0]?.mode || "");
      modeList.replaceChildren(...listGroups.values());
      const languageOptions = catalog.languages.map(language => ({
        value: String(language.code),
        name: String(language.name || language.code),
      }));
      const levelOptions = catalog.levels.map(level => ({
        value: String(level.value),
        name: String(level.name || level.value),
      }));
      const renderChipOptions = (group, options, preferredValue) => {
        const selectedValue = options.some(option => option.value === String(preferredValue))
          ? String(preferredValue)
          : String(options[0]?.value || "");
        const choices = document.createDocumentFragment();
        options.forEach((option, index) => {
          const chip = document.createElement("label");
          chip.className = "ptg-free-play-chip";
          const radio = document.createElement("input");
          radio.type = "radio";
          radio.name = group.id;
          radio.id = `${group.id}-option-${index + 1}`;
          radio.value = option.value;
          radio.checked = option.value === selectedValue;
          const text = document.createElement("span");
          text.className = "ptg-free-play-chip-text";
          text.textContent = option.name;
          chip.append(radio, text);
          choices.append(chip);
        });
        group.replaceChildren(choices);
      };
      const defaultLanguage = languageOptions.find(option => option.value === "js")?.value
        || languageOptions[0]?.value || "";
      const selectedLanguage = languageOptions.some(option => option.value === previousLanguage)
        ? previousLanguage : defaultLanguage;
      const selectedLevel = levelOptions.some(option => option.value === previousLevel)
        ? previousLevel : "2";
      renderChipOptions(langGroup, languageOptions, selectedLanguage);
      renderChipOptions(levelGroup, levelOptions, selectedLevel);
      modeSelect.disabled = false;
      languageWrap.disabled = levelWrap.disabled = false;
      dialog._ptgRefreshGameDescription?.();
      modeTrigger.disabled = !catalog.games.length;
      start.disabled = !catalog.games.length || !languageOptions.length;
      const categoryCount = new Set(catalog.games.map(game => String(game.category || "بازی‌های آزاد"))).size;
      status.textContent = catalog.games.length
        ? `${faNumber(catalog.games.length)} بازی در ${faNumber(categoryCount)} دسته آماده است؛ امتیاز تمرین از جدول مسابقه جداست.`
        : "فهرست بازی‌های تمرینی خالی است.";
      dialog._ptgUpdateScrollAffordance?.();
    } catch (error) {
      if (!dialog.isConnected || !dialog.open || requestId !== dialog._ptgCatalogRequestId) return;
      selectedName.textContent = "فهرست بازی‌ها در دسترس نیست";
      modeTrigger.disabled = true;
      status.textContent = error.message || "فهرست بازی‌ها دریافت نشد.";
      retry.hidden = false;
      retry.disabled = false;
    }
  }

  async function openFreePlayDialog() {
    const dialog = freePlayDialog();
    if (!dialog.open) dialog.showModal();
    await loadFreePlayCatalog(dialog);
  }

  function buildLobby() {
    const setup = document.getElementById("scr-setup");
    if (!setup || document.getElementById("today-card")) return;
    setup.classList.add("lobby-active");
    setup.closest(".wrap")?.classList.add("lobby-layout");
    const board = document.getElementById("btn-board-top");
    board.className = "lobby-action";
    board.innerHTML = `<span class="lobby-board-emblem" aria-hidden="true">${ptgArtworkSvg("leaderboard")}</span><span class="board-wide">جدول افتخار</span><span class="board-short">رتبه‌ها</span>`;
    const nav = document.createElement("nav");
    nav.className = "lobby-nav";
    nav.setAttribute("aria-label", "ناوبری اصلی");
    const actions = document.createElement("div");
    actions.className = "lobby-nav-actions";
    actions.innerHTML = `<button id="btn-profile" class="lobby-action" type="button" title="پروفایل" aria-label="پروفایل">
      <span class="profile-avatar" aria-hidden="true">${robotSvg("ptg-robot-avatar", { pose: "wave", section: "avatar" })}</span><span>پروفایل</span></button>
      <button id="btn-feedback" class="lobby-action" type="button" title="ارسال بازخورد" aria-label="ارسال بازخورد">
        ${ptgIcon("feedback")}<span>بازخورد</span></button>`;
    board.className = "lobby-action";
    board.innerHTML = `<span class="lobby-board-emblem" aria-hidden="true">${ptgArtworkSvg("leaderboard")}</span><span class="board-wide">جدول افتخار</span><span class="board-short">رتبه‌ها</span>`;
    board.title = "جدول افتخار";
    board.setAttribute("aria-label", "جدول افتخار");
    board.onclick = refreshBoard;
    actions.insertBefore(board, actions.querySelector("#btn-feedback"));
    const brand = document.createElement("button");
    brand.onclick = home;
    brand.className = "lobby-brand";
    brand.dir = "ltr";
    brand.setAttribute("aria-label", "بازگشت به صفحهٔ اصلی PLAY THE GAME");
    brand.innerHTML = `<span class="lobby-brand-mark" aria-hidden="true">${robotSvg("ptg-robot-header")}</span><span class="lobby-brand-copy"><span class="lobby-brand-name">PLAY THE GAME</span><small>بازی، یادگیری و رقابت</small></span>`;
    const tehranClock = document.createElement("div");
    tehranClock.id = "ptg-tehran-clock";
    tehranClock.className = "lobby-clock";
    tehranClock.setAttribute("role", "group");
    tehranClock.setAttribute("aria-label", "تاریخ شمسی و ساعت به وقت تهران");
    tehranClock.setAttribute("aria-live", "off");
    tehranClock.innerHTML = `<div class="lobby-clock-copy" dir="rtl"><time id="ptg-tehran-date"></time><span class="lobby-clock-divider" aria-hidden="true"></span><span class="lobby-clock-reading"><span class="lobby-clock-label">ساعت</span><time id="ptg-tehran-time" dir="ltr"></time><span class="lobby-clock-zone">تهران</span></span></div>`;
    nav.append(actions, brand, tehranClock);
    const tehranDateFormat = new Intl.DateTimeFormat("fa-IR", {
      calendar: "persian", timeZone: "Asia/Tehran", weekday: "long",
      year: "numeric", month: "long", day: "numeric",
    });
    const tehranTimeFormat = new Intl.DateTimeFormat("fa-IR", {
      timeZone: "Asia/Tehran", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
    });
    const paintTehranClock = () => {
      const now = new Date();
      const iso = now.toISOString();
      tehranClock.querySelector("#ptg-tehran-date").textContent = tehranDateFormat.format(now);
      tehranClock.querySelector("#ptg-tehran-time").textContent = tehranTimeFormat.format(now);
      tehranClock.querySelectorAll("time").forEach((element) => { element.dateTime = iso; });
    };
    paintTehranClock();
    window.setInterval(paintTehranClock, 30_000);
    nav.querySelector("#btn-profile").onclick = () => window.PTGOpenProfile();
    nav.querySelector("#btn-feedback").onclick = openFeedback;
    const main = document.createElement("main");
    main.className = "lobby-main";
    main.innerHTML = `
      <h1 class="lobby-title">آمادهٔ <span>رقابتی؟</span></h1>
      <p id="site-subtitle" class="lobby-subtitle"></p>
      <section id="today-card" class="is-loading" aria-labelledby="act-mode" aria-busy="true">
        <div class="lobby-mascot" aria-hidden="true">${robotSvg("ptg-robot-lobby")}</div>
        <div class="lobby-details">
        <div class="lobby-state"><span class="lobby-state-emblem" aria-hidden="true">${ptgArtworkSvg("contest")}</span><span id="act-stage"></span><span id="act-open" role="status">در حال دریافت مرحله…</span></div>
        <h2 id="act-mode"></h2>
        <div id="act-games" class="lobby-games" aria-label="بازی‌های مسابقه"></div>
        <div class="lobby-facts">
          <span><svg viewBox="0 0 24 24"><circle cx="12" cy="13" r="9"/><path d="M12 8v5l3 2M10 1h4"/></svg><b id="act-time"></b></span>
          <span><svg viewBox="0 0 24 24"><path stroke-width="2" d="M5 19v-4m7 4V9m7 10V4"/></svg><b id="act-level"></b></span>
          <span dir="ltr"><svg viewBox="0 0 24 24"><path d="M6 7l-5 5 5 5M18 7l5 5-5 5M14 4l-4 16"/></svg><b id="act-lang"></b></span>
        </div>
        <div id="act-countdown" hidden></div><div id="act-played" hidden></div>
        <button id="btn-play-now" disabled>شروع مسابقه</button>
        </div>
      </section>
      <div class="lobby-side-cards">
        <section class="learning-preview practice-preview" aria-labelledby="free-play-title-card">
          <div class="learning-icon" aria-hidden="true">${robotSvg("ptg-robot-free-play", { pose: "gamepad", prop: "gamepad", section: "free-play" })}</div>
          <div class="learning-copy"><span class="learning-kicker">تمرین مستقل از مسابقه</span><h2 id="free-play-title-card">بازی آزاد</h2>
            <p>بازی‌های الگوریتمی و محاسباتی را در حالت تمرین انجام بده؛ امتیازها از جدول مسابقه جدا هستند.</p>
            <div class="practice-categories" role="group" aria-label="دسته‌های بازی آزاد">
              <div class="practice-category"><span class="practice-category-art" aria-hidden="true">${window.PTGArtworkMarkup?.("sort", "نماد بازی‌های کدنویسی و الگوریتم", "ptg-image-artwork ptg-category-game-artwork") || ""}</span><span class="practice-category-copy"><b>کدنویسی و الگوریتم</b><small>چالش‌های الگوریتمی</small></span></div>
              <div class="practice-category"><span class="practice-category-art" aria-hidden="true">${window.PTGArtworkMarkup?.("practice_calc", "نماد بازی‌های محاسبات و منطق", "ptg-image-artwork ptg-category-game-artwork") || ""}</span><span class="practice-category-copy"><b>محاسبات و منطق</b><small>تمرین‌های عددی و منطقی</small></span></div>
            </div>
            <ul class="learning-highlights" aria-label="ویژگی‌های بازی آزاد">
              <li>تمرین مستقل</li><li>امتیاز جدا</li><li>رکورد شخصی</li>
            </ul>
            <button id="btn-open-free-play" class="practice-action" type="button">انتخاب بازی</button>
          </div>
        </section>
        <section class="learning-preview learning-coming-soon" aria-labelledby="learning-coming-title">
          <div class="learning-icon" aria-hidden="true">${robotSvg("ptg-robot-learning", { pose: "think", prop: "book", section: "learning" })}</div>
          <div class="learning-copy"><span class="learning-kicker">مسیرهای آموزشی</span><h2 id="learning-coming-title">یادگیری</h2>
            <p>درس‌های کوتاه و تمرین‌های مرحله‌به‌مرحله برای ساختن مهارت‌های تازه در دست آماده‌سازی‌اند.</p>
            <div class="learning-path-preview" aria-hidden="true"><span></span><span></span><span></span></div>
            <span class="learning-soon" role="status">بخش آموزشی به‌زودی</span>
          </div>
        </section>
      </div>`;
    // Keep the engine's setup controls mounted, but out of the lobby.
    for (const child of setup.children) child.style.display = "none";
    setup.append(nav, main, window.PTGCreateSiteFooter());
    applySiteSettings(SITE_INFO);
    main.querySelector("#btn-play-now").onclick = startTodayRound;
    main.querySelector("#btn-open-free-play").onclick = openFreePlayDialog;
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
    if (window.PTG_QUIZ_V2) return true;
    if (typeof window.newRound !== "function") return false;
    const engineEnd = window.endRound;
    // Local hints assume a different line ordering than the server.
    window.scheduleHint = () => {};

    const legacyQuestionSurfaceIds = ["board", "predict-stage", "graph-stage-wrap", "alt-stage-wrap", "out-strip"];
    const legacyGoButton = document.getElementById("btn-go");
    const legacyGoHandler = legacyGoButton?.onclick;
    if (legacyGoButton && legacyGoHandler && !legacyGoButton.dataset.ptgLegacyRenderOnStart) {
      legacyGoButton.dataset.ptgLegacyRenderOnStart = "true";
      legacyGoButton.onclick = function (event) {
        const result = legacyGoHandler.call(this, event);
        S.roundStartedAt = Date.now();
        legacyQuestionSurfaceIds.forEach((id) => {
          const element = $(id);
          if (element) { element.hidden = false; element.style.removeProperty("display"); }
        });
        const flashBar = $("flash-bar");
        if (flashBar) {
          flashBar.hidden = false;
          if (S.mode === "flash" && S.flashPhase === "show") flashBar.style.setProperty("display", "flex");
        }
        applyModeLayout();
        legacyQuestionSurfaceIds.forEach((id) => {
          const element = $(id);
          if (element?.style.display === "none") element.style.setProperty("display", "none", "important");
        });
        if (S.mode !== "flash") { renderBoard(); updateHud(); }
        return result;
      };
    }

    // بازیکن نباید درست‌بودن پاسخ را از دادهٔ محلی حدس بزند؛ شروع دور هم از سرور می‌آید.
    window.newRound = async function (keepSameVolunteer) {
      try {
        const round = await PTG_API.beginRound();
        if (!round) { toast("سرور در دسترس نیست؛ بازی بدون ثبت‌نام اجرا نمی‌شود", 2600); return; }

        // داده‌ی خودمان را روی موتور بنشان
        // Online algorithm topics use the server's code-order puzzles.
        S.mode = ["predict", "flash"].includes(round.mode) ? round.mode : "sort";
        S.options = round.choices || [];
        ON.flashPreview = round.preview;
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
        const isPractice = round.practice === true;
        S.roundKey++;
        S.roundStartedAt = 0;
        // Keep question material out of the DOM until Start; preserve the legacy choice-stage skeleton.
        stopFlash();
        if ($("board")) $("board").replaceChildren();
        if ($("predict-code")) $("predict-code").replaceChildren();
        if ($("predict-choices")) $("predict-choices").replaceChildren();
        if ($("ready-title")) $("ready-title").textContent = isPractice
          ? "برای شروع بازی تمرینی آماده‌ای؟" : "برای شروع مسابقه آماده‌ای؟";
        if ($("ready-kicker")) $("ready-kicker").textContent = isPractice
          ? "بازی آزاد · بدون محدودیت زمان و بدون ثبت نتیجه در جدول" : "ورود به میدان رقابت";
        $("ready-lang").textContent = LANGS[S.lang].name;
        $("ready-level").textContent = LEVELS[S.level].name;
        $("ready-count").textContent = faNumber(round.line_count);
        const shieldsApplicable = round.shields_applicable !== false;
        if ($("ready-time")) $("ready-time").textContent = isPractice ? "بدون محدودیت" : `${faNumber(round.seconds)} ثانیه`;
        if ($("ready-shields")) $("ready-shields").textContent = isPractice ? "ندارد"
          : shieldsApplicable ? `${faNumber(round.shields)} سپر` : "در این بازی کاربرد ندارد";
        $("ready-mode").textContent = round.mode_name || _activeCache.mode_name;
        const readyIconName = S.mode === "predict" ? "eye" : S.mode === "flash" ? "brain" : "puzzle";
        const readyIcon = window.PTGGameIcon?.(readyIconName);
        if ($("ready-mode-icon")) $("ready-mode-icon").innerHTML = readyIcon || "";
        const outBlock = $("ready-output-block");
        if (outBlock) { outBlock.hidden = true; outBlock.style.display = "none"; }
        if ($("ready-output")) $("ready-output").textContent = "";
        $("ready-mode-hint").textContent = S.mode === "predict"
          ? "کد را بررسی کن و خروجی درست را از میان گزینه‌ها انتخاب کن."
          : S.mode === "flash"
            ? "کد را به خاطر بسپار و پس از نمایش، خروجی را انتخاب کن."
            : "خط‌های برنامه را به ترتیب درست بچین.";
        if ($("ready-start-hint")) $("ready-start-hint").textContent = isPractice
          ? "با زدن «شروع تمرین»، پرسش نمایش داده می‌شود؛ زمان آزاد است."
          : "با زدن «شروع»، پرسش نمایش داده می‌شود و زمان‌سنج آغاز می‌شود.";
        legacyQuestionSurfaceIds.forEach((id) => {
          const element = $(id);
          if (element) { element.hidden = true; element.style.setProperty("display", "none", "important"); }
        });
        if ($("flash-bar")) {
          $("flash-bar").hidden = true;
          $("flash-bar").style.setProperty("display", "none", "important");
        }
        if ($("out-strip-txt")) $("out-strip-txt").textContent = "";
        show("scr-game");
        ov("ov-ready", true); ov("ov-win", false); ov("ov-lose", false);
        $("lose-code").style.display = "none"; ov("ov-output", false);
        S.running = false; S.paused = false;
        requestAnimationFrame(fitBoard);
      } catch (e) {
        if (e?.message === "بدون حساب کاربری") return;
        if (e && e.data && e.data.already_played) {
          toast("این مرحله را قبلاً بازی کرده‌ای — نتیجه‌ات ثبت شده است", 3400);
          syncStageState();
          show("scr-setup");
          return;
        }
        toast("مسابقه شروع نشد: " + (e.message || e), 3200);
        show("scr-setup");
      }
    };

    // کلاینت نباید خط بعدی درست را بداند؛ پس با هر کلیک از سرور می‌پرسیم.
    const flash = window.startFlash;
    window.startFlash = function () {
      const shuffled = S.lines;
      S.lines = ON.flashPreview;
      flash();
      S.lines = shuffled;
    };
    window.pick = async function (pos) {
      if (ON.checking || S.flashPhase === "show" || !S.running || S.paused) return;
      if (!API || !ON.roundToken) { toast("دور آنلاین نیست — از «شروع» دوباره وارد شو", 2400); return; }
      const index = S.perm[pos];
      ON.checking = true;
      const res = await PTG_API.click(index);
      ON.checking = false;
      if (!res) return;
      if (res.error) { toast("ارتباط با سرور قطع شد — نتیجه ثبت نمی‌شود", 2200); return; }
      if (res.correct) {
        S.fixed = res.fixed;
        S.order[index] = res.fixed;
        S.combo = (S.combo || 0) + 1;
        S.timeLeft = Math.min(S.timeMax, S.timeLeft + (S.bonus || 2));
        S.score += 100 + (S.combo - 1) * 20;
        beep(720 + S.fixed * 28, 0.07, "sine", 0.13);
        renderBoard(); updateHud();
        if (S.fixed === S.lines.length) return win();
      } else {
        beep(180, 0.28, "sawtooth", 0.2);
        if (S.shields > 0) {
          S.shields--; S.combo = 0; S.score = Math.floor(S.score / 2);
          toast("یک شیلد سوخت — خط‌ها دوباره به‌هم ریختند!", 2200);
          S.timeLeft = S.timeMax; S.perm = scramble(S.lines.length); renderBoard(); updateHud();
        } else {
          S.combo = 0; endRound("mistake");
        }
      }
    };

    window.answerPredict = async function (choice) {
      if (!S.running || S.paused || S.predictLocked || !S.options[choice]) return;
      S.predictLocked = true;
      await window.win(choice);
    };
    const showSavedResultActions = (progress) => {
      const hasNext = !!progress?.next_mode && !!_activeCache?.open;
      const nextName = (_activeCache?.games_names || [])[progress?.next_index - 1] || progress?.next_mode;
      const nextLabel = hasNext ? `ادامه: ${nextName} (${faNumber(progress.next_index)} / ${faNumber(progress.games_total)})` : "بازگشت به مسابقه";
      const winNext = document.getElementById("btn-next-vol");
      const loseNext = document.getElementById("btn-lose-next");
      if (winNext) winNext.textContent = nextLabel;
      if (loseNext) loseNext.textContent = nextLabel;
      const note = progress
        ? `نتیجهٔ این بازی ذخیره شد · ${faNumber(progress.games_played)} از ${faNumber(progress.games_total)} بازی تکمیل شده · مجموع امتیاز: ${faNumber(progress.score)}`
        : "نتیجهٔ این بازی روی سرور ذخیره شد.";
      const winSub = document.getElementById("win-sub");
      const loseSub = document.getElementById("lose-sub");
      if (winSub) winSub.textContent = note;
      if (loseSub) loseSub.textContent = note;
    };
    const stopAfterSavedGame = (result) => {
      ov(`ov-${result}`, false);
      show("scr-setup");
      toast("نتیجهٔ بازی‌های انجام‌شده محفوظ است؛ هر وقت خواستی می‌توانی ادامه بدهی.", 3200);
    };
    for (const result of ["win", "lose"]) {
      document.getElementById(`btn-stop-contest-${result}`)?.addEventListener("click", () => stopAfterSavedGame(result));
    }
    const continueOrReturn = async (result) => {
      ov(`ov-${result}`, false);
      const progress = ON.progress || await syncStageState();
      if (progress?.next_mode && _activeCache?.open) return window.newRound(false);
      show("scr-setup");
    };
    window.PTGContinueGame = continueOrReturn;
    document.getElementById("btn-quit").onclick = async () => {
      if (!ON.roundToken) { show("scr-setup"); return; }
      if (!(await (window.PTGDialog?.confirm?.("از بازی فعلی خارج می‌شوی؟ امتیاز فعلی همین بازی و نتیجهٔ بازی‌های قبلی ذخیره می‌شود.") ?? Promise.resolve(false)))) return;
      stopTimers(); stopFlash(); ov("ov-ready", false);
      const saved = await PTG_API.finish({ secondsLeft: S.timeLeft, clientScore: S.score, forfeit: true, reason: "quit" });
      ON.roundToken = "";
      const progress = saved?.ok ? await syncStageState() : null;
      show("scr-setup");
      toast(saved?.ok ? `امتیاز این بازی ثبت شد؛ مجموع امتیاز ${faNumber(progress?.score || saved.score)} است.` : (saved?.error || "ثبت امتیاز انجام نشد"), 3600);
    };
    document.getElementById("btn-next-vol").onclick = () => continueOrReturn("win");
    document.getElementById("btn-lose-next").onclick = () => continueOrReturn("lose");
    window.endRound = function (reason) {
      engineEnd(reason);
      finish({ secondsLeft: 0, clientScore: S.score, forfeit: true,
        reason: reason === "time" ? "time" : "mistake" }).then(async (saved) => {
        ON.roundToken = "";
        if (saved?.ok) showSavedResultActions(await syncStageState());
      });
    };
    window.win = async function (choice) {
      stopTimers();
      const res = await PTG_API.finish({ secondsLeft: S.timeLeft, clientScore: S.score, choice });
      if (!res || !res.ok) {
        toast(res?.error || "ارتباط با سرور قطع شد", 2600);
        show("scr-setup");
        return;
      }
      ON.roundToken = "";
      const finalFixed = Number(res.correct_lines);
      const finalScore = Number(res.score);
      if (Number.isFinite(finalFixed)) S.fixed = Math.max(0, finalFixed);
      if (Number.isFinite(finalScore)) S.score = Math.max(0, finalScore);
      updateHud();
      const progress = await syncStageState();
      showSavedResultActions(progress);
      if (S.mode === "predict") {
        if (!res.win) {
          stopTimers(); stopFlash();
          $("lose-title").textContent = "پاسخ نادرست";
          ov("ov-lose", true);
          return;
        }
        S.item.output = S.options[choice];
      }
      // نمایش نتیجه‌ی معتبرِ سرور
      stopTimers(); stopFlash();
      const title = document.getElementById("win-title");
      const sub = document.getElementById("win-sub");
      if (title) title.textContent = res.win ? "مرتب شد!" : "پایان دور";
      if (sub) sub.textContent =
        `${ON.playerName}${ON.studentId ? " · " + ON.studentId : ""} — امتیاز سرور: ${faNumber(res.score)} · خط‌های درست: ${faNumber(res.correct_lines)} / ${faNumber(res.total_lines)} · ${progress ? `${faNumber(progress.games_played)} از ${faNumber(progress.games_total)} بازی ثبت شد؛ مجموع ${faNumber(progress.score)}` : "نتیجه ذخیره شد"}`;
      // کدِ کامل + خروجی — همان چیزی که خروجیِ مورد انتظار بود
      const wrap = document.getElementById("win-code-wrap");
      const pre = document.getElementById("win-code");
      const lbl = document.getElementById("acc-output-label");
      const out = document.getElementById("win-output");
      if (wrap && pre) {
        wrap.style.display = "";
        pre.innerHTML = "";
        // ترتیب حل‌شده = همان ترتیبی که بازیکن کلیک کرد (سرور تأییدش کرده)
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
  function guardStart() {
    document.addEventListener("click", (e) => {
      const b = e.target.closest && e.target.closest("#btn-start, #btn-go");
      if (!b) return;
      // «شروع» وسط دورِ فعال → دست نزن (فقط overlay را می‌بندد و تایمر را روشن می‌کند)
      if (b.id === "btn-go" && (ON.roundToken || window.PTGQuizClient?.isPracticeActive?.())) return;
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

  async function boot2() {
    const site = await api("/api/site", null, "GET").catch(() => null);
    applySiteSettings(site);
    window.setInterval(() => {
      if (document.hidden || !document.getElementById("access-contest-time")) return;
      api("/api/site", null, "GET").then((latest) => paintAccessContest(latest?.contest)).catch(() => {});
    }, 20_000);
    if (sessionStorage.getItem("ptg.admin") && await openAdminPanel()) { hideInitialBootScreen(); return; }
    if (ON.playerToken) {
      try {
        const me = await api("/api/me", null, "GET");
        ON.playerName = me.name;
        persistPlayerSession();
      } catch { clearPlayer({ preserveRecoverableGame: true }); }
    }
    if (!ON.playerToken) await askLogin();
    if (sessionStorage.getItem("ptg.admin")) {
      if (await openAdminPanel()) { hideInitialBootScreen(); return; }
    }
    guardStart();
    buildLobby();
    for (const result of ["win", "lose"]) {
      const back = document.getElementById(result === "win" ? "btn-next-vol" : "btn-lose-next");
      back.textContent = "ادامهٔ مسابقه";
      back.onclick = () => window.PTGContinueGame?.(result);
      const rankings = document.getElementById(result === "win" ? "btn-to-board" : "btn-lose-board");
      rankings.textContent = "جدول امتیاز مسابقه";
      rankings.onclick = () => {
        ov("ov-" + result, false); show("scr-board");
      };
    }
    document.getElementById("btn-lose-same").style.display = "none";
    const engineShow = window.show;
    window.show = (id) => {
      if (id === "scr-board") {
        clearReturnedRoundDisplay();
        engineShow("scr-setup");
        return refreshBoard();
      }
      engineShow(id);
      if (id === "scr-setup") home();
    };
    hideInitialBootScreen();
    window.PTGRefreshProfile();
    fetchActive().then(paintActiveCard);
    // تازه‌سازی خودکار: وقتی مرحله زمان‌بندی‌شده باز شد، بدون رفرش دیده شود
    setInterval(() => {
      if (document.hidden) return;
      fetchActive().then((a) => { if (a) paintActiveCard(); });
    }, 20000);
    if (window.PTG_QUIZ_V2) {
      window.PTGQuizClient?.attach();
      if (ON.playerToken) {
        const finishRecovery = await window.PTG_API.recoverPendingFinish().catch((error) => ({
          pending: true, ok: false, recoverable: true, error: error?.message || "اتصال برقرار نشد.",
        }));
        if (finishRecovery?.ok) {
          const shown = await window.PTGQuizClient?.resumeFinishedResult(finishRecovery);
          if (!shown) window.PTGQuizClient?.showPendingFinishRecovery({
            pending: true, error: "نتیجه ذخیره شده است؛ برای نمایش آن دوباره تلاش کن.",
          });
        } else if (finishRecovery?.pending) {
          window.PTGQuizClient?.showPendingFinishRecovery(finishRecovery);
        } else {
          const current = await window.PTG_API.resumeRound().catch(() => null);
          if (current?.active) await window.PTGQuizClient?.resumeRound(current);
          else {
            const practice = await window.PTG_API.freePlayResume().catch(() => null);
            if (practice?.active) await window.PTGQuizClient?.resumePractice(practice);
          }
        }
      }
    }

  }
  if (!bindEngine()) {
    document.addEventListener("DOMContentLoaded", () => { bindEngine(); boot2(); });
  } else {
    boot2();
  }

  window.PTG_API = {
    api, sectionPage, clearPlayer, persistPlayerSession, ensurePlayer, beginRound, resumeRound, startRound, progress,
    saveRoundState, click, finish, recoverPendingFinish, acknowledgeFinish,
    freePlayGames, freePlayStart, freePlayResume, freePlayRoundStart,
    freePlaySaveState, freePlayProgress, freePlayAbandon, freePlayFinish,
    leaderboard, ON,
  };
})();

/* ============================================================
   پروفایل کاربر (v9) — حساب داریم، دیگر اسم نمی‌پرسیم
   ============================================================ */
(function () {
  "use strict";

  const EDUCATION_LEVEL_PICKER = window.PTGEducationLevelRadioGroup;
  const STUDENT_EDUCATION_LEVELS = EDUCATION_LEVEL_PICKER.values.slice(0, 3);
  const NON_STUDENT_EDUCATION_LEVEL = EDUCATION_LEVEL_PICKER.nonStudentValue;
  const normalizeMajorText = value => String(value ?? "").replace(/\s+/g, " ").trim();
  const latinDigits = value => String(value || "")
    .replace(/[۰-۹]/g, digit => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit)))
    .replace(/[٠-٩]/g, digit => String("٠١٢٣٤٥٦٧٨٩".indexOf(digit)));
  const API = (location.protocol === "http:" || location.protocol === "https:") ? location.origin : "";
  const ON = window.PTG_ON || {};
  const robotSvg = window.PTGRobotSvg || (() => "");
  let activeProfileThemeSync = null;
  window.addEventListener("ptg:profile-theme-state", event => activeProfileThemeSync?.(event.detail || {}));
  window.PTGClearProfileThemeSync = () => { activeProfileThemeSync = null; };
  function applyGameTheme(theme) {
    if (window.PTGTheme?.hasStoredPreference?.()) return window.PTGTheme.current();
    return window.PTGTheme?.apply(theme) || "candy-robot";
  }
  applyGameTheme(window.PTGTheme?.current?.() || "candy-robot");

  /* ---------- دکمهٔ «پروفایل» در هدر ---------- */
  function me() { return { name: ON.playerName || "", username: ON.username || "", major: ON.major || "" }; }

  const LEGACY_AVATAR_ICONS = new Map([
    ["\u{1F47E}", "gamepad"],
    ["\u{1F579}\u{FE0F}", "gamepad"],
    ["\u{1F3AE}", "gamepad"],
    ["\u{1F916}", "robot"],
    ["\u{1F680}", "rocket"],
    ["\u{1F6F8}", "orbit"],
    ["\u{1F9D1}\u{200D}\u{1F680}", "orbit"],
    ["\u{1F6F0}\u{FE0F}", "orbit"],
    ["\u{1F9D9}", "spark"],
    ["\u{1F9DD}", "spark"],
    ["\u{1F9B8}", "award"],
    ["\u{1F977}", "person"],
    ["\u{1F468}\u{200D}\u{1F4BB}", "code"],
    ["\u{1F469}\u{200D}\u{1F4BB}", "code"],
    ["\u{1F9D1}\u{200D}\u{1F4BB}", "code"],
    ["\u{1F468}\u{200D}\u{1F52C}", "flask"],
    ["\u{1F469}\u{200D}\u{1F52C}", "flask"],
    ["\u{1F9D1}\u{200D}\u{1F52C}", "flask"],
    ["\u{1F98A}", "paw"],
    ["\u{1F43A}", "paw"],
    ["\u{1F431}", "paw"],
    ["\u{1F408}\u{200D}\u{2B1B}", "paw"],
    ["\u{1F43C}", "paw"],
    ["\u{1F438}", "paw"],
    ["\u{1F419}", "paw"],
    ["\u{1F409}", "spark"],
    ["\u{1F984}", "spark"],
    ["\u{1F98B}", "leaf"],
    ["\u{1F988}", "paw"],
    ["\u{1F996}", "paw"],
    ["\u{1F989}", "paw"],
    ["\u{1F99D}", "paw"],
    ["\u{1F9A6}", "paw"],
    ["\u{1F428}", "paw"],
    ["\u{1F981}", "paw"],
    ["\u{1F42F}", "paw"],
    ["\u{1F427}", "paw"],
    ["\u{1F422}", "paw"],
    ["\u{1F42C}", "paw"],
    ["\u{1F99C}", "paw"],
    ["\u{1F433}", "paw"],
    ["\u{1FABC}", "paw"],
    ["\u{1FA90}", "orbit"],
    ["\u{1F319}", "moon"],
    ["\u{2B50}", "star"],
    ["\u{2604}\u{FE0F}", "orbit"],
    ["\u{26A1}", "bolt"],
    ["\u{1F525}", "spark"],
    ["\u{1F48E}", "diamond"],
    ["\u{1F52E}", "orbit"],
    ["\u{1F9E0}", "brain"],
    ["\u{1F9EA}", "flask"],
    ["\u{1F9EC}", "flask"],
    ["\u{1F9E9}", "target"],
    ["\u{1F3B2}", "target"],
    ["\u{1F3AF}", "target"],
    ["\u{1F3C6}", "award"],
    ["\u{1F451}", "award"],
    ["\u{1F3A7}", "headphones"],
    ["\u{1F3A8}", "spark"],
    ["\u{1F3A4}", "spark"],
    ["\u{1F52D}", "orbit"],
    ["\u{2615}", "coffee"],
    ["\u{1F340}", "leaf"],
    ["\u{1FA84}", "spark"],
    ["\u{1F9F8}", "paw"],
  ]);
  const AVATAR_PRESETS = Object.freeze([
    ["pink-robot", "ربات صورتی"], ["mint-robot", "ربات نعنایی"],
    ["purple-cat", "گربهٔ بنفش"], ["owl", "جغد"], ["fox", "روباه"], ["panda", "پاندا"],
    ["frog-wizard", "قورباغهٔ جادوگر"], ["penguin-astronaut", "پنگوئن فضانورد"],
    ["bunny-laptop", "خرگوش لپ‌تاپی"], ["dragon", "اژدها"], ["axolotl", "آکسولوتل"],
    ["koala", "کوالا"], ["navy-robot", "ربات سرمه‌ای"], ["dinosaur", "دایناسور"],
    ["tiger", "ببر"], ["shark", "کوسه"], ["hacker-cat", "گربهٔ هکر"],
    ["bear-basketball", "خرس بسکتبالیست"], ["wolf", "گرگ"],
    ["red-panda-skater", "پاندای قرمز اسکیت‌باز"], ["octopus", "اختاپوس"],
    ["astronaut", "فضانورد"], ["knight", "شوالیه"], ["racer", "رانندهٔ مسابقه"],
    ["unicorn", "تک‌شاخ"], ["hamster", "همستر"], ["turtle", "لاک‌پشت"],
    ["deer", "گوزن"], ["whale", "نهنگ"], ["chick", "جوجه"], ["fairy", "پری"],
    ["crab", "خرچنگ"], ["polar-bear", "خرس قطبی"], ["flamingo", "فلامینگو"],
    ["sloth", "تنبل"], ["puppy", "توله‌سگ"],
  ]);
  const AVATAR_PRESET_BY_ID = new Map(AVATAR_PRESETS.map(([id, label]) => [id, {
    id, label, value: `avatar:${id}`, src: `/assets/avatars/${id}.webp`,
  }]));
  // Old preset slugs and icon names stay readable, but now resolve to the nearest numbered portrait.
  const LEGACY_AVATAR_PRESET_ALIASES = Object.freeze({
    gamepad: "octopus", robot: "pink-robot", rocket: "penguin-astronaut", orbit: "astronaut",
    developer: "hacker-cat", scientist: "owl", animal: "puppy", leaf: "turtle",
    moon: "astronaut", star: "unicorn", bolt: "navy-robot", brain: "owl",
    target: "racer", award: "knight", headphone: "koala", headphones: "koala",
    palette: "unicorn", telescope: "astronaut", coffee: "pink-robot", book: "owl",
    camera: "pink-robot", spark: "fairy", person: "knight", diamond: "unicorn",
    crown: "knight", paw: "puppy", bookmark: "pink-robot",
  });
  const LEGACY_AVATAR_PRESET_EMOJIS = new Map([
    ["\u{1F47E}", "pink-robot"], ["\u{1F579}\u{FE0F}", "octopus"], ["\u{1F3AE}", "octopus"],
    ["\u{1F916}", "pink-robot"], ["\u{1F680}", "penguin-astronaut"],
    ["\u{1F6F8}", "astronaut"], ["\u{1F9D1}\u{200D}\u{1F680}", "astronaut"],
    ["\u{1F6F0}\u{FE0F}", "astronaut"], ["\u{1F9D9}", "fairy"], ["\u{1F9DD}", "fairy"],
    ["\u{1F9B8}", "knight"], ["\u{1F977}", "hacker-cat"],
    ["\u{1F468}\u{200D}\u{1F4BB}", "hacker-cat"], ["\u{1F469}\u{200D}\u{1F4BB}", "hacker-cat"],
    ["\u{1F9D1}\u{200D}\u{1F4BB}", "hacker-cat"], ["\u{1F468}\u{200D}\u{1F52C}", "owl"],
    ["\u{1F469}\u{200D}\u{1F52C}", "owl"], ["\u{1F9D1}\u{200D}\u{1F52C}", "owl"],
    ["\u{1F98A}", "fox"], ["\u{1F43A}", "wolf"], ["\u{1F431}", "purple-cat"],
    ["\u{1F408}\u{200D}\u{2B1B}", "hacker-cat"], ["\u{1F43C}", "panda"],
    ["\u{1F438}", "frog-wizard"], ["\u{1F419}", "octopus"], ["\u{1F409}", "dragon"],
    ["\u{1F984}", "unicorn"], ["\u{1F98B}", "fairy"], ["\u{1F988}", "shark"],
    ["\u{1F996}", "dinosaur"], ["\u{1F989}", "owl"], ["\u{1F99D}", "red-panda-skater"],
    ["\u{1F9A6}", "sloth"], ["\u{1F428}", "koala"], ["\u{1F981}", "tiger"],
    ["\u{1F42F}", "tiger"], ["\u{1F427}", "penguin-astronaut"], ["\u{1F422}", "turtle"],
    ["\u{1F42C}", "whale"], ["\u{1F99C}", "chick"], ["\u{1F433}", "whale"],
    ["\u{1FABC}", "axolotl"], ["\u{1FA90}", "astronaut"], ["\u{1F319}", "astronaut"],
    ["\u{2B50}", "unicorn"], ["\u{2604}\u{FE0F}", "astronaut"],
    ["\u{26A1}", "navy-robot"], ["\u{1F525}", "dragon"], ["\u{1F48E}", "unicorn"],
    ["\u{1F52E}", "fairy"], ["\u{1F9E0}", "owl"], ["\u{1F9EA}", "owl"],
    ["\u{1F9EC}", "owl"], ["\u{1F9E9}", "octopus"], ["\u{1F3B2}", "octopus"],
    ["\u{1F3AF}", "racer"], ["\u{1F3C6}", "knight"], ["\u{1F451}", "knight"],
    ["\u{1F3A7}", "koala"], ["\u{1F3A8}", "unicorn"], ["\u{1F3A4}", "unicorn"],
    ["\u{1F52D}", "astronaut"], ["\u{2615}", "pink-robot"], ["\u{1F340}", "turtle"],
    ["\u{1FA84}", "fairy"], ["\u{1F9F8}", "puppy"], ["\u{1F980}", "crab"],
  ]);
  function resolveAvatarPresetId(value) {
    if (!value) return "";
    if (value.startsWith("avatar:")) {
      const savedId = value.slice("avatar:".length);
      if (AVATAR_PRESET_BY_ID.has(savedId)) return savedId;
      return LEGACY_AVATAR_PRESET_ALIASES[savedId] || "pink-robot";
    }
    return LEGACY_AVATAR_PRESET_EMOJIS.get(value)
      || LEGACY_AVATAR_PRESET_ALIASES[LEGACY_AVATAR_ICONS.get(value)]
      || "pink-robot";
  }

  function renderAvatar(el, player = {}, { lazy = false } = {}) {
    if (!el) return;
    let value = String(player.avatar || "");
    if (value.startsWith("data:image/")) {
      if (/^data:image\/(?:png|jpeg|webp);base64,[A-Za-z0-9+/]+={0,2}$/i.test(value)) {
        const art = document.createElement("span");
        art.className = "ptg-avatar-art is-photo";
        art.setAttribute("aria-hidden", "true");
        const image = document.createElement("img");
        image.className = "ptg-avatar-photo";
        image.alt = "";
        image.decoding = "async";
        image.draggable = false;
        image.addEventListener("error", () => {
          if (image.isConnected) renderAvatar(el, { ...player, avatar: "avatar:robot" });
        }, { once: true });
        image.src = value;
        art.append(image);
        el.replaceChildren(art);
        return;
      }
      value = "avatar:robot";
    }
    if (!value) {
      const initials = (player.first_name || player.name || "؟").trim().slice(0, 2) || "؟";
      el.innerHTML = `<span class="ptg-avatar-art is-monogram" aria-hidden="true">${esc(initials)}</span>`;
      return;
    }
    const presetId = resolveAvatarPresetId(value) || "pink-robot";
    const preset = AVATAR_PRESET_BY_ID.get(presetId) || AVATAR_PRESET_BY_ID.get("pink-robot");
    const art = document.createElement("span");
    art.className = "ptg-avatar-art is-preset";
    art.dataset.avatarPreset = preset.id;
    art.setAttribute("aria-hidden", "true");
    const image = document.createElement("img");
    image.className = "ptg-avatar-preset-image";
    image.alt = `آواتار ${preset.label}`;
    image.width = 256;
    image.height = 256;
    image.loading = lazy ? "lazy" : "eager";
    image.decoding = "async";
    image.draggable = false;
    image.addEventListener("error", () => {
      if (!image.isConnected) return;
      renderAvatar(el, { ...player, avatar: presetId === "pink-robot" ? "" : "avatar:pink-robot" }, { lazy });
    }, { once: true });
    image.src = preset.src;
    art.append(image);
    el.replaceChildren(art);
  }
  window.PTGRenderAvatar = renderAvatar;

  function paintProfileButton(player) {
    const btn = document.getElementById("btn-profile");
    if (!btn) return;
    ON.avatar = String(player.avatar || "");
    renderAvatar(btn.querySelector(".profile-avatar"), player);
    btn.title = player.name ? `پروفایل ${player.name}` : "پروفایل من";
    btn.setAttribute("aria-label", btn.title);
  }

  async function fetchProfile() {
    try {
      return await window.PTG_API.api("/api/profile", null, "GET");
    } catch (error) {
      return { ok: false, error: String(error?.message || "دریافت اطلاعات پروفایل ممکن نشد."), status: error?.status || 0 };
    }
  }

  async function refreshProfile() {
    if (!ON.playerToken) return;
    paintProfileButton(me());
    const player = await fetchProfile();
    if (player.ok) {
      paintProfileButton(player);
      applyGameTheme(player.theme || "brand");
    }
  }

  /* ---------- صفحهٔ پروفایل ---------- */
  const BADGE_ICONS = { gold: "award", silver: "award", bronze: "award" };
  const BADGE_ACHIEVEMENT_ARTWORK = Object.freeze({
    speed: "speed", accuracy: "accuracy", flawless: "flawless", streak: "streak",
    champion: "champion", firstWin: "first-win", logicMaster: "logic-master", perfectScore: "perfect-score",
  });
  window.PTGBadgeAchievementArtwork = BADGE_ACHIEVEMENT_ARTWORK;
  const achievementArtwork = (id, label) => window.PTGArtworkMarkup?.(
    BADGE_ACHIEVEMENT_ARTWORK[id] || id,
    `نشان ${label}`,
    "ptg-image-artwork ptg-achievement-artwork",
  ) || "";
  const LEGACY_REWARD_ICONS = new Map([
    ["\u{1F381}", "gift"], ["\u{1F3C6}", "award"], ["\u{2728}", "spark"],
    ["\u{1F3AF}", "target"], ["\u{1F382}", "star"], ["\u{1F31F}", "star"],
    ["\u{1F48E}", "diamond"], ["\u{1F3AE}", "gamepad"],
  ]);
  function rewardIcon(value) {
    const key = String(value || "");
    const named = { gift: "gift", award: "award", spark: "spark", target: "target", birthday: "cake", star: "star", diamond: "diamond", gamepad: "gamepad" };
    return window.PTGIcon(named[key] || LEGACY_REWARD_ICONS.get(key) || "gift");
  }
  const REWARD_TYPE_NAMES = Object.freeze({
    recharge_code: "کد شارژ", educational_subscription: "اشتراک آموزشی", ebook: "کتاب الکترونیکی",
    digital_certificate: "گواهی دیجیتال", special_badge: "نشان ویژه", mentoring_session: "جلسهٔ منتورینگ",
    discount_code: "کد تخفیف", other: "سایر",
  });
  function safeRewardUrl(value) {
    try {
      const url = new URL(String(value || "").trim());
      return url.protocol === "http:" || url.protocol === "https:" ? url.href : "";
    } catch { return ""; }
  }

  function badgeOf(row) {
    if (!row || Number(row.wins || 0) < 1) return null;
    const wins = Number(row.wins || 0).toLocaleString("fa-IR");
    if (row.wins >= 3) return { key: "gold", label: `${wins} برد — استاد این موضوع`, icon: window.PTGIcon(BADGE_ICONS.gold) };
    return { key: "bronze", label: `${wins} برد`, icon: window.PTGIcon(BADGE_ICONS.bronze) };
  }

  function esc(v) {
    return String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  const AVATAR_UPLOAD_MAX_FILE_BYTES = 8 * 1024 * 1024;
  const AVATAR_UPLOAD_MAX_STORED_BYTES = 140_000;
  const AVATAR_UPLOAD_SIGNATURES = {
    "image/png": bytes => bytes.length >= 8
      && [137, 80, 78, 71, 13, 10, 26, 10].every((byte, index) => bytes[index] === byte),
    "image/jpeg": bytes => bytes.length >= 3 && bytes[0] === 255 && bytes[1] === 216 && bytes[2] === 255,
    "image/webp": bytes => bytes.length >= 12
      && String.fromCharCode(...bytes.slice(0, 4)) === "RIFF"
      && String.fromCharCode(...bytes.slice(8, 12)) === "WEBP",
  };

  function canvasToBlob(canvas, type, quality) {
    return new Promise((resolve, reject) => {
      if (typeof canvas.toBlob !== "function") {
        reject(new Error("فشرده‌سازی تصویر در این مرورگر پشتیبانی نمی‌شود."));
        return;
      }
      try { canvas.toBlob(resolve, type, quality); }
      catch { reject(new Error("فشرده‌سازی تصویر در این مرورگر انجام نشد.")); }
    });
  }

  function blobToDataUrl(blob) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => typeof reader.result === "string" ? resolve(reader.result) : reject(new Error("فشرده‌سازی تصویر انجام نشد."));
      reader.onerror = () => reject(new Error("خواندن تصویر فشرده‌شده انجام نشد."));
      reader.readAsDataURL(blob);
    });
  }

  async function decodeAvatarFile(file) {
    if (typeof createImageBitmap === "function") {
      try { return await createImageBitmap(file, { imageOrientation: "from-image" }); } catch {}
      try { return await createImageBitmap(file); } catch {}
    }
    const url = URL.createObjectURL(file);
    const image = new Image();
    try {
      await new Promise((resolve, reject) => {
        image.onload = resolve;
        image.onerror = () => reject(new Error("تصویر قابل خواندن نیست."));
        image.src = url;
      });
      return image;
    } finally {
      URL.revokeObjectURL(url);
    }
  }

  async function compressAvatarFile(file) {
    const mime = String(file?.type || "").toLowerCase();
    if (!Object.prototype.hasOwnProperty.call(AVATAR_UPLOAD_SIGNATURES, mime)) {
      throw new Error("فقط تصویر PNG، JPG یا WebP پذیرفته می‌شود.");
    }
    if (!file.size) throw new Error("فایل تصویر خالی است.");
    if (file.size > AVATAR_UPLOAD_MAX_FILE_BYTES) throw new Error("حجم تصویر اصلی نباید بیشتر از ۸ مگابایت باشد.");
    let header;
    try { header = new Uint8Array(await file.slice(0, 12).arrayBuffer()); }
    catch { throw new Error("فایل تصویر قابل خواندن نیست؛ تصویر دیگری انتخاب کن."); }
    if (!AVATAR_UPLOAD_SIGNATURES[mime](header)) {
      throw new Error("محتوای فایل تصویر معتبر نیست یا با نوع آن سازگار نیست.");
    }

    let source;
    try { source = await decodeAvatarFile(file); }
    catch { throw new Error("این تصویر قابل خواندن نیست؛ تصویر دیگری انتخاب کن."); }
    try {
      const width = Number(source.width || source.naturalWidth || 0);
      const height = Number(source.height || source.naturalHeight || 0);
      if (!width || !height) throw new Error("این تصویر قابل خواندن نیست؛ تصویر دیگری انتخاب کن.");
      if (width > 12_000 || height > 12_000 || width * height > 30_000_000) {
        throw new Error("ابعاد تصویر خیلی بزرگ است؛ تصویر کوچک‌تری انتخاب کن.");
      }
      const canvas = document.createElement("canvas");
      const side = Math.min(width, height);
      const sx = (width - side) / 2;
      const sy = (height - side) / 2;
      const sizes = [512, 448, 384, 320, 256];
      const qualities = [0.82, 0.70, 0.58];
      for (const size of sizes) {
        canvas.width = size;
        canvas.height = size;
        const context = canvas.getContext("2d", { alpha: true });
        if (!context) throw new Error("فشرده‌سازی تصویر در این مرورگر پشتیبانی نمی‌شود.");
        context.clearRect(0, 0, size, size);
        context.imageSmoothingEnabled = true;
        context.imageSmoothingQuality = "high";
        context.drawImage(source, sx, sy, side, side, 0, 0, size, size);
        for (const quality of qualities) {
          const blob = await canvasToBlob(canvas, "image/webp", quality);
          if (blob?.type === "image/webp" && blob.size <= AVATAR_UPLOAD_MAX_STORED_BYTES) {
            return await blobToDataUrl(blob);
          }
        }
      }

      // Older canvas implementations may not encode WebP; JPEG remains supported by the API.
      for (const size of sizes) {
        canvas.width = size;
        canvas.height = size;
        const context = canvas.getContext("2d", { alpha: false });
        if (!context) throw new Error("فشرده‌سازی تصویر در این مرورگر پشتیبانی نمی‌شود.");
        context.fillStyle = "#ffffff";
        context.fillRect(0, 0, size, size);
        context.imageSmoothingEnabled = true;
        context.imageSmoothingQuality = "high";
        context.drawImage(source, sx, sy, side, side, 0, 0, size, size);
        for (const quality of qualities) {
          const blob = await canvasToBlob(canvas, "image/jpeg", quality);
          if (blob?.type === "image/jpeg" && blob.size <= AVATAR_UPLOAD_MAX_STORED_BYTES) {
            return await blobToDataUrl(blob);
          }
        }
      }
      throw new Error("حجم تصویر پس از فشرده‌سازی هنوز زیاد است؛ تصویر ساده‌تر یا کوچک‌تری انتخاب کن.");
    } finally {
      source.close?.();
    }
  }

  function shell(html) {
    const el = window.PTG_API.sectionPage("پروفایل من", "ov-profile", true);
    el.insertAdjacentHTML("beforeend", `<section class="member-card pf-sheet" aria-busy="true">${html}</section>`);
    window.PTGInstallPasswordVisibilityControls?.(el);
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
        <div class="pf-identity">
          <div class="pf-av" id="pf-av">…</div>
          <div class="pf-id">
            <b id="pf-name">…</b>
            <span id="pf-un">…</span>
            <small id="pf-major-display" class="pf-major-display"></small>
          </div>
        </div>
        <span class="pf-profile-scene" aria-hidden="true">${robotSvg("ptg-robot-profile")}</span>
        <div class="pf-stats" id="pf-stats"></div>
      </div>
      <div id="pf-load-status" class="pf-load-status" role="status" aria-live="polite">
        <span class="pf-load-mascot" aria-hidden="true">${robotSvg("ptg-robot-status")}</span>
        <span id="pf-load-message">در حال دریافت اطلاعات پروفایل…</span>
        <button id="pf-load-retry" type="button" hidden>تلاش دوباره</button>
      </div>
      <p id="pf-bio-display" class="pf-bio-display" hidden></p>
      <details class="pf-edit pf-appearance-settings" id="pf-appearance-settings">
        <summary>تنظیمات نمایش</summary>
        <div class="pf-theme-settings">
          <div class="pf-theme-settings-copy"><b>رنگ‌بندی سایت</b><p>انتخابت در همهٔ بخش‌های سایت ذخیره می‌شود.</p></div>
          <div id="pf-theme-picker" class="pf-theme-picker-slot"></div>
        </div>
        <p id="pf-theme-status" class="pf-field-hint" role="status" aria-live="polite"></p>
      </details>
      <details class="pf-edit" id="pf-edit" hidden>
        <summary>ویرایش پروفایل</summary>
        <form id="pf-form" novalidate style="display:grid;gap:8px;margin-top:10px">
          <div class="pf-2col">
            <label>نام<input id="pf-first" minlength="2" maxlength="24" required></label>
            <label>نام خانوادگی<input id="pf-last" minlength="2" maxlength="32" required></label>
          </div>
          <label id="pf-student-id-field" for="pf-student-id">شمارهٔ دانشجویی <span aria-hidden="true">*</span>
            <input id="pf-student-id" inputmode="numeric" maxlength="15" placeholder="۴۰۰۱۲۳۴۵" dir="ltr" disabled aria-describedby="pf-student-id-hint pf-student-id-status pf-student-id-error">
            <small id="pf-student-id-hint" class="pf-field-hint">۶ تا ۱۵ رقم؛ اگر شمارهٔ قبلی آزاد شده، شمارهٔ معتبر تازه را اینجا ثبت کن.</small>
            <small id="pf-student-id-status" class="pf-field-hint pf-availability" aria-live="polite"></small>
            <small id="pf-student-id-error" class="pf-field-error" role="alert" hidden></small>
          </label>
          <label id="pf-phone-field" for="pf-phone">شمارهٔ تلفن همراه <span aria-hidden="true">*</span>
            <input id="pf-phone" inputmode="tel" maxlength="18" placeholder="09 1234 56789" dir="ltr" required aria-describedby="pf-phone-error">
            <small id="pf-phone-error" class="pf-field-error" role="alert" hidden></small>
          </label>
          <fieldset id="pf-degree-group" class="pf-degree-group ptg-degree-group" role="radiogroup" aria-labelledby="pf-degree-label" aria-describedby="pf-degree-error" aria-required="true" aria-invalid="false">
            <legend id="pf-degree-label" class="ptg-degree-legend">مقطع تحصیلی <span class="ptg-required-mark" aria-hidden="true">*</span></legend>
            <div class="ptg-degree-options">${EDUCATION_LEVEL_PICKER.markup("pf-degree", "profile-education-level")}</div>
            <small id="pf-degree-error" class="pf-field-error" role="alert" hidden></small>
          </fieldset>
          <label id="pf-major-field" class="pf-major-field"><span id="pf-major-label-text">رشتهٔ تحصیلی</span> <span id="pf-major-required-mark" aria-hidden="true">*</span>
            <input id="pf-major" name="profile-major" type="text" maxlength="80" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" placeholder="مثلاً علوم کامپیوتر" dir="auto" required aria-required="true" aria-describedby="pf-major-error" aria-invalid="false">
            <small id="pf-major-error" class="pf-field-error" role="alert" hidden></small>
          </label>
          <label>دربارهٔ من <small style="color:var(--muted);font-weight:400">(اختیاری — حداکثر ۱۶۰ نویسه)</small>
            <textarea id="pf-bio" rows="3" maxlength="160" placeholder="علایق، مهارت‌ها یا چیزی که دوست داری دیگران درباره‌ات بدانند"></textarea>
            <small id="pf-bio-count" class="pf-field-hint">۰ از ۱۶۰ نویسه</small>
          </label>
          <div class="pf-avatar-field">
            <span class="pf-label">آواتار <small id="pf-avatar-count" class="pf-field-hint"></small></span>
            <div class="pf-avrow" id="pf-avrow" role="group" aria-label="انتخاب یکی از ۳۶ آواتار تصویری یا حروف نام"></div>
            <div class="pf-upload-row" id="pf-upload-row">
              <input id="pf-avatar-upload" class="pf-file-input" type="file" accept="image/png,image/jpeg,image/webp" aria-describedby="pf-avatar-upload-hint pf-avatar-status">
              <label id="pf-avatar-upload-trigger" class="pf-upload-btn" for="pf-avatar-upload">انتخاب تصویر از گالری</label>
              <button id="pf-avatar-remove" class="pf-upload-remove" type="button" hidden>حذف تصویر</button>
            </div>
            <small id="pf-avatar-upload-hint" class="pf-field-hint">PNG، JPG یا WebP · حداکثر ۸ مگابایت؛ تصویر به شکل مربع فشرده می‌شود.</small>
            <div id="pf-avatar-preview" class="pf-upload-preview" hidden>
              <img id="pf-avatar-preview-image" alt="پیش‌نمایش دایره‌ای تصویر پروفایل">
              <span class="pf-upload-preview-copy"><b>پیش‌نمایش تصویر</b><small id="pf-avatar-preview-copy"></small></span>
            </div>
            <p id="pf-avatar-status" class="pf-field-hint" role="status" aria-live="polite">یک آواتار برداری انتخاب کن یا تصویری از گالری بردار.</p>
          </div>
          <p id="pf-dirty-status" class="pf-field-hint" role="status" aria-live="polite"></p>
          <div class="row" style="margin:6px 0 0"><button class="btn" type="submit" id="pf-save" disabled>ذخیرهٔ پروفایل</button></div>
          <div class="pf-msg" id="pf-msg" role="status" aria-live="polite"></div>
        </form>
      </details>
      <details class="pf-edit" hidden>
        <summary>نشان‌های من</summary>
        <p class="pf-badge-help">رتبه‌های سرعت و دقت، در تمام سابقه و جداگانه برای هر بازی محاسبه می‌شوند. فقط بردهای ثبت‌شده و بدون پرچم در رقابت نشان‌ها هستند.</p>
        <div class="pf-badges" id="pf-badges"><span class="pf-muted">در حال بارگذاری…</span></div>
      </details>
      <details class="pf-edit pf-practice-records" hidden>
        <summary>رکورد شخصی هر بازی آزاد</summary>
        <p class="pf-field-hint">این امتیازها و رکوردها فقط برای تمرین هستند و با امتیاز، رتبه یا جدول مسابقه جمع نمی‌شوند.</p>
        <p id="pf-practice-status" class="pf-field-hint" role="status" aria-live="polite" hidden></p>
        <button id="pf-practice-retry" class="pf-practice-retry" type="button" hidden>تلاش دوباره</button>
        <div id="pf-practice-record-list" class="pf-practice-record-list"></div>
      </details>
      <details class="pf-edit" id="pf-rewards-section" hidden>
        <summary>هدایا و جوایز من</summary>
        <div class="pf-rewards" id="pf-rewards"></div>
      </details>
      <details class="pf-edit" hidden>
        <summary>تغییر رمز عبور</summary>
        <form id="pf-pw" style="display:grid;gap:8px;margin-top:10px">
          <label>رمز فعلی<input id="pf-cur" type="password" autocomplete="current-password" dir="ltr" required></label>
          <label>رمز جدید<input id="pf-new" type="password" autocomplete="new-password" dir="ltr" required aria-describedby="pf-new-hint pf-pw-validation" aria-invalid="false"></label>
          <small id="pf-new-hint" class="pf-field-hint">رمز جدید باید دست‌کم ۸ نویسه باشد و فقط از عدد تشکیل نشده باشد.</small>
          <label>تکرار رمز جدید<input id="pf-new-confirm" type="password" autocomplete="new-password" dir="ltr" required aria-describedby="pf-pw-validation" aria-invalid="false"></label>
          <p id="pf-pw-validation" class="pf-field-hint" role="status" aria-live="polite"></p>
          <div class="row" style="margin:6px 0 0"><button class="btn" type="submit" id="pf-pw-save" disabled>تغییر رمز</button></div>
          <div class="pf-msg" id="pf-pw-msg" role="status" aria-live="polite"></div>
        </form>
      </details>
      <div class="row" style="margin-top:12px"><button class="btn ghost" id="pf-logout">خروج از حساب</button></div>
    `);
    el.querySelector("#pf-theme-picker").append(window.PTGTheme.createControl());

    el.querySelector("#pf-logout").onclick = async () => {
      const accepted = await window.PTGDialog?.confirm?.("از حساب کاربری خارج می‌شوی؟", {
        title: "تأیید خروج",
        acceptText: "خروج از حساب",
        cancelText: "ماندن در حساب",
        tone: "danger",
      });
      if (!accepted) return;
      window.PTG_API.clearPlayer();
      location.reload();
    };
    const loadMessage = el.querySelector("#pf-load-message");
    const loadRetry = el.querySelector("#pf-load-retry");
    loadRetry.onclick = () => {
      loadRetry.disabled = true;
      loadRetry.textContent = "در حال تلاش…";
      openProfile();
    };
    const d = await fetchProfile();
    if (!d || !d.ok) {
      el.querySelector(".pf-sheet").setAttribute("aria-busy", "false");
      el.querySelector("#pf-name").textContent = me().name || "—";
      el.querySelector("#pf-un").textContent = me().username ? "@" + me().username : "—";
      el.querySelector("#pf-stats").textContent = "آمار پس از دریافت اطلاعات حساب نمایش داده می‌شود.";
      loadMessage.textContent = d?.error || "پروفایل در دسترس نیست. اتصال را بررسی کن و دوباره تلاش کن.";
      el.querySelector("#pf-load-status").classList.add("error");
      loadRetry.hidden = false;
      loadRetry.disabled = false;
      loadRetry.textContent = "تلاش دوباره";
      return;
    }

    const initial = (d.first_name || d.name || "؟").trim().slice(0, 2);
    const av = el.querySelector("#pf-av");
    renderAvatar(av, d);
    el.querySelector("#pf-name").textContent = d.name || "—";
    el.querySelector("#pf-un").textContent = "@" + (d.username || "—");
    el.querySelector("#pf-major-display").textContent = d.major || "";
    const bioDisplay = el.querySelector("#pf-bio-display");
    bioDisplay.textContent = d.bio || "";
    bioDisplay.hidden = !d.bio;
    applyGameTheme(d.theme || "brand");
    const faNumber = (value) => Number(value || 0).toLocaleString("fa-IR");
    // Keep every Persian digit in the same font face and weight; zeros are not decorative glyphs.
    const profileStatNumber = (value) => faNumber(value);

    const practiceTotals = d.practice && typeof d.practice === "object" ? d.practice : null;
    const practiceDataAvailable = !!practiceTotals && practiceTotals.records
      && typeof practiceTotals.records === "object" && d.practice_names && typeof d.practice_names === "object";
    const contestPlays = Number(d.plays || 0);
    const contestWins = Number(d.wins || 0);
    const bestScore = Number(d.best || 0);
    const hasPracticePlays = practiceDataAvailable
      && Object.values(practiceTotals.records).some(record => Number(record?.plays || 0) > 0);
    const statNote = (message, empty) => empty ? `<small class="pf-stat-note">${message}</small>` : "";
    el.querySelector("#pf-stats").innerHTML = `
      <div class="pf-stat" data-empty="${contestPlays === 0}"><b>${profileStatNumber(contestPlays)}</b><span>بازی مسابقه</span>${statNote("هنوز بازی‌ای ثبت نشده", contestPlays === 0)}</div>
      <div class="pf-stat" data-empty="${contestWins === 0}"><b>${profileStatNumber(contestWins)}</b><span>برد مسابقه</span>${statNote("پس از یک برد", contestWins === 0)}</div>
      <div class="pf-stat" data-empty="${contestPlays === 0}"><b>${profileStatNumber(bestScore)}</b><span>بهترین امتیاز یک بازی</span>${statNote("پس از ثبت بازی", contestPlays === 0)}</div>
      <div class="pf-stat" data-empty="${d.rank == null}"><b>${d.rank == null ? "—" : `<bdi dir="ltr">${profileStatNumber(d.rank)} / ${profileStatNumber(d.ranked_players)}</bdi>`}</b><span>رتبهٔ مسابقهٔ فعال</span>${statNote("پس از ثبت نتیجه", d.rank == null)}</div>
      <div class="pf-stat pf-practice-score" data-empty="${!practiceDataAvailable || !hasPracticePlays}"><b>${practiceDataAvailable ? profileStatNumber(practiceTotals.score) : "—"}</b><span>امتیاز تمرین</span>${statNote(practiceDataAvailable ? "هنوز تمرینی ثبت نشده" : "اطلاعات تمرین در دسترس نیست", !practiceDataAvailable || !hasPracticePlays)}</div>`;
    const practiceNames = d.practice_names && typeof d.practice_names === "object" ? d.practice_names : {};
    const practiceRecords = practiceDataAvailable ? practiceTotals.records : {};
    const practiceList = el.querySelector("#pf-practice-record-list");
    const practiceStatus = el.querySelector("#pf-practice-status");
    const practiceRetry = el.querySelector("#pf-practice-retry");
    practiceRetry.onclick = () => {
      practiceRetry.disabled = true;
      practiceRetry.textContent = "در حال تلاش…";
      openProfile();
    };
    if (!practiceDataAvailable) {
      practiceStatus.textContent = "دریافت رکوردهای بازی آزاد ممکن نشد. می‌توانی دوباره درخواست بدهی.";
      practiceStatus.hidden = false;
      practiceRetry.hidden = false;
      practiceList.textContent = "اطلاعات رکوردها هنوز در دسترس نیست.";
    } else {
      practiceStatus.hidden = true;
      practiceRetry.hidden = true;
      const playedRecords = Object.entries(practiceNames)
        .filter(([mode]) => Number(practiceRecords[mode]?.plays || 0) > 0);
      practiceList.innerHTML = playedRecords.map(([mode, name]) => {
        const record = practiceRecords[mode];
        const line = `${Number(record.plays || 0).toLocaleString("fa-IR")} تمرین · رکورد شخصی ${Number(record.best_score || 0).toLocaleString("fa-IR")} امتیاز${record.best_win ? ` · بهترین برد ${Number(record.best_win).toLocaleString("fa-IR")}` : ""}`;
        const icon = window.PTGArtworkMarkup?.(mode, `نماد ${String(name)}`, "ptg-image-artwork ptg-profile-game-artwork") || "";
        return `<div class="pf-practice-record"><span class="pf-record-art" aria-hidden="true">${icon}</span><span class="pf-record-copy"><b>${esc(name)}</b><span>${esc(line)}</span></span></div>`;
      }).join("") || `<div class="pf-empty-state pf-empty-records"><span class="pf-empty-mascot" aria-hidden="true">${robotSvg("ptg-robot-empty ptg-robot-empty-records", { pose: "think", prop: "book", section: "profile-empty" })}</span><div class="pf-empty-copy"><b>هنوز رکورد تمرینی نداری</b><span>پس از انجام بازی آزاد، بهترین نتیجه‌هایت در این بخش نمایش داده می‌شوند.</span></div></div>`;
    }

    // Only earned, admin-activated game badges are returned by the server.
    // Never render placeholders for unplayed or locked future games.
    const MODE_NAMES = d.badge_names || {};
    const badges = d.badges || {};
    const rows = Object.keys(badges)
      .filter((mode) => Number(badges[mode]?.wins || 0) > 0)
      .map((mode) => [mode, badges[mode]])
      .sort((a, b) => (b[1].wins - a[1].wins) || (b[1].best_score - a[1].best_score));
    const box = el.querySelector("#pf-badges");
    const medalNames = { 1: "طلایی", 2: "نقره‌ای", 3: "برنزی" };
    box.innerHTML = rows.length ? rows.map(([mode, row]) => {
      const bg = badgeOf(row);
      if (!bg) return "";
      const nm = MODE_NAMES[mode] || "بازی";
      const medals = [];
      if (medalNames[row.speed_rank]) {
        const seconds = Math.max(0, Number(row.fastest_ms || 0) / 1000).toLocaleString("fa-IR", {
          minimumFractionDigits: 1, maximumFractionDigits: 1,
        }).replace(/[.\/⁄∕／]/g, "٫");
        medals.push(`<span class="pf-medal speed ${["", "gold", "silver", "bronze"][row.speed_rank]}" dir="rtl" title="سریع‌ترین نتیجهٔ معتبر این بازی · رتبهٔ ${faNumber(row.speed_rank)}">${achievementArtwork("speed", "سرعت")}<span class="pf-medal-copy" dir="rtl" lang="fa">سرعت ${medalNames[row.speed_rank]} · <bdi class="pf-medal-value" dir="rtl" lang="fa">${seconds} ثانیه</bdi></span></span>`);
      }
      if (medalNames[row.precision_rank]) {
        const normalizedMistakes = String(row.fewest_mistakes ?? 0)
          .replace(/[۰-۹]/g, digit => String(digit.charCodeAt(0) - 0x06f0))
          .replace(/[٠-٩]/g, digit => String(digit.charCodeAt(0) - 0x0660));
        const parsedMistakes = Number(normalizedMistakes);
        const mistakeCount = Number.isSafeInteger(parsedMistakes) && parsedMistakes >= 0 ? parsedMistakes : null;
        const mistakeLabel = mistakeCount === 0 ? "بدون خطا" : mistakeCount === null ? "—" : `${faNumber(mistakeCount)} خطا`;
        medals.push(`<span class="pf-medal precision ${["", "gold", "silver", "bronze"][row.precision_rank]}" dir="rtl" title="کم‌اشتباه‌ترین بردهای این بازی · رتبهٔ ${faNumber(row.precision_rank)}">${achievementArtwork("accuracy", "دقت")}<span class="pf-medal-copy" dir="rtl" lang="fa">دقت ${medalNames[row.precision_rank]} · <bdi class="pf-medal-value" dir="rtl" lang="fa">${mistakeLabel}</bdi></span></span>`);
      }
      if (row.flawless) medals.push(`<span class="pf-medal flawless" dir="rtl" title="یک برد را بدون هیچ اشتباهی تمام کردی.">${achievementArtwork("flawless", "بدون خطا")}<span class="pf-medal-copy" dir="rtl" lang="fa">بدون خطا</span></span>`);
      const detail = `${faNumber(row.best_score)} امتیاز برتر · ${faNumber(row.wins)} برد`;
      const gameArtwork = window.PTGArtworkMarkup?.(mode, `نماد ${nm}`, "ptg-image-artwork ptg-profile-game-artwork") || "";
      return `<div class="pf-badge ${bg.key}" title="${esc(bg.label)}">
        <div class="pf-badge-head" dir="rtl">
          <span class="pf-b-ico">${gameArtwork}</span>
          <span class="pf-badge-copy">
            <span class="pf-b-nm">${esc(nm)}</span>
            <span class="pf-b-sc">${esc(detail)}</span>
          </span>
        </div>
        ${medals.length ? `<span class="pf-medals">${medals.join("")}</span>` : ""}
      </div>`;
    }).join("") : `<div class="pf-empty-state pf-empty-badges"><span class="pf-empty-mascot" aria-hidden="true">${robotSvg("ptg-robot-empty ptg-robot-empty-badges", { pose: "wave", prop: "medal", section: "profile-empty" })}</span><div class="pf-empty-copy"><b>هنوز نشانی نگرفته‌ای</b><span>پس از نخستین برد معتبر، دستاوردها و نشان‌ها در این بخش نمایش داده می‌شوند.</span></div></div>`;

    const earnedRewards = Array.isArray(d.rewards) ? d.rewards : [];
    const rewardSection = el.querySelector("#pf-rewards-section");
    if (earnedRewards.length) {
      rewardSection.hidden = false;
      const rewardList = el.querySelector("#pf-rewards");
      rewardList.innerHTML = earnedRewards.map((reward) => {
        const day = new Date(Number(reward.created_at || 0) * 1000)
          .toLocaleDateString("fa-IR", { year: "numeric", month: "short", day: "numeric" });
        const rewardType = REWARD_TYPE_NAMES[reward.reward_type] || REWARD_TYPE_NAMES.other;
        const deliveryStatus = reward.delivery_status === "delivered" ? "تحویل‌شده" : "در انتظار تحویل";
        const secureValue = reward.delivery_status === "delivered" ? String(reward.value || "").trim() : "";
        const secureUrl = secureValue ? safeRewardUrl(secureValue) : "";
        const secureMarkup = secureUrl
          ? `<div class="pf-reward-actions"><a class="btn ghost pf-reward-link" href="${esc(secureUrl)}" target="_blank" rel="noopener noreferrer">مشاهده / دریافت جایزه</a></div>`
          : secureValue
            ? `<div class="pf-reward-actions"><code class="pf-reward-code" dir="ltr">${esc(secureValue)}</code><button class="btn ghost pf-reward-copy" type="button" data-pf-reward-copy="${esc(secureValue)}">کپی کد</button></div>`
            : "";
        return `<article class="pf-reward"><span class="pf-reward-icon" aria-hidden="true">${rewardIcon(reward.emoji)}</span>
          <div class="pf-reward-content"><b>${esc(reward.title)}</b>
            <p class="pf-reward-meta"><span>نوع جایزه:</span> ${esc(rewardType)} · <span>وضعیت تحویل:</span> ${esc(deliveryStatus)}</p>
            <p class="pf-reward-message"><span>پیام برگزارکننده:</span> ${esc(reward.message || "پیامی برای این جایزه ثبت نشده است.")}</p>
            <time>${esc(day)}</time>${secureMarkup}</div></article>`;
      }).join("");
      rewardList.querySelectorAll("[data-pf-reward-copy]").forEach(button => {
        button.addEventListener("click", async () => {
          try {
            await navigator.clipboard.writeText(button.dataset.pfRewardCopy || "");
            button.textContent = "کپی شد";
          } catch {
            button.textContent = "کپی انجام نشد";
          }
        });
      });
    }

    // فرم ویرایش
    el.querySelector("#pf-first").value = d.first_name || "";
    el.querySelector("#pf-last").value = d.last_name || "";
    const bioEl = el.querySelector("#pf-bio");
    const bioCount = el.querySelector("#pf-bio-count");
    if (bioEl) {
      bioEl.value = d.bio || "";
      const updateBioCount = () => { bioCount.textContent = `${bioEl.value.length.toLocaleString("fa-IR")} از ۱۶۰ نویسه`; };
      bioEl.addEventListener("input", updateBioCount);
      updateBioCount();
    }
    const profileDegreeGroup = el.querySelector("#pf-degree-group");
    const profileStudentIdField = el.querySelector("#pf-student-id-field");
    const profileStudentIdInput = el.querySelector("#pf-student-id");
    const profileStudentIdStatus = el.querySelector("#pf-student-id-status");
    const profileStudentIdError = el.querySelector("#pf-student-id-error");
    const profilePhoneInput = el.querySelector("#pf-phone");
    profileStudentIdInput.value = latinDigits(d.student_id || "");
    profilePhoneInput.value = d.phone || "";
    const profilePhoneError = el.querySelector("#pf-phone-error");
    const normalizeProfilePhone = raw => {
      const phone = latinDigits(raw).replace(/\s+/g, "");
      return /^09\d{9}$/.test(phone) ? phone : "";
    };
    const profilePhoneIsValid = raw => !!normalizeProfilePhone(raw);
    const savedEducationLevel = EDUCATION_LEVEL_PICKER.values.includes(d.education_level)
      ? d.education_level : "";
    profileDegreeGroup.querySelectorAll('input[type="radio"]').forEach(radio => {
      radio.checked = radio.value === savedEducationLevel;
    });
    EDUCATION_LEVEL_PICKER.syncAria(profileDegreeGroup);
    const profileMajorInput = el.querySelector("#pf-major");
    profileMajorInput.value = normalizeMajorText(d.major);
    const profileMajorLabelText = el.querySelector("#pf-major-label-text");
    const profileMajorRequiredMark = el.querySelector("#pf-major-required-mark");
    const profileDegreeError = el.querySelector("#pf-degree-error");
    const profileMajorError = el.querySelector("#pf-major-error");
    const profileMajorTouched = { education_level: false, major: false, student_id: false, phone: false };
    const profileSidAvailability = { timer: 0, sequence: 0, value: "", status: "" };
    const resetProfileSidAvailability = () => {
      clearTimeout(profileSidAvailability.timer);
      profileSidAvailability.timer = 0;
      profileSidAvailability.sequence += 1;
      profileSidAvailability.value = "";
      profileSidAvailability.status = "";
      profileStudentIdStatus.textContent = "";
      profileStudentIdStatus.classList.remove("is-success");
    };
    const syncProfileDegreeFields = () => {
      const selectedLevel = EDUCATION_LEVEL_PICKER.value(profileDegreeGroup);
      const isStudent = STUDENT_EDUCATION_LEVELS.includes(selectedLevel);
      const isNonStudent = selectedLevel === NON_STUDENT_EDUCATION_LEVEL;
      profileMajorLabelText.textContent = isNonStudent ? "رشته یا حوزهٔ فعالیت" : "رشتهٔ تحصیلی";
      profileMajorInput.required = true;
      profileMajorInput.setAttribute("aria-required", "true");
      profileMajorRequiredMark.hidden = false;
      profileStudentIdField.hidden = !isStudent;
      profileStudentIdInput.disabled = !isStudent;
      profileStudentIdInput.required = isStudent;
      if (isNonStudent) {
        profileStudentIdInput.value = "";
        profileStudentIdInput.dataset.ptgTouched = "false";
        profileMajorTouched.student_id = false;
        resetProfileSidAvailability();
      }
      return selectedLevel;
    };
    syncProfileDegreeFields();
    let chosen = d.avatar || "";
    let originalProfileState = null;
    let avatarProcessing = false;
    let profileSaving = false;
    const profileMajorErrors = () => {
      const educationLevel = EDUCATION_LEVEL_PICKER.value(profileDegreeGroup);
      const isStudent = STUDENT_EDUCATION_LEVELS.includes(educationLevel);
      const isNonStudent = educationLevel === NON_STUDENT_EDUCATION_LEVEL;
      const major = normalizeMajorText(profileMajorInput.value);
      const majorLength = Array.from(major).length;
      const studentId = latinDigits(profileStudentIdInput.value.trim());
      const studentIdTaken = profileSidAvailability.value === studentId && profileSidAvailability.status === "taken";
      return {
        education_level: EDUCATION_LEVEL_PICKER.values.includes(educationLevel)
          ? "" : "مقطع تحصیلی را انتخاب کن.",
        major: !major ? (isNonStudent ? "رشته یا حوزهٔ فعالیت را وارد کن." : "رشتهٔ تحصیلی را وارد کن.")
          : majorLength > 80 ? "رشته یا حوزهٔ فعالیت باید حداکثر ۸۰ نویسه باشد." : "",
        student_id: !isStudent ? "" : !/^[0-9]{6,15}$/.test(studentId)
          ? "شمارهٔ دانشجویی را درست وارد کن." : studentIdTaken ? "این شمارهٔ دانشجویی قبلاً ثبت شده است." : "",
        phone: profilePhoneIsValid(profilePhoneInput.value) ? "" : "شمارهٔ تلفن همراه را درست وارد کن.",
      };
    };
    const scheduleProfileStudentIdAvailability = () => {
      clearTimeout(profileSidAvailability.timer);
      profileSidAvailability.timer = 0;
      profileSidAvailability.sequence += 1;
      const requestSequence = profileSidAvailability.sequence;
      const studentId = latinDigits(profileStudentIdInput.value.trim());
      profileSidAvailability.value = studentId;
      profileSidAvailability.status = "";
      profileStudentIdStatus.textContent = "";
      profileStudentIdStatus.classList.remove("is-success");
      if (!STUDENT_EDUCATION_LEVELS.includes(EDUCATION_LEVEL_PICKER.value(profileDegreeGroup))
        || !/^[0-9]{6,15}$/.test(studentId)) {
        syncProfileMajorErrors();
        return;
      }
      profileSidAvailability.timer = window.setTimeout(async () => {
        profileSidAvailability.status = "checking";
        profileStudentIdStatus.textContent = "در حال بررسی…";
        try {
          const response = await window.PTG_API.api("/api/signup-availability", { student_id: studentId });
          const currentId = latinDigits(profileStudentIdInput.value.trim());
          if (profileSidAvailability.sequence !== requestSequence || currentId !== studentId || !el.isConnected) return;
          profileSidAvailability.status = response.student_id_available ? "available" : "taken";
          profileStudentIdStatus.textContent = response.student_id_available ? "این شمارهٔ دانشجویی آزاد است." : "";
          profileStudentIdStatus.classList.toggle("is-success", response.student_id_available);
        } catch {
          if (profileSidAvailability.sequence !== requestSequence) return;
          profileSidAvailability.status = "unknown";
          profileStudentIdStatus.textContent = "بررسی انجام نشد؛ هنگام ذخیره دوباره بررسی می‌شود.";
          profileStudentIdStatus.classList.remove("is-success");
        }
        syncProfileMajorErrors();
        syncProfileSaveButton();
      }, 400);
      syncProfileMajorErrors();
    };
    const syncProfileMajorErrors = (force = false) => {
      if (force) {
        profileMajorTouched.education_level = true;
        profileMajorTouched.major = true;
        profileMajorTouched.student_id = true;
        profileMajorTouched.phone = true;
      }
      const errors = profileMajorErrors();
      const isStudent = STUDENT_EDUCATION_LEVELS.includes(EDUCATION_LEVEL_PICKER.value(profileDegreeGroup));
      const degreeVisible = !!errors.education_level && profileMajorTouched.education_level;
      const majorVisible = !!errors.major && profileMajorTouched.major;
      const studentIdVisible = isStudent && !!errors.student_id && profileMajorTouched.student_id;
      const phoneVisible = !!errors.phone && profileMajorTouched.phone;
      profileDegreeGroup.setAttribute("aria-invalid", String(degreeVisible));
      profileDegreeError.textContent = degreeVisible ? errors.education_level : "";
      profileDegreeError.hidden = !degreeVisible;
      profileMajorInput.setAttribute("aria-invalid", String(majorVisible));
      profileMajorInput.classList.toggle("is-invalid", majorVisible);
      profileMajorError.textContent = majorVisible ? errors.major : "";
      profileMajorError.hidden = !majorVisible;
      profileStudentIdInput.setAttribute("aria-invalid", String(studentIdVisible));
      profileStudentIdInput.classList.toggle("is-invalid", studentIdVisible);
      profileStudentIdError.textContent = studentIdVisible ? errors.student_id : "";
      profileStudentIdError.hidden = !studentIdVisible;
      profilePhoneInput.setAttribute("aria-invalid", String(phoneVisible));
      profilePhoneInput.classList.toggle("is-invalid", phoneVisible);
      profilePhoneError.textContent = phoneVisible ? errors.phone : "";
      profilePhoneError.hidden = !phoneVisible;
      return errors;
    };
    if (STUDENT_EDUCATION_LEVELS.includes(EDUCATION_LEVEL_PICKER.value(profileDegreeGroup))) {
      scheduleProfileStudentIdAvailability();
    }
    profileDegreeGroup.addEventListener("change", () => {
      profileMajorTouched.education_level = true;
      EDUCATION_LEVEL_PICKER.syncAria(profileDegreeGroup);
      syncProfileDegreeFields();
      if (STUDENT_EDUCATION_LEVELS.includes(EDUCATION_LEVEL_PICKER.value(profileDegreeGroup))) {
        scheduleProfileStudentIdAvailability();
      }
      syncProfileMajorErrors();
      syncProfileSaveButton();
    });
    const captureProfileState = () => {
      const educationLevel = EDUCATION_LEVEL_PICKER.value(profileDegreeGroup);
      const studentId = educationLevel === NON_STUDENT_EDUCATION_LEVEL
        ? "" : latinDigits(profileStudentIdInput.value.trim());
      const phone = normalizeProfilePhone(profilePhoneInput.value) || profilePhoneInput.value.trim();
      return {
        first_name: el.querySelector("#pf-first").value.trim(),
        last_name: el.querySelector("#pf-last").value.trim(),
        student_id: studentId,
        phone,
        education_level: educationLevel,
        major: normalizeMajorText(profileMajorInput.value),
        bio: bioEl?.value || "",
        avatar: chosen,
        theme: window.PTGTheme?.current?.() || chosenTheme,
      };
    };
    let chosenTheme = applyGameTheme(d.theme || "brand");
    const profileForm = el.querySelector("#pf-form");
    const profileSaveButton = el.querySelector("#pf-save");
    const themeStatus = el.querySelector("#pf-theme-status");
    const profileNonEducationFieldsAreValid = () => {
      const first = el.querySelector("#pf-first").value.trim();
      const last = el.querySelector("#pf-last").value.trim();
      const studentId = latinDigits(profileStudentIdInput.value.trim());
      const isStudent = STUDENT_EDUCATION_LEVELS.includes(EDUCATION_LEVEL_PICKER.value(profileDegreeGroup));
      const bio = bioEl?.value || "";
      return first.length >= 2 && first.length <= 24
        && last.length >= 2 && last.length <= 32
        && (!isStudent || /^[0-9]{6,15}$/.test(studentId))
        && profilePhoneIsValid(profilePhoneInput.value)
        && bio.length <= 160 && !/[<>]/.test(bio);
    };
    const profileFormIsValid = () => {
      const errors = profileMajorErrors();
      return profileNonEducationFieldsAreValid() && Object.values(errors).every(message => !message);
    };
    const syncProfileSaveButton = () => {
      const dirty = originalProfileState !== null
        && JSON.stringify(captureProfileState()) !== JSON.stringify(originalProfileState);
      profileSaveButton.disabled = !dirty || profileSaving || avatarProcessing;
      const saveMessage = el.querySelector("#pf-msg");
      if (dirty && saveMessage?.dataset.state === "saved") {
        saveMessage.textContent = "";
        delete saveMessage.dataset.state;
      }
      const dirtyStatus = el.querySelector("#pf-dirty-status");
      if (dirtyStatus) dirtyStatus.textContent = dirty ? "تغییرات ذخیره‌نشده داری." : "همهٔ تغییرات ذخیره شده‌اند.";
    };
    activeProfileThemeSync = (state = {}) => {
      if (!el.isConnected) {
        activeProfileThemeSync = null;
        return;
      }
      const currentTheme = window.PTGTheme?.current?.() || chosenTheme;
      if (state.saved === true && state.theme === currentTheme && originalProfileState) {
        originalProfileState.theme = state.theme;
        themeStatus.textContent = "تم سایت ذخیره شد.";
      } else if (state.saved === false) {
        themeStatus.textContent = "ذخیرهٔ تم انجام نشد؛ انتخاب این مرورگر حفظ شده است.";
      } else if (state.saved === true) {
        themeStatus.textContent = "در حال ذخیرهٔ انتخاب تازه…";
      } else {
        themeStatus.textContent = "در حال ذخیرهٔ تم…";
      }
      syncProfileSaveButton();
    };
    const markProfileMajorTouched = target => {
      if (!(target instanceof Element)) return;
      if (target.closest("#pf-degree-group")) profileMajorTouched.education_level = true;
      if (target === profileMajorInput) profileMajorTouched.major = true;
      if (target === profileStudentIdInput) profileMajorTouched.student_id = true;
      if (target === profilePhoneInput) profileMajorTouched.phone = true;
      if (target.closest("#pf-degree-group")) EDUCATION_LEVEL_PICKER.syncAria(profileDegreeGroup);
    };
    const syncProfileFormState = event => {
      markProfileMajorTouched(event.target);
      if (event.target === profileStudentIdInput) scheduleProfileStudentIdAvailability();
      syncProfileMajorErrors();
      syncProfileSaveButton();
    };
    profileForm.addEventListener("input", syncProfileFormState);
    profileForm.addEventListener("change", syncProfileFormState);
    profileForm.addEventListener("focusout", event => {
      markProfileMajorTouched(event.target);
      if (event.target === profileMajorInput) profileMajorInput.value = normalizeMajorText(profileMajorInput.value);
      if (event.target === profileStudentIdInput) {
        profileStudentIdInput.value = latinDigits(profileStudentIdInput.value.trim());
        scheduleProfileStudentIdAvailability();
      }
      if (event.target === profilePhoneInput) {
        profilePhoneInput.value = normalizeProfilePhone(profilePhoneInput.value) || profilePhoneInput.value.trim();
      }
      syncProfileMajorErrors();
      syncProfileSaveButton();
    }, true);
    const passwordForm = el.querySelector("#pf-pw");
    const currentPassword = el.querySelector("#pf-cur");
    const newPassword = el.querySelector("#pf-new");
    const confirmNewPassword = el.querySelector("#pf-new-confirm");
    const passwordSubmit = el.querySelector("#pf-pw-save");
    const passwordValidation = el.querySelector("#pf-pw-validation");
    const passwordFormIsValid = () => currentPassword.value.length > 0
      && newPassword.value.length >= 8 && !/^\d+$/.test(newPassword.value)
      && newPassword.value !== currentPassword.value
      && confirmNewPassword.value === newPassword.value;
    const syncPasswordButton = () => {
      const value = newPassword.value;
      const confirmMismatch = !!confirmNewPassword.value && confirmNewPassword.value !== value;
      let message = "";
      if (value && value.length < 8) message = "رمز جدید باید دست‌کم ۸ نویسه باشد.";
      else if (value && /^\d+$/.test(value)) message = "رمز جدید نباید فقط از عدد تشکیل شود.";
      else if (value && value === currentPassword.value) message = "رمز جدید باید با رمز فعلی تفاوت داشته باشد.";
      else if (confirmMismatch) message = "تکرار رمز جدید با آن یکسان نیست.";
      newPassword.setAttribute("aria-invalid", String(!!message && !confirmMismatch));
      confirmNewPassword.setAttribute("aria-invalid", String(confirmMismatch));
      confirmNewPassword.classList.toggle("is-invalid", confirmMismatch);
      newPassword.classList.toggle("is-invalid", !!message && !confirmMismatch);
      passwordValidation.classList.toggle("is-error", !!message);
      passwordValidation.textContent = message;
      passwordSubmit.disabled = !passwordFormIsValid();
    };
    passwordForm.addEventListener("input", syncPasswordButton);
    passwordForm.addEventListener("change", syncPasswordButton);
    // Stable numbered artwork; older saved values are only mapped for display until a new choice is made.
    const AVATARS = AVATAR_PRESETS.map(([id, label]) => [`avatar:${id}`, label]);
    const avrow = el.querySelector("#pf-avrow");
    const avatarStatus = el.querySelector("#pf-avatar-status");
    const avatarFileInput = el.querySelector("#pf-avatar-upload");
    const avatarUploadRow = el.querySelector("#pf-upload-row");
    const avatarUploadTrigger = el.querySelector("#pf-avatar-upload-trigger");
    const avatarRemoveButton = el.querySelector("#pf-avatar-remove");
    const avatarPreview = el.querySelector("#pf-avatar-preview");
    const avatarPreviewImage = el.querySelector("#pf-avatar-preview-image");
    const avatarPreviewCopy = el.querySelector("#pf-avatar-preview-copy");
    avrow.replaceChildren();
    const avatarChoice = (value, label, initials = false) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = initials ? "pf-av-opt pf-avatar-initials" : "pf-av-opt";
      button.dataset.av = value;
      button.title = label;
      button.setAttribute("aria-label", initials ? "استفاده از حروف اول نام" : `آواتار ${label}`);
      button.setAttribute("aria-pressed", "false");
      renderAvatar(button, { avatar: value, first_name: d.first_name, name: d.name }, { lazy: !initials });
      if (initials) {
        const copy = document.createElement("span");
        copy.className = "pf-avatar-choice-label";
        copy.textContent = label;
        button.append(copy);
      }
      return button;
    };
    avrow.append(avatarChoice("", "حروف نام", true), ...AVATARS.map(([value, label]) => avatarChoice(value, label)));
    const avatarOptionCount = AVATARS.length;
    const mobileAvatarColumns = 3;
    const desktopAvatarColumns = 6;
    avrow.style.setProperty("--pf-avatar-columns-mobile", String(mobileAvatarColumns));
    avrow.style.setProperty("--pf-avatar-columns-desktop", String(desktopAvatarColumns));
    el.querySelector("#pf-avatar-count").textContent = `· ${avatarOptionCount.toLocaleString("fa-IR")} آواتار`;
    const setAvatarStatus = (message, error = false) => {
      avatarStatus.textContent = message;
      avatarStatus.classList.toggle("is-error", error);
    };
    const updateAvatarEditor = () => {
      const isPhoto = String(chosen).startsWith("data:image/");
      avatarPreview.hidden = !isPhoto;
      avatarRemoveButton.hidden = !isPhoto;
      avatarUploadTrigger.textContent = isPhoto ? "جایگزینی تصویر" : "انتخاب تصویر از گالری";
      if (isPhoto) {
        avatarPreviewImage.src = chosen;
        avatarPreviewCopy.textContent = chosen === String(d.avatar || "")
          ? "تصویر فعلی حساب؛ برای برداشتن یا جایگزینی از دکمه‌ها استفاده کن."
          : "این پیش‌نمایش پس از ذخیره در حساب ثبت می‌شود.";
      } else {
        avatarPreviewImage.removeAttribute("src");
        avatarPreviewCopy.textContent = "";
      }
      const selectedAvatar = chosen ? `avatar:${resolveAvatarPresetId(String(chosen))}` : "";
      avrow.querySelectorAll(".pf-av-opt").forEach(button => {
        const active = !isPhoto && button.dataset.av === selectedAvatar;
        button.classList.toggle("on", active);
        button.setAttribute("aria-pressed", String(active));
      });
      renderAvatar(av, { avatar: chosen, first_name: d.first_name, name: d.name });
    };
    function selectAvatar(value, message = "آواتار انتخاب شد؛ برای ثبت، پروفایل را ذخیره کن.") {
      chosen = value;
      updateAvatarEditor();
      setAvatarStatus(message);
      syncProfileSaveButton();
    }
    avrow.querySelectorAll(".pf-av-opt").forEach(button => {
      button.onclick = () => {
        const replacingPhoto = String(chosen || "").startsWith("data:image/");
        const message = button.dataset.av
          ? "آواتار برداری انتخاب شد؛ برای ثبت، پروفایل را ذخیره کن."
          : replacingPhoto
            ? "تصویر انتخاب‌شده کنار گذاشته شد؛ حروف نام جایگزین می‌شوند. برای ثبت، پروفایل را ذخیره کن."
            : "حروف نام انتخاب شدند؛ برای ثبت، پروفایل را ذخیره کن.";
        selectAvatar(button.dataset.av, message);
      };
    });
    avatarRemoveButton.onclick = () => selectAvatar("avatar:robot", "تصویر برداشته شد؛ آواتار ربات جایگزین می‌شود. برای ثبت، پروفایل را ذخیره کن.");
    avatarFileInput.addEventListener("change", async () => {
      const file = avatarFileInput.files?.[0];
      if (!file) return;
      avatarProcessing = true;
      avatarUploadRow.setAttribute("aria-busy", "true");
      avatarFileInput.disabled = true;
      avatarUploadTrigger.setAttribute("aria-disabled", "true");
      avatarRemoveButton.disabled = true;
      avrow.querySelectorAll(".pf-av-opt").forEach(button => { button.disabled = true; });
      setAvatarStatus("در حال بررسی و فشرده‌سازی تصویر…");
      syncProfileSaveButton();
      try {
        chosen = await compressAvatarFile(file);
        updateAvatarEditor();
        setAvatarStatus("پیش‌نمایش آماده است؛ تصویر پس از ذخیرهٔ پروفایل ثبت می‌شود.");
      } catch (error) {
        setAvatarStatus(error?.message || "تصویر آماده نشد؛ فایل دیگری انتخاب کن.", true);
      } finally {
        avatarProcessing = false;
        avatarUploadRow.removeAttribute("aria-busy");
        avatarFileInput.disabled = false;
        avatarUploadTrigger.removeAttribute("aria-disabled");
        avatarRemoveButton.disabled = false;
        avrow.querySelectorAll(".pf-av-opt").forEach(button => { button.disabled = false; });
        avatarFileInput.value = "";
        syncProfileSaveButton();
      }
    });
    updateAvatarEditor();
    if (String(chosen).startsWith("data:image/")) {
      setAvatarStatus("تصویر فعلی حساب حفظ شده است؛ می‌توانی آن را جایگزین یا حذف کنی.");
    }
    originalProfileState = captureProfileState();
    profileForm.onsubmit = async (ev) => {
      ev.preventDefault();
      const msg = el.querySelector("#pf-msg");
      if (!profileFormIsValid()) {
        syncProfileMajorErrors(true);
        syncProfileSaveButton();
        msg.textContent = "فیلدهای لازم را کامل و معتبر وارد کن.";
        msg.dataset.state = "error";
        return;
      }
      const submitted = captureProfileState();
      const removedPhotoForPreset = String(d.avatar || "").startsWith("data:image/")
        && submitted.avatar === "avatar:robot";
      const controls = Array.from(profileForm.elements)
        .filter(control => "disabled" in control)
        .map(control => [control, control.disabled]);
      profileSaving = true;
      profileForm.setAttribute("aria-busy", "true");
      controls.forEach(([control]) => { control.disabled = true; });
      msg.textContent = "در حال ذخیرهٔ پروفایل…";
      msg.dataset.state = "saving";
      syncProfileSaveButton();
      try {
        const res = await fetch(`${API}/api/profile`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            player_token: ON.playerToken,
            first_name: submitted.first_name,
            last_name: submitted.last_name,
            student_id: submitted.student_id,
            phone: submitted.phone,
            education_level: submitted.education_level,
            major: submitted.major,
            bio: submitted.bio,
            avatar: submitted.avatar,
            theme: submitted.theme,
          }),
        }).then(r => r.json());
        if (!res.ok) throw new Error(res.error || "ذخیره نشد");
        ON.playerName = res.name; ON.major = res.major; ON.studentId = res.student_id || "";
        window.PTG_API.persistPlayerSession();
        el.querySelector("#pf-first").value = res.first_name || "";
        el.querySelector("#pf-last").value = res.last_name || "";
        profileStudentIdInput.value = latinDigits(ON.studentId);
        profilePhoneInput.value = res.phone || "";
        const savedEducationLevel = EDUCATION_LEVEL_PICKER.values.includes(res.education_level)
          ? res.education_level : "";
        profileDegreeGroup.querySelectorAll('input[type="radio"]').forEach(radio => {
          radio.checked = radio.value === savedEducationLevel;
        });
        EDUCATION_LEVEL_PICKER.syncAria(profileDegreeGroup);
        syncProfileDegreeFields();
        profileMajorInput.value = normalizeMajorText(res.major);
        profileMajorTouched.education_level = false;
        profileMajorTouched.major = false;
        profileMajorTouched.student_id = false;
        profileMajorTouched.phone = false;
        resetProfileSidAvailability();
        syncProfileMajorErrors();
        el.querySelector("#pf-name").textContent = res.name;
        el.querySelector("#pf-major-display").textContent = res.major || "";
        bioEl.value = res.bio || "";
        const savedBioCount = el.querySelector("#pf-bio-count");
        if (savedBioCount) savedBioCount.textContent = `${bioEl.value.length.toLocaleString("fa-IR")} از ۱۶۰ نویسه`;
        bioDisplay.textContent = res.bio || "";
        bioDisplay.hidden = !res.bio;
        chosenTheme = applyGameTheme(res.theme || submitted.theme || chosenTheme);
        if (Object.prototype.hasOwnProperty.call(res, "avatar")) {
          chosen = String(res.avatar || "");
          d.avatar = chosen;
        }
        updateAvatarEditor();
        setAvatarStatus(String(chosen).startsWith("data:image/")
          ? "تصویر پروفایل ذخیره شد و در نمایه، سربرگ و جدول رتبه‌ها نمایش داده می‌شود."
          : removedPhotoForPreset
            ? "تصویر قبلی حذف شد و آواتار ربات جایگزین شد."
            : chosen ? "آواتار برداری در پروفایلت ذخیره شد."
              : "حروف نام به‌عنوان آواتار ذخیره شدند.");
        paintProfileButton(res);
        originalProfileState = captureProfileState();
        msg.textContent = "تغییرات پروفایل ذخیره شد.";
        msg.dataset.state = "saved";
      } catch (error) {
        if (error?.message === "این شمارهٔ دانشجویی قبلاً ثبت شده است.") {
          profileSidAvailability.value = submitted.student_id;
          profileSidAvailability.status = "taken";
          profileStudentIdStatus.textContent = "";
          profileStudentIdStatus.classList.remove("is-success");
          profileMajorTouched.student_id = true;
          syncProfileMajorErrors();
        }
        msg.textContent = error?.message || "ذخیرهٔ پروفایل انجام نشد.";
        msg.dataset.state = "error";
      } finally {
        profileSaving = false;
        profileForm.removeAttribute("aria-busy");
        controls.forEach(([control, wasDisabled]) => { control.disabled = wasDisabled; });
        syncProfileSaveButton();
      }
    };

    passwordForm.onsubmit = async (ev) => {
      ev.preventDefault();
      const msg = el.querySelector("#pf-pw-msg");
      if (!passwordFormIsValid()) { syncPasswordButton(); return; }
      passwordSubmit.disabled = true;
      msg.textContent = "در حال تغییر رمز…";
      try {
        const res = await fetch(`${API}/api/password`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            player_token: ON.playerToken,
            current: currentPassword.value,
            new: newPassword.value,
          }),
        }).then(r => r.json());
        if (!res.ok) throw new Error(res.error || "تغییر رمز انجام نشد");
        if (!res.player_token) throw new Error("رمز عوض شد اما نشست تازه دریافت نشد؛ دوباره وارد شو.");
        ON.playerToken = res.player_token;
        window.PTG_API.persistPlayerSession();
        msg.textContent = "رمز عوض شد؛ نشست‌های قبلی از حساب خارج شدند.";
        currentPassword.value = "";
        newPassword.value = "";
        confirmNewPassword.value = "";
        syncPasswordButton();
      } catch (e) {
        msg.textContent = e.message || "تغییر رمز انجام نشد.";
      } finally { syncPasswordButton(); }
    };

    el.querySelector(".pf-sheet").setAttribute("aria-busy", "false");
    el.querySelector("#pf-load-status").hidden = true;
    el.querySelectorAll(".pf-edit:not(#pf-rewards-section)").forEach(section => { section.hidden = false; });
    syncProfileSaveButton();
    syncPasswordButton();
  }

  window.PTGOpenProfile = openProfile;

  window.PTGRefreshProfile = refreshProfile;

})();
