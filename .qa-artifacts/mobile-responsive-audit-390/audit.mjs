import chromiumBinary from "/tmp/ptg-browser/node_modules/@sparticuz/chromium/build/index.js";
import { chromium } from "/tmp/ptg-browser/node_modules/playwright-core/index.mjs";
import fs from "node:fs";
import path from "node:path";
import { createServer } from "node:http";

const repo = process.cwd();
const out = path.resolve(".qa-artifacts/mobile-responsive-audit-390");
const html = fs.readFileSync(path.join(repo, "public/play-the-game.html"), "utf8");
const fixtures = JSON.parse(fs.readFileSync(path.join(repo, ".qa-artifacts/mobile-responsive/game-fixtures.json"), "utf8"));
const themesAll = ["candy-robot", "midnight-mascot"];
const themes = process.env.MOBILE_AUDIT_THEMES
  ? process.env.MOBILE_AUDIT_THEMES.split(",").filter(theme => themesAll.includes(theme))
  : themesAll;
const expectedModes = Object.keys(fixtures);
const expectedPracticeModes = expectedModes.filter(mode => mode.startsWith("practice_"));
const pageErrors = [];
const requestErrors = [];
const apiCalls = [];
const badResponses = [];
const notFound = [];
const results = [];
const failures = [];
fs.mkdirSync(out, { recursive: true });

function assert(condition, message) {
  if (!condition) throw new Error(message);
}
function pushFailure(theme, screen, message, detail = undefined) {
  failures.push({ theme, screen, message, ...(detail === undefined ? {} : { detail }) });
}
function addIssues(theme, screen, issues) {
  for (const issue of issues) pushFailure(theme, screen, issue.message || issue, issue.detail);
}
function gameFor(mode) {
  const fixture = fixtures[mode];
  assert(fixture?.game, `Fixture is missing game ${mode}`);
  return structuredClone(fixture.game);
}

const practiceRecords = Object.fromEntries(expectedPracticeModes.map((mode, index) => [mode, {
  plays: index + 2,
  wins: index + 1,
  best_win: 310 + index * 37,
  best_score: 390 + index * 53,
}]));
const practiceNames = Object.fromEntries(expectedModes.map(mode => [mode,
  String(fixtures[mode].game.name || fixtures[mode].game.title || mode)]));
const badges = {
  sort: { plays: 4, wins: 3, best_win: 1240, best_score: 1240, speed_rank: 1, fastest_ms: 42350, precision_rank: 2, fewest_mistakes: 0, flawless: true },
  graph: { plays: 3, wins: 2, best_win: 980, best_score: 980, speed_rank: 3, fastest_ms: 88700, precision_rank: 1, fewest_mistakes: 0, flawless: true },
  dfa: { plays: 3, wins: 2, best_win: 1110, best_score: 1110, speed_rank: 2, fastest_ms: 63820, precision_rank: 3, fewest_mistakes: 1, flawless: false },
};
const player = {
  ok: true, player_id: 910503, player_token: "mobile-responsive-audit-fixture-token",
  name: "بازیکن آزمایشی", first_name: "بازیکن", last_name: "آزمایشی",
  username: "qa.mobile.audit", student_id: "40123456", phone: "09123456789",
  major: "علوم کامپیوتر", avatar: "avatar:robot", bio: "",
  plays: 9, wins: 7, best: 3240, rank: 3, ranked_players: 9,
  practice: { plays: 63, score: 4210, records: practiceRecords },
  practice_names: practiceNames, badges,
  badge_names: { sort: "مرتب‌سازی کد", graph: "مسیر گمشده", dfa: "ماشین حالت" },
  rewards: [], theme: "candy-robot",
};
const scores = [
  { name: "آرمان رضایی", score: 9850, lines: "۸/۸ بازی", avatar: "avatar:robot" },
  { name: "نیلوفر احمدی", score: 8640, lines: "۷/۸ بازی", avatar: "" },
  { name: "سامان کریمی", score: 7425, lines: "۶/۸ بازی", avatar: "avatar:cat" },
  { name: "رها محمدی", score: 6310, lines: "۶/۸ بازی", avatar: "" },
  { name: "کیان نادری", score: 5280, lines: "۵/۸ بازی", avatar: "avatar:fox" },
  { name: "هستی رضایی", score: 4165, lines: "۴/۸ بازی", avatar: "" },
  { name: "پارسا نیک‌نام", score: 3040, lines: "۳/۸ بازی", avatar: "avatar:owl" },
  { name: "درسا محسنی", score: 1980, lines: "۲/۸ بازی", avatar: "" },
  { name: "مهدیار افشار", score: 940, lines: "۱/۸ بازی", avatar: "avatar:rocket" },
];
const games = expectedModes.map(mode => ({
  mode,
  name: String(fixtures[mode].game.name || fixtures[mode].game.title || mode),
  category: mode.startsWith("practice_") ? "محاسبات و منطق" : "کدنویسی و الگوریتم",
  description: String(fixtures[mode].game.prompt || "چالش کوتاه برای تمرین."),
}));
const languages = [
  { code: "js", name: "JavaScript" }, { code: "py", name: "Python" }, { code: "cpp", name: "C++" },
];
const levels = [{ value: 1, name: "آسان" }, { value: 2, name: "متوسط" }, { value: 3, name: "سخت" }];

const json = (res, data, status = 200) => {
  res.writeHead(status, { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" });
  res.end(JSON.stringify(data));
};
const readBody = request => new Promise(resolve => {
  let raw = "";
  request.setEncoding("utf8");
  request.on("data", chunk => { raw += chunk; });
  request.on("end", () => { try { resolve(raw ? JSON.parse(raw) : {}); } catch { resolve({}); } });
  request.on("error", () => resolve({}));
});
const contentType = file => {
  const extension = path.extname(file).toLowerCase();
  return ({ ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
    ".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml",
    ".woff2": "font/woff2", ".woff": "font/woff" })[extension] || "application/octet-stream";
};
const server = createServer(async (request, response) => {
  const url = new URL(request.url || "/", "http://127.0.0.1");
  const pathname = url.pathname;
  if (pathname === "/favicon.ico") { response.writeHead(204); response.end(); return; }
  if (pathname === "/" || pathname === "/play-the-game.html") {
    response.writeHead(200, { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" });
    response.end(html); return;
  }
  if (pathname.startsWith("/assets/") || pathname.startsWith("/fonts/")) {
    const assetPath = pathname.startsWith("/fonts/") ? `/assets/fonts/${pathname.slice("/fonts/".length)}` : pathname;
    const file = path.resolve(repo, `.${assetPath}`);
    if (!file.startsWith(`${repo}${path.sep}`) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
      notFound.push(pathname);
      response.writeHead(404); response.end(); return;
    }
    response.writeHead(200, { "Content-Type": contentType(file), "Cache-Control": "public, max-age=60" });
    fs.createReadStream(file).pipe(response); return;
  }
  if (pathname.startsWith("/api/")) {
    const body = request.method === "POST" ? await readBody(request) : {};
    apiCalls.push({ method: request.method || "GET", path: pathname });
    if (request.method === "GET" && pathname === "/api/site") return json(response, {
      ok: true, site_title: "PLAY THE GAME", site_subtitle: "انجمن علمی علوم کامپیوتر دانشگاه ملایر",
      registration_open: true, majors: ["مهندسی کامپیوتر", "علوم کامپیوتر", "مهندسی برق", "سایر رشته‌ها"],
    });
    if (request.method === "GET" && pathname === "/api/me") return json(response, {
      ok: true, player_id: player.player_id, name: player.name, username: player.username,
      student_id: player.student_id, major: player.major,
    });
    if (request.method === "GET" && pathname === "/api/profile") return json(response, { ...player });
    if (request.method === "GET" && pathname === "/api/active") return json(response, {
      ok: true, stage: 4, title: "مرحلهٔ آزمایشی", mode: "predict", mode_name: "حدس خروجی",
      games_names: ["حدس خروجی", "مسیر گمشده", "ماشین حالت"], lang: "js", level: 2,
      time: 60, shields: 2, state: "open", open: true, starts_in: 0, now: Math.floor(Date.now() / 1000),
    });
    if (request.method === "GET" && pathname === "/api/my-stage") return json(response, {
      ok: true, games_total: 3, games_played: 0, next_index: 1, score: 0, played: false, progress: [], next_mode: "predict",
    });
    if (request.method === "GET" && pathname === "/api/scores") return json(response, scores);
    if (request.method === "GET" && pathname === "/api/free-play/games") return json(response, { ok: true, games, languages, levels });
    if (request.method === "GET" && (pathname === "/api/current-round" || pathname === "/api/free-play/resume")) {
      return json(response, { ok: true, active: false });
    }
    if (request.method === "POST" && pathname === "/api/free-play/start") {
      const mode = String(body.mode || "");
      const game = fixtures[mode]?.game;
      if (!game) return json(response, { ok: false, error: `Missing game fixture for ${mode}` }, 404);
      return json(response, { ok: true, practice: true, mode, lang: body.lang || "js", level: body.level || 2,
        practice_token: `qa-mobile-audit:${mode}`, games_total: 1, game_name: game.name, mode_name: game.name,
        title: game.title, game: structuredClone(game) });
    }
    if (request.method === "POST" && pathname === "/api/free-play/round-start") {
      const token = String(body.practice_token || "");
      const mode = token.split(":").at(-1);
      const game = fixtures[mode]?.game;
      if (!game) return json(response, { ok: false, error: `Missing game fixture for ${mode}` }, 404);
      return json(response, { ok: true, active: true, practice: true, started: true, game: structuredClone(game),
        fixed: 0, score_preview: 0, mistakes: 0, shields_left: 0, seconds_left: 0, ui_state: {}, solved: false, expired: false });
    }
    if (request.method === "POST" && pathname === "/api/free-play/progress") return json(response, {
      ok: true, active: true, full: true, correct_units: 1, response_units: 1, total_units: 1,
      mistakes: 0, score_preview: 100, mistake_penalty: 0, remaining: 0, shields_left: 0,
    });
    if (request.method === "POST" && pathname === "/api/free-play/finish") return json(response, {
      ok: true, practice: true, win: true, outcome: "win", score: 100,
      correct_lines: 1, total_lines: 1, mistakes: 0, time_left: 0,
      explanation: "پاسخ درست ثبت شد؛ مسیر و پاسخ با موفقیت کامل شدند.", server_trusted: true,
    });
    if (request.method === "POST" && (pathname === "/api/free-play/state" || pathname === "/api/free-play/abandon")) {
      return json(response, { ok: true, active: true });
    }
    if (request.method === "GET" && pathname === "/api/majors") return json(response, { ok: true, majors: ["مهندسی کامپیوتر", "علوم کامپیوتر", "مهندسی برق", "سایر رشته‌ها"] });
    return json(response, { ok: true, active: false, rows: [], total: 0, stats: {} });
  }
  response.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" }); response.end("Not found");
});
await new Promise((resolve, reject) => { server.once("error", reject); server.listen(0, "127.0.0.1", resolve); });
const origin = `http://127.0.0.1:${server.address().port}`;
const browser = await chromium.launch({
  executablePath: await chromiumBinary.executablePath(), headless: true,
  args: ["--no-sandbox", "--disable-gpu"],
});

async function makePage(theme, signedIn = false) {
  const viewport = { width: 390, height: 844 };
  const context = await browser.newContext({
    viewport, screen: viewport, deviceScaleFactor: 1, isMobile: true, hasTouch: true, locale: "fa-IR",
  });
  await context.addInitScript(({ themeId, loggedIn, account }) => {
    localStorage.setItem("ptg.theme", themeId);
    localStorage.setItem("ptg.appearance", themeId === "midnight-mascot" ? "dark" : "light");
    if (loggedIn) {
      sessionStorage.setItem("ptg.player", account.player_token);
      sessionStorage.setItem("ptg.name", account.name);
      sessionStorage.setItem("ptg.un", account.username);
      sessionStorage.setItem("ptg.sid", account.student_id);
      sessionStorage.setItem("ptg.major", account.major);
    }
  }, { themeId: theme, loggedIn: signedIn, account: player });
  const page = await context.newPage();
  page.setDefaultTimeout(12000);
  page.on("pageerror", error => pageErrors.push(`${theme}/${signedIn ? "member" : "auth"}: ${error.message}`));
  page.on("response", response => {
    if (response.status() >= 400) badResponses.push(`${theme}/${response.status()} ${response.url()}`);
  });
  page.on("requestfailed", request => {
    const errorText = request.failure()?.errorText || "request failed";
    if (errorText !== "net::ERR_ABORTED") requestErrors.push(`${theme}/${request.url()}: ${errorText}`);
  });
  page.on("console", message => {
    if (message.type() === "error") pageErrors.push(`${theme}/${signedIn ? "member" : "auth"}: ${message.text()}`);
  });
  const response = await page.goto(origin, { waitUntil: "domcontentloaded" });
  assert(response?.status() === 200, `${theme}/${signedIn ? "member" : "auth"}: HTML load failed`);
  await page.waitForFunction(() => innerWidth === 390 && screen.width === 390 && navigator.maxTouchPoints > 0, null, { timeout: 7000 });
  await page.waitForFunction(expected => document.documentElement.dataset.ptgTheme === expected
    && document.documentElement.dataset.ptgAppearance === (expected === "midnight-mascot" ? "dark" : "light"), theme, { timeout: 10000 });
  await page.evaluate(async () => { if (document.fonts?.ready) await document.fonts.ready; });
  return { context, page };
}

async function auditDom(page, label) {
  return page.evaluate(label => {
    const rect = element => {
      const r = element.getBoundingClientRect();
      return { x: r.x, y: r.y, left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height };
    };
    const intersects = r => !!r && r.right > 0 && r.bottom > 0 && r.left < innerWidth && r.top < innerHeight;
    const activeModal = [...document.querySelectorAll("dialog[open]")]
      .filter(dialog => dialog.matches(":modal")).at(-1) || null;
    const activeOverlay = [...document.querySelectorAll(".overlay.on")].at(-1) || null;
    const activeLayer = activeModal || activeOverlay;
    const clippedBox = (box, element) => {
      const visible = { left: Math.max(0, box.left), right: Math.min(innerWidth, box.right),
        top: Math.max(0, box.top), bottom: Math.min(innerHeight, box.bottom) };
      for (let parent = element?.parentElement; parent && parent !== document.body; parent = parent.parentElement) {
        const style = getComputedStyle(parent), bounds = parent.getBoundingClientRect();
        if (["hidden", "clip", "auto", "scroll"].includes(style.overflowX)) {
          visible.left = Math.max(visible.left, bounds.left);
          visible.right = Math.min(visible.right, bounds.right);
        }
        if (["hidden", "clip", "auto", "scroll"].includes(style.overflowY)) {
          visible.top = Math.max(visible.top, bounds.top);
          visible.bottom = Math.min(visible.bottom, bounds.bottom);
        }
      }
      return visible;
    };
    const hiddenByClosedDetails = element => {
      for (let details = element?.parentElement?.closest("details:not([open])"); details;
        details = details.parentElement?.closest("details:not([open])")) {
        const summary = details.querySelector(":scope > summary");
        if (!summary?.contains(element)) return true;
      }
      return false;
    };
    const onScreen = element => {
      if (!element || !element.isConnected || (activeLayer && !activeLayer.contains(element)) || hiddenByClosedDetails(element)) return false;
      for (let node = element; node && node.nodeType === 1; node = node.parentElement) {
        const style = getComputedStyle(node);
        if (node.hidden || style.display === "none" || style.visibility === "hidden" || Number(style.opacity || 1) < .02) return false;
        if (node.matches("dialog") && !node.open) return false;
      }
      const r = rect(element), visible = clippedBox(r, element);
      return r.width > .5 && r.height > .5 && visible.right - visible.left > .5 && visible.bottom - visible.top > .5;
    };
    const selectorFor = element => element.id ? `#${element.id}`
      : `${element.tagName.toLowerCase()}${typeof element.className === "string" && element.className.trim()
        ? `.${element.className.trim().split(/\s+/).slice(0, 2).join(".")}` : ""}`;
    const controlSelector = 'button,a[href],input:not([type="hidden"]):not([type="file"]),select,textarea,summary,[role="button"],[role="option"],.pf-upload-btn';
    const controls = [...document.querySelectorAll(controlSelector)].filter(onScreen).map(element => {
      const style = getComputedStyle(element);
      const b = rect(element), visibleBox = clippedBox(b, element);
      const isCheck = element.matches('input[type="checkbox"],input[type="radio"]');
      const target = isCheck ? (element.closest("label") || element.parentElement) : element;
      const targetBox = target ? rect(target) : b;
      const clippedBy = [];
      for (let parent = element.parentElement; parent && parent !== document.body; parent = parent.parentElement) {
        const s = getComputedStyle(parent), p = rect(parent);
        const xClips = ["hidden", "clip"].includes(s.overflowX) && (b.left < p.left - 1 || b.right > p.right + 1);
        const yClips = ["hidden", "clip"].includes(s.overflowY) && (b.top < p.top - 1 || b.bottom > p.bottom + 1);
        if (xClips || yClips) clippedBy.push(selectorFor(parent));
      }
      return {
        _element: element,
        selector: selectorFor(element), tag: element.tagName.toLowerCase(),
        text: String(element.innerText || element.value || element.getAttribute("aria-label") || "").replace(/\s+/g, " ").slice(0, 80),
        box: b, visibleBox, targetBox, fontSize: Number.parseFloat(style.fontSize), direction: style.direction,
        disabled: !!element.disabled, clippedBy,
      };
    });
    const actionable = controls.filter(item => item.selector !== "#ptg-free-play-mode-list");
    const smallTargets = actionable.filter(item => item.targetBox.width < 40 || item.targetBox.height < 40);
    const controlOverlaps = [];
    for (let i = 0; i < actionable.length; i++) for (let j = i + 1; j < actionable.length; j++) {
      const a = actionable[i]._element, b = actionable[j]._element;
      if (a.contains(b) || b.contains(a)) continue;
      const passwordWrapper = a.closest(".ptg-password-control");
      if (passwordWrapper && passwordWrapper === b.closest(".ptg-password-control")) continue;
      const ar = actionable[i].visibleBox, br = actionable[j].visibleBox;
      const iw = Math.min(ar.right, br.right) - Math.max(ar.left, br.left);
      const ih = Math.min(ar.bottom, br.bottom) - Math.max(ar.top, br.top);
      if (iw > 3 && ih > 3) controlOverlaps.push({ a: actionable[i].selector, b: actionable[j].selector, overlap: [Math.round(iw), Math.round(ih)] });
    }
    const serializedControls = controls.map(({ _element, ...control }) => control);
    const textNodes = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode, parent = node.parentElement;
      const text = String(node.nodeValue || "").replace(/\s+/g, " ").trim();
      if (!text || !parent || parent.closest("svg,[aria-hidden=" + "'true'" + "],script,style,noscript,[hidden]")) continue;
      if (!onScreen(parent)) continue;
      const range = document.createRange(); range.selectNodeContents(node);
      const style = getComputedStyle(parent);
      for (const item of [...range.getClientRects()]) {
        const visibleText = clippedBox(item, parent);
        if (item.width <= .5 || item.height <= .5 || visibleText.right - visibleText.left <= .5
          || visibleText.bottom - visibleText.top <= .5) continue;
        textNodes.push({
          owner: selectorFor(parent), parent, text: text.slice(0, 72),
          box: { left: visibleText.left, right: visibleText.right, top: visibleText.top, bottom: visibleText.bottom,
            width: visibleText.right - visibleText.left, height: visibleText.bottom - visibleText.top },
          fontSize: Number.parseFloat(style.fontSize), direction: style.direction, align: style.textAlign,
        });
      }
    }
    const textOverlaps = [];
    for (let i = 0; i < textNodes.length; i++) for (let j = i + 1; j < textNodes.length; j++) {
      const a = textNodes[i], b = textNodes[j];
      if (a.parent === b.parent || a.parent.contains(b.parent) || b.parent.contains(a.parent)) continue;
      const iw = Math.min(a.box.right, b.box.right) - Math.max(a.box.left, b.box.left);
      const ih = Math.min(a.box.bottom, b.box.bottom) - Math.max(a.box.top, b.box.top);
      if (iw > 2 && ih > 2) textOverlaps.push({ a: `${a.owner}: ${a.text}`, b: `${b.owner}: ${b.text}`, overlap: [Math.round(iw), Math.round(ih)] });
    }
    const textClips = [];
    for (const item of textNodes) {
      for (let parent = item.parent.parentElement; parent && parent !== document.body; parent = parent.parentElement) {
        const s = getComputedStyle(parent);
        if (!(new Set(["hidden", "clip"])).has(s.overflowX) && !(new Set(["hidden", "clip"])).has(s.overflowY)) continue;
        const b = rect(parent), r = item.box;
        if ((s.textOverflow === "ellipsis" || parent.matches(".rank-player-name")) && s.whiteSpace === "nowrap") continue;
        if ((s.overflowX === "hidden" || s.overflowX === "clip") && (r.left < b.left - 1 || r.right > b.right + 1)
          || (s.overflowY === "hidden" || s.overflowY === "clip") && (r.top < b.top - 1 || r.bottom > b.bottom + 1)) {
          textClips.push({ selector: selectorFor(parent), text: item.text, box: item.box, parent: b });
        }
      }
    }
    const scrollables = [...document.querySelectorAll("body *")].filter(element => {
      if (!onScreen(element)) return false;
      const s = getComputedStyle(element);
      return element.clientHeight > 0 && element.scrollHeight > element.clientHeight + 4 && ["auto", "scroll", "overlay"].includes(s.overflowY);
    }).map(element => {
      const s = getComputedStyle(element), p = getComputedStyle(element, "::-webkit-scrollbar");
      const b = rect(element);
      return { selector: selectorFor(element), box: b, scrollTop: element.scrollTop,
        scrollHeight: element.scrollHeight, clientHeight: element.clientHeight, overflowY: s.overflowY,
        scrollbarWidth: s.scrollbarWidth, webkitScrollbarDisplay: p.display, webkitScrollbarWidth: p.width,
        scrollbarHidden: s.scrollbarWidth === "none" || p.display === "none" || Number.parseFloat(p.width) === 0 };
    });
    const smallPersianText = textNodes.filter(item => item.fontSize < 12 && /[\u0600-\u06ff]/.test(item.text))
      .map(({ owner, text, fontSize, direction }) => ({ owner, text, fontSize, direction })).slice(0, 80);
    const images = [...document.querySelectorAll("img[data-ptg-artwork]")].filter(onScreen).map(image => ({
      artwork: image.dataset.ptgArtwork, src: image.getAttribute("src"), complete: image.complete,
      naturalWidth: image.naturalWidth, naturalHeight: image.naturalHeight,
      box: rect(image), objectFit: getComputedStyle(image).objectFit,
      direction: getComputedStyle(image.parentElement || image).direction,
    }));
    const htmlStyle = getComputedStyle(document.documentElement), bodyStyle = getComputedStyle(document.body);
    return {
      label, activeSurface:activeLayer?.id || "",
      viewport: { innerWidth, innerHeight, screenWidth: screen.width, screenHeight: screen.height,
        touchPoints: navigator.maxTouchPoints, coarsePointer: matchMedia("(pointer: coarse)").matches,
        devicePixelRatio, theme: document.documentElement.dataset.ptgTheme,
        appearance: document.documentElement.dataset.ptgAppearance },
      direction: { html: htmlStyle.direction, body: bodyStyle.direction, htmlDir: document.documentElement.dir },
      page: { documentWidth: document.documentElement.scrollWidth, bodyWidth: document.body.scrollWidth,
        clientWidth: document.documentElement.clientWidth, documentHeight: document.documentElement.scrollHeight,
        bodyHeight: document.body.scrollHeight,
        horizontalOverflow: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) > innerWidth + 1 },
      controls: serializedControls,
      smallTargets: smallTargets.map(({ _element, ...item }) => item),
      clippedControls: serializedControls.filter(item => item.clippedBy.length), controlOverlaps,
      textOverlaps: textOverlaps.slice(0, 40), textClips: textClips.slice(0, 40), smallPersianText,
      scrollables, visibleArtwork: images,
      code: [...document.querySelectorAll("pre,code,.q-code,.q-line")].filter(onScreen).map(element => ({
        selector: selectorFor(element), text: (element.innerText || element.textContent || "").trim().slice(0, 140),
        direction: getComputedStyle(element).direction, align: getComputedStyle(element).textAlign, box: rect(element),
      })),
    };
  }, label);
}
function verifyDom(theme, screen, metrics) {
  const issues = [];
  const viewport = metrics.viewport;
  if (viewport.innerWidth !== 390 || viewport.innerHeight !== 844 || viewport.screenWidth !== 390 || viewport.screenHeight !== 844
    || viewport.touchPoints < 1 || !viewport.coarsePointer || viewport.devicePixelRatio !== 1) {
    issues.push({ message: "not genuine 390×844 mobile touch emulation", detail: viewport });
  }
  if (viewport.theme !== theme || viewport.appearance !== (theme === "midnight-mascot" ? "dark" : "light")) {
    issues.push({ message: "theme/appearance did not match the requested pass", detail: viewport });
  }
  if (metrics.page.horizontalOverflow) issues.push({ message: "horizontal page overflow", detail: metrics.page });
  if (metrics.direction.html !== "rtl" || metrics.direction.body !== "rtl" || metrics.direction.htmlDir !== "rtl") {
    issues.push({ message: "Persian document direction is not RTL", detail: metrics.direction });
  }
  if (metrics.smallTargets.length) issues.push({ message: "visible tap target smaller than 40px", detail: metrics.smallTargets });
  if (metrics.clippedControls.length) issues.push({ message: "visible control clipped by an overflow-hidden ancestor", detail: metrics.clippedControls });
  if (metrics.controlOverlaps.length) issues.push({ message: "visible controls overlap", detail: metrics.controlOverlaps });
  if (metrics.textOverlaps.length) issues.push({ message: "visible text boxes overlap", detail: metrics.textOverlaps });
  if (metrics.textClips.length) issues.push({ message: "visible Persian/Latin text clipped by a non-scroll container", detail: metrics.textClips });
  const visibleScrollbars = metrics.scrollables.filter(item => !item.scrollbarHidden);
  if (visibleScrollbars.length) issues.push({ message: "scrollable content exposes a scrollbar", detail: visibleScrollbars });
  const failedArtwork = metrics.visibleArtwork.filter(item => !item.complete || item.naturalWidth < 1 || item.naturalHeight < 1);
  if (failedArtwork.length) issues.push({ message: "visible registered artwork did not load", detail: failedArtwork });
  const brokenCode = metrics.code.filter(item => item.direction !== "ltr" || item.align !== "left");
  if (brokenCode.length) issues.push({ message: "code is not readable LTR/left-aligned", detail: brokenCode });
  return issues;
}
async function screenshot(page, theme, screen) {
  const file = path.join(out, theme, `${screen}.png`);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  await page.screenshot({ path: file, type: "png", fullPage: false, animations: "disabled" });
  return path.relative(repo, file);
}
async function capture(page, theme, screen, extra = {}) {
  await page.waitForTimeout(80);
  const metrics = await auditDom(page, `${theme}/${screen}`);
  const issues = verifyDom(theme, screen, metrics);
  const image = await screenshot(page, theme, screen);
  const result = { theme, screen, status: issues.length ? "FAIL" : "PASS", screenshot: image,
    viewport: metrics.viewport, issues, metrics, ...extra };
  results.push(result);
  addIssues(theme, screen, issues);
  console.log(`${result.status} ${theme}/${screen}${issues.length ? ` · ${issues.length} issue(s)` : ""}`);
  return result;
}
async function withinViewport(page, selector) {
  return page.locator(selector).first().evaluate(element => {
    const r = element.getBoundingClientRect();
    const closedDetails = element.parentElement?.closest("details:not([open])");
    const hiddenByClosedDetails = !!closedDetails && !closedDetails.querySelector(":scope > summary")?.contains(element);
    const visible = !hiddenByClosedDetails && getComputedStyle(element).display !== "none" && getComputedStyle(element).visibility !== "hidden"
      && !element.closest("[hidden]") && r.width > .5 && r.height > .5
      && r.left >= -1 && r.right <= innerWidth + 1 && r.top >= -1 && r.bottom <= innerHeight + 1;
    let hit = false, hitTest = null;
    if (visible) {
      const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
      hit = !!top && (top === element || element.contains(top) || top.contains(element));
      hitTest = top && { tag:top.tagName.toLowerCase(), id:top.id || "",
        className:typeof top.className === "string" ? top.className : "" };
    }
    return { visible, hit, hitTest, disabled:!!element.disabled,
      box: { x: r.x, y: r.y, width: r.width, height: r.height, left: r.left, right: r.right, top: r.top, bottom: r.bottom } };
  });
}
async function dispatchSwipe(context, page, selector, direction = "up", distance = 300) {
  const element = page.locator(selector).first();
  if (!(await element.count())) return { selector, present: false, moved: false };
  const before = await element.evaluate(el => ({ scrollTop: el.scrollTop, scrollHeight: el.scrollHeight,
    clientHeight: el.clientHeight, overflowY: getComputedStyle(el).overflowY }));
  if (before.scrollHeight <= before.clientHeight + 4) return { selector, ...before, scrollable: false, moved: false };
  const box = await element.boundingBox();
  if (!box || box.width < 12 || box.height < 24) return { selector, ...before, scrollable: true, moved: false, error: "no touchable scroll area" };
  const session = await context.newCDPSession(page);
  const x = Math.round(box.x + box.width - Math.min(5, box.width / 4));
  const startY = direction === "up" ? box.y + box.height * .78 : box.y + box.height * .25;
  const endY = direction === "up" ? Math.max(box.y + 5, startY - distance) : Math.min(box.y + box.height - 5, startY + distance);
  try {
    await session.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y: Math.round(startY) }] });
    for (let step = 1; step <= 5; step++) {
      await page.waitForTimeout(28);
      await session.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x, y: Math.round(startY + (endY - startY) * step / 5) }] });
    }
    await session.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
    await page.waitForTimeout(260);
  } catch (error) {
    return { selector, ...before, scrollable: true, moved: false, error: error.message };
  } finally { await session.detach().catch(() => {}); }
  const after = await element.evaluate(el => el.scrollTop);
  return { selector, ...before, after, scrollable: true, moved: direction === "up" ? after > before.scrollTop + 1 : after < before.scrollTop - 1 };
}
async function reachWithTouch(context, page, screen, containerSelector, targetSelector, { maxSwipes = 20, distance = 90 } = {}) {
  const steps = [];
  let state = await withinViewport(page, targetSelector);
  let count = 0;
  while (!state.visible && count < maxSwipes) {
    const swipe = await dispatchSwipe(context, page, containerSelector, "up", distance);
    steps.push(swipe);
    count++;
    if (!swipe.moved) break;
    state = await withinViewport(page, targetSelector);
  }
  state = await withinViewport(page, targetSelector);
  const item = { target: targetSelector, visible: state.visible, hit: state.hit, hitTest:state.hitTest, box: state.box, swipes: steps };
  if (!state.visible) pushFailure(page._auditTheme || "unknown", screen, `touch scroll could not reach ${targetSelector}`, item);
  else if (!state.hit) pushFailure(page._auditTheme || "unknown", screen, `center of ${targetSelector} is obstructed/not hit-testable`, item);
  return item;
}
async function touchScrollToBottom(context, page, theme, screen, containerSelector, { maxSwipes = 12, distance = 300, afterSwipe } = {}) {
  const trace = [];
  for (let index = 0; index < maxSwipes; index++) {
    const swipe = await dispatchSwipe(context, page, containerSelector, "up", distance);
    trace.push(swipe);
    if (swipe.moved && afterSwipe) await afterSwipe({ swipe, index });
    if (!swipe.moved) break;
  }
  const atBottom = await page.locator(containerSelector).evaluate(element => ({
    scrollTop: element.scrollTop, scrollHeight: element.scrollHeight, clientHeight: element.clientHeight,
    atBottom: element.scrollTop + element.clientHeight >= element.scrollHeight - 3,
    overflowY: getComputedStyle(element).overflowY,
  }));
  const result = { trace, ...atBottom };
  const scrollable = atBottom.scrollHeight > atBottom.clientHeight + 4;
  if (scrollable && !atBottom.atBottom) pushFailure(theme, screen, `touch swipes did not reach the bottom of ${containerSelector}`, result);
  return result;
}
async function ensureVisibleImages(page, selector) {
  await page.waitForFunction(sel => {
    const modal = [...document.querySelectorAll("dialog[open]")].filter(dialog => dialog.matches(":modal")).at(-1) || null;
    const overlay = [...document.querySelectorAll(".overlay.on")].at(-1) || null;
    const layer = modal || overlay;
    const visibleImages = [...document.querySelectorAll(sel)].filter(image => {
      if (layer && !layer.contains(image)) return false;
      const r = image.getBoundingClientRect(), s = getComputedStyle(image);
      if (r.width <= 0 || r.height <= 0 || s.display === "none" || s.visibility === "hidden") return false;
      const clip = { left: Math.max(0, r.left), right: Math.min(innerWidth, r.right),
        top: Math.max(0, r.top), bottom: Math.min(innerHeight, r.bottom) };
      for (let parent = image.parentElement; parent && parent !== document.body; parent = parent.parentElement) {
        const style = getComputedStyle(parent), bounds = parent.getBoundingClientRect();
        if (["hidden", "clip", "auto", "scroll"].includes(style.overflowX)) {
          clip.left = Math.max(clip.left, bounds.left); clip.right = Math.min(clip.right, bounds.right);
        }
        if (["hidden", "clip", "auto", "scroll"].includes(style.overflowY)) {
          clip.top = Math.max(clip.top, bounds.top); clip.bottom = Math.min(clip.bottom, bounds.bottom);
        }
      }
      return clip.right - clip.left > .5 && clip.bottom - clip.top > .5;
    });
    return visibleImages.every(image => image.complete && image.naturalWidth > 0);
  }, selector, { timeout: 8000 });
}
async function recordReachability(context, page, theme, screen, container, selectors) {
  const checks = [];
  for (const selector of selectors) checks.push(await reachWithTouch(context, page, screen, container, selector));
  const result = { theme, screen, checks, allReachable: checks.every(item => item.visible && item.hit) };
  if (!result.allReachable) pushFailure(theme, screen, "one or more fields/actions were not touch-reachable", result);
  return result;
}
async function saveMediaChecks(theme, screen, check, detail) {
  if (!check) return;
  pushFailure(theme, screen, check, detail);
}
function modeLineCount(game) {
  const d = game.data || {};
  return Math.max(1, d.items?.length || d.operations?.length || d.nodes?.length || d.references?.length || d.bits?.length || d.input?.length || 1);
}
async function startPractice(page, mode) {
  const game = gameFor(mode);
  const payload = {
    ok: true, active: true, practice: true, practice_token: `qa-mobile-audit:${mode}`,
    mode, mode_name: game.name || game.title || mode, game_index: 1, games_total: 1,
    lang: mode.startsWith("practice_") ? "math" : "js", level: game.level || 2,
    line_count: modeLineCount(game), seconds: 0, shields: 0, shields_applicable: false, started: false,
    game, progress: { fixed: 0, mistakes: 0, score_preview: 0 }, ui_state: {},
  };
  const didOpen = await page.evaluate(value => window.PTGQuizClient.startPractice(value), payload);
  assert(didOpen, `${mode}: practice-ready dialog did not open`);
  await page.waitForFunction(() => document.querySelector("#ov-ready")?.classList.contains("on"), null, { timeout: 8000 });
  await page.locator("#btn-go").tap();
  await page.waitForFunction(() => {
    const root = document.querySelector("#ptg-quiz");
    return root && !root.hidden && getComputedStyle(root).display !== "none" && root.querySelector(".q-stage")?.children.length > 0;
  }, null, { timeout: 12000 });
  await page.waitForFunction(expected => document.querySelector("#ptg-quiz .q-title")?.textContent.includes(expected),
    String(game.title || game.name || ""), { timeout: 8000 });
  await page.waitForTimeout(150);
}
async function resetPractice(page) {
  await page.evaluate(() => {
    window.PTGQuizClient?.clearRoundDisplay();
    window.show?.("scr-setup");
    const setup = document.querySelector("#scr-setup");
    if (setup) setup.scrollTop = 0;
  });
  await page.waitForTimeout(100);
}

async function auditAuth(theme) {
  const apiCallStart = apiCalls.length;
  const { context, page } = await makePage(theme, false);
  page._auditTheme = theme;
  try {
    await page.waitForSelector("#ov-login #pane-login", { timeout: 12000 });
    await page.locator("#in-user").fill("qa.mobile");
    await page.locator("#in-pass").fill("MobileAudit9!");
    await page.waitForFunction(() => document.querySelector('#pane-login button[type="submit"]')?.disabled === false);
    await page.locator("#ov-login").evaluate(element => { element.scrollTop = 0; });
    const login = await capture(page, theme, "login");
    const loginReach = await recordReachability(context, page, theme, "login", "#ov-login", [
      "#in-user", "#in-pass", "#pane-login button[type=submit]",
    ]);
    login.touchReachability = loginReach;
    await touchScrollToBottom(context, page, theme, "login", "#ov-login", { maxSwipes: 5, distance: 240 });
    const loginBottom = await capture(page, theme, "login-bottom");
    loginBottom.touchReachability = loginReach;

    await page.locator("#ov-login").evaluate(element => { element.scrollTop = 0; });
    await page.locator("#tab-signup").tap();
    await page.waitForFunction(() => getComputedStyle(document.querySelector("#pane-signup")).display !== "none");
    await page.locator("#ov-login").evaluate(element => { element.scrollTop = 0; });
    const step1 = await capture(page, theme, "signup-step-1");
    for (const [selector, value] of [["#su-first", "آزمایشی"], ["#su-last", "نمونه"], ["#su-user", "mobile.audit"]]) {
      await page.locator(selector).fill(value);
    }
    await page.locator("#ov-login").evaluate(element => { element.scrollTop = 0; });
    step1.touchReachability = await recordReachability(context, page, theme, "signup-step-1", "#ov-login", [
      "#su-first", "#su-last", "#su-user", "#signup-continue",
    ]);
    await page.locator("#signup-continue").tap();
    await page.waitForFunction(() => !document.querySelector("#signup-step-details")?.hidden);
    const step2Top = await capture(page, theme, "signup-step-2");
    for (const [selector, value] of [["#su-sid", "40123456"], ["#su-phone", "09123456789"], ["#su-pass", "MobileAudit9!"]]) {
      await page.locator(selector).fill(value);
    }
    await page.locator("#su-major").selectOption({ label: "سایر رشته‌ها" });
    await page.locator("#su-other-major").fill("رایانش");
    await page.locator("#ov-login").evaluate(element => { element.scrollTop = 0; });
    step2Top.touchReachability = await recordReachability(context, page, theme, "signup-step-2", "#ov-login", [
      "#su-sid", "#su-phone", "#su-major", "#su-other-major", "#su-pass", "#signup-back", "#signup-submit",
    ]);
    const step2Bottom = await capture(page, theme, "signup-step-2-bottom");
    step2Bottom.touchReachability = step2Top.touchReachability;
    const authPosts = apiCalls.slice(apiCallStart).filter(call => call.method !== "GET");
    if (authPosts.length) pushFailure(theme, "auth", "auth audit unexpectedly made API writes", authPosts);
    return { context, page, authPosts };
  } catch (error) {
    pushFailure(theme, "auth-runner", error.message, error.stack);
    throw error;
  } finally {
    await context.close();
  }
}

async function auditLobbyAndPicker(theme) {
  const { context, page } = await makePage(theme, true);
  page._auditTheme = theme;
  try {
    await page.waitForSelector("#scr-setup.lobby-active > .lobby-nav:not([hidden])", { timeout: 15000 });
    await page.waitForFunction(() => document.querySelector("#today-card")?.getAttribute("aria-busy") === "false", null, { timeout: 15000 });
    const lobby = await capture(page, theme, "lobby");
    const lobbyState = await page.evaluate(() => {
      const selectors = ["#today-card", ".practice-preview", ".learning-coming-soon", ".lobby-brand", ".lobby-brand-mark > .ptg-robot-header", ".lobby-mascot > .ptg-robot-lobby"];
      const boxes = Object.fromEntries(selectors.map(selector => {
        const element = document.querySelector(selector);
        if (!element) return [selector, null];
        const r = element.getBoundingClientRect();
        const s = getComputedStyle(element);
        return [selector, { x: r.x, y: r.y, width: r.width, height: r.height, right: r.right, bottom: r.bottom,
          visible: s.display !== "none" && s.visibility !== "hidden" && r.width > 0 && r.height > 0,
          objectFit: s.objectFit, direction: s.direction }];
      }));
      const images = [...document.querySelectorAll("#scr-setup.lobby-active .practice-category-art .ptg-image-artwork")].map(image => ({
        id: image.dataset.ptgArtwork, width: image.getBoundingClientRect().width, height: image.getBoundingClientRect().height,
        src: image.getAttribute("src"), complete: image.complete, naturalWidth: image.naturalWidth, naturalHeight: image.naturalHeight,
        fit: getComputedStyle(image).objectFit,
      }));
      const nav = document.querySelector("#scr-setup > .lobby-nav")?.getBoundingClientRect();
      const main = document.querySelector("#scr-setup > .lobby-main")?.getBoundingClientRect();
      return { boxes, images, cardCount: document.querySelectorAll("#scr-setup.lobby-active #today-card, #scr-setup.lobby-active .practice-preview, #scr-setup.lobby-active .learning-coming-soon").length,
        nav: nav && { top: nav.top, bottom: nav.bottom, height: nav.height }, main: main && { top: main.top, bottom: main.bottom },
        footerVisible: !!document.querySelector("#scr-setup > .ptg-site-footer") };
    });
    lobby.structure = lobbyState;
    if (lobbyState.cardCount !== 3) pushFailure(theme, "lobby", "expected the contest, free-play and learning cards", lobbyState);
    if (!lobbyState.boxes[".lobby-brand-mark > .ptg-robot-header"]?.visible
      || !lobbyState.boxes[".lobby-mascot > .ptg-robot-lobby"]?.visible) pushFailure(theme, "lobby", "header/card mascot is missing or has no mobile box", lobbyState.boxes);
    if (lobbyState.images.length !== 2 || lobbyState.images.some(image => !image.src
      || Math.abs(image.width - image.height) > 1 || image.fit !== "cover")) {
      pushFailure(theme, "lobby", "the two visible game-category illustrations are missing, stretched or not square-cropped", lobbyState.images);
    }
    const footerScroll = await touchScrollToBottom(context, page, theme, "lobby", "#scr-setup", {
      maxSwipes: 12, distance: 320,
      afterSwipe: () => ensureVisibleImages(page, "#scr-setup.lobby-active .practice-category-art .ptg-image-artwork"),
    });
    const loadedCategoryArt = await page.locator("#scr-setup.lobby-active .practice-category-art .ptg-image-artwork").evaluateAll(images => images.map(image => ({
      id:image.dataset.ptgArtwork,src:image.getAttribute("src"),complete:image.complete,naturalWidth:image.naturalWidth,
      naturalHeight:image.naturalHeight,width:image.getBoundingClientRect().width,height:image.getBoundingClientRect().height,
      fit:getComputedStyle(image).objectFit,
    })));
    if (loadedCategoryArt.length !== 2 || loadedCategoryArt.some(image => !image.complete || image.naturalWidth < 1
      || Math.abs(image.width - image.height) > 1 || image.fit !== "cover")) {
      pushFailure(theme, "lobby", "one or more category-art images failed to load or crop square after touch traversal", loadedCategoryArt);
    }
    lobby.categoryArtworkAfterTouch = loadedCategoryArt;
    lobby.footerTouchScroll = footerScroll;
    const footer = await capture(page, theme, "lobby-footer");
    footer.footerTouchScroll = footerScroll;
    const footerReach = await withinViewport(page, "#scr-setup > .ptg-site-footer");
    if (!footerReach.visible) pushFailure(theme, "lobby-footer", "site footer cannot be reached with touch scrolling", footerReach);
    const bottomCheck = await page.evaluate(() => {
      const nav = document.querySelector("#scr-setup > .lobby-nav")?.getBoundingClientRect();
      const footer = document.querySelector("#scr-setup > .ptg-site-footer")?.getBoundingClientRect();
      const card = document.querySelector("#scr-setup > .lobby-main")?.getBoundingClientRect();
      return { nav: nav && { top: nav.top, bottom: nav.bottom }, footer: footer && { top: footer.top, bottom: footer.bottom },
        main: card && { top: card.top, bottom: card.bottom },
        navCoversMain: !!nav && !!card && Math.min(nav.bottom, card.bottom) - Math.max(nav.top, card.top) > 2,
        footerCoversMain: !!footer && !!card && Math.min(footer.bottom, card.bottom) - Math.max(footer.top, card.top) > 2 };
    });
    if (bottomCheck.navCoversMain || bottomCheck.footerCoversMain) pushFailure(theme, "lobby-footer", "header/footer obstructs lobby content while scrolled", bottomCheck);

    await page.locator("#scr-setup").evaluate(element => { element.scrollTop = 0; });
    await page.locator("#btn-open-free-play").tap();
    await page.waitForFunction(() => document.querySelector("#ptg-free-play-dialog")?.open === true, null, { timeout: 8000 });
    await page.waitForFunction(() => {
      const dialog = document.querySelector("#ptg-free-play-dialog");
      return dialog?._ptgGames?.length === 24 && !document.querySelector("#ptg-free-play-mode-trigger")?.disabled;
    }, null, { timeout: 15000 });
    await page.locator("#ptg-free-play-mode-trigger").tap();
    await page.waitForFunction(() => document.querySelector("#ptg-free-play-mode-panel")?.hidden === false, null, { timeout: 5000 });
    const pickerRows = await page.evaluate(() => {
      const list = document.querySelector("#ptg-free-play-mode-list");
      const listBox = list.getBoundingClientRect();
      const rows = [...list.querySelectorAll("[role=option]")].map(row => {
        const image = row.querySelector("img.ptg-free-play-game-artwork");
        const artBox = image?.getBoundingClientRect();
        const shellBox = image?.parentElement?.getBoundingClientRect();
        const name = row.querySelector(".ptg-free-play-choice-name");
        return { mode: row.dataset.mode, name: name?.textContent.trim(), direction: name ? getComputedStyle(name).direction : "",
          row: (() => { const r = row.getBoundingClientRect(); return { left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height }; })(),
          icon: image ? { key:image.dataset.ptgArtwork, complete:image.complete,naturalWidth:image.naturalWidth,naturalHeight:image.naturalHeight,
            width:artBox.width,height:artBox.height,fit:getComputedStyle(image).objectFit,
            shellWidth:shellBox.width,shellHeight:shellBox.height,src:image.getAttribute("src") } : null };
      });
      const dialog = document.querySelector("#ptg-free-play-dialog").getBoundingClientRect();
      return { rows, count: rows.length, list: { top:listBox.top,bottom:listBox.bottom,left:listBox.left,right:listBox.right,width:listBox.width,height:listBox.height,
        scrollHeight:list.scrollHeight,clientHeight:list.clientHeight,scrollTop:list.scrollTop,overflowY:getComputedStyle(list).overflowY,
        scrollbarWidth:getComputedStyle(list).scrollbarWidth }, dialog:{left:dialog.left,right:dialog.right,top:dialog.top,bottom:dialog.bottom,width:dialog.width,height:dialog.height} };
    });
    if (pickerRows.count !== 24) pushFailure(theme, "free-play-picker", "picker does not render all 24 game options", { count: pickerRows.count });
    const pickerRowFailures = pickerRows.rows.filter(row => !row.icon || row.icon.key !== row.mode || !row.icon.src
      || Math.abs(row.icon.width - row.icon.height) > 1 || Math.abs(row.icon.shellWidth - row.icon.shellHeight) > 1
      || row.icon.fit !== "cover" || row.direction !== "rtl" || row.row.height < 40);
    if (pickerRowFailures.length) {
      pushFailure(theme, "free-play-picker", "one or more of the 24 game icon shells/RTL labels are missing, stretched or undersized", pickerRowFailures);
    }
    if (pickerRows.dialog.left < -1 || pickerRows.dialog.right > 391 || pickerRows.dialog.top < -1 || pickerRows.dialog.bottom > 845) {
      pushFailure(theme, "free-play-picker", "picker dialog escapes the 390×844 viewport", pickerRows.dialog);
    }
    await ensureVisibleImages(page, "#ptg-free-play-mode-list img");
    const pickerTop = await capture(page, theme, "free-play-picker-top", { pickerRows: pickerRows.count });
    const visibleModes = new Set();
    const artworkSeen = new Map();
    const sampleVisiblePickerOptions = async () => {
      await ensureVisibleImages(page, "#ptg-free-play-mode-list img");
      const visibleRows = await page.locator("#ptg-free-play-mode-list [role=option]").evaluateAll(rows => {
        const list = document.querySelector("#ptg-free-play-mode-list").getBoundingClientRect();
        return rows.filter(row => {
          const r = row.getBoundingClientRect();
          return r.bottom > list.top + 1 && r.top < list.bottom - 1 && r.right > list.left + 1 && r.left < list.right - 1;
        }).map(row => {
          const image = row.querySelector("img.ptg-free-play-game-artwork"), box = image?.getBoundingClientRect();
          const name = row.querySelector(".ptg-free-play-choice-name");
          return { mode:row.dataset.mode, name:name?.textContent.trim(),direction:name ? getComputedStyle(name).direction : "",
            rowHeight:row.getBoundingClientRect().height,
            icon:image && { key:image.dataset.ptgArtwork,src:image.getAttribute("src"),complete:image.complete,
              naturalWidth:image.naturalWidth,naturalHeight:image.naturalHeight,width:box.width,height:box.height,fit:getComputedStyle(image).objectFit } };
        });
      });
      for (const item of visibleRows) {
        visibleModes.add(item.mode);
        if (item.icon) artworkSeen.set(item.mode, item.icon);
      }
      return visibleRows;
    };
    await sampleVisiblePickerOptions();
    const pickerScrollTrace = [];
    for (let i = 0; i < 3; i++) {
      const swipe = await dispatchSwipe(context, page, "#ptg-free-play-mode-list", "up", 90);
      pickerScrollTrace.push(swipe);
      if (!swipe.moved) break;
      const modesNow = await sampleVisiblePickerOptions();
      if (i === 1) await capture(page, theme, "free-play-picker-middle", { visibleOptionCount: modesNow.length });
    }
    const pickerMiddle = await capture(page, theme, "free-play-picker-scrolled", { touchScroll: pickerScrollTrace });
    const pickerBottomScroll = await touchScrollToBottom(context, page, theme, "free-play-picker", "#ptg-free-play-mode-list", {
      maxSwipes: 24, distance: 90, afterSwipe: () => sampleVisiblePickerOptions(),
    });
    await sampleVisiblePickerOptions();
    const pickerImageCoverage = [...artworkSeen.entries()].map(([mode, icon]) => ({ mode, ...icon })).sort((a,b) => a.mode.localeCompare(b.mode));
    const pickerBottom = await capture(page, theme, "free-play-picker-bottom", {
      touchScroll: pickerBottomScroll, fullyVisibleModes: [...visibleModes].sort(), artworkCoverageCount: pickerImageCoverage.length,
    });
    if (!pickerBottomScroll.atBottom) pushFailure(theme, "free-play-picker", "24-game icon list did not reach its final row through touch scrolling", pickerBottomScroll);
    if (visibleModes.size !== 24) pushFailure(theme, "free-play-picker", "touch scrolling did not expose every option at least once", { count: visibleModes.size, modes: [...visibleModes].sort() });
    if (pickerImageCoverage.length !== 24 || pickerImageCoverage.some(image => image.key !== image.mode
      || !image.complete || image.naturalWidth < 1 || image.naturalHeight < 1
      || Math.abs(image.width - image.height) > 1 || image.fit !== "cover")) {
      pushFailure(theme, "free-play-picker", "not all 24 game icons loaded with intact square crops during touch scrolling", pickerImageCoverage);
    }
    pickerBottom.pickerImageCoverage = pickerImageCoverage;
    const dialogActions = await recordReachability(context, page, theme, "free-play-picker", "#ptg-free-play-dialog", [
      "#ptg-free-play-start", "#ptg-free-play-cancel",
    ]);
    pickerTop.touchReachability = dialogActions;
    pickerMiddle.touchReachability = dialogActions;
    pickerBottom.touchReachability = dialogActions;
    await page.locator("#ptg-free-play-cancel").tap();
    await page.waitForFunction(() => document.querySelector("#ptg-free-play-dialog")?.open === false, null, { timeout: 5000 });
    return { context, page };
  } catch (error) {
    pushFailure(theme, "lobby-picker-runner", error.message, error.stack);
    throw error;
  } finally {
    await context.close();
  }
}

async function auditProfile(theme) {
  const { context, page } = await makePage(theme, true);
  page._auditTheme = theme;
  try {
    await page.waitForSelector("#scr-setup.lobby-active > .lobby-nav:not([hidden])", { timeout: 15000 });
    await page.waitForFunction(() => document.querySelector("#today-card")?.getAttribute("aria-busy") === "false", null, { timeout: 15000 });
    await page.locator("#btn-profile").tap();
    await page.waitForSelector("#ov-profile .pf-sheet", { timeout: 10000 });
    await page.waitForFunction(() => document.querySelector("#ov-profile .pf-sheet")?.getAttribute("aria-busy") === "false", null, { timeout: 15000 });
    const profileMeta = await page.evaluate(() => ({
      statCount: document.querySelectorAll("#pf-stats .pf-stat").length,
      badgeSection: !!document.querySelector("#ov-profile #pf-badges"),
      recordSection: !!document.querySelector("#ov-profile #pf-practice-record-list"),
      avatarOptionCount: document.querySelectorAll("#ov-profile #pf-avrow .pf-av-opt").length,
      avatarColumns: getComputedStyle(document.querySelector("#ov-profile #pf-avrow")).gridTemplateColumns,
      practiceRows: document.querySelectorAll("#ov-profile #pf-practice-record-list .pf-practice-record").length,
      badges: document.querySelectorAll("#ov-profile #pf-badges .pf-badge").length,
    }));
    if (profileMeta.statCount !== 5 || profileMeta.avatarOptionCount !== 21 || profileMeta.practiceRows !== 9 || profileMeta.badges !== 3) {
      pushFailure(theme, "profile", "profile fixture did not populate the expected responsive content", profileMeta);
    }
    const editDetails = page.locator("#pf-edit");
    if (!(await editDetails.evaluate(element => element.open))) await editDetails.locator("summary").tap();
    await page.locator("#scr-setup").evaluate(element => { element.scrollTop = 0; });
    const fieldSelectors = ["#pf-first", "#pf-last", "#pf-student-id", "#pf-phone", "#pf-major", "#pf-bio", "#pf-avatar-upload-trigger", "#pf-save"];
    const profileFieldReach = await recordReachability(context, page, theme, "profile-avatar-gallery", "#scr-setup", fieldSelectors);
    await page.locator("#scr-setup").evaluate(element => { element.scrollTop = 0; });
    const galleryReach = await reachWithTouch(context, page, "profile-avatar-gallery", "#scr-setup", "#pf-avrow");
    const avatarAudit = await page.evaluate(() => {
      const row = document.querySelector("#pf-avrow");
      const box = row.getBoundingClientRect();
      const options = [...row.querySelectorAll(".pf-av-opt")].map(option => {
        const art = option.querySelector(":scope > .ptg-avatar-art");
        const r = option.getBoundingClientRect(), a = art?.getBoundingClientRect();
        const svg = art?.querySelector("svg.ptg-avatar-illustration");
        const sr = svg?.getBoundingClientRect();
        const viewBox = String(svg?.getAttribute("viewBox") || "").trim().split(/\s+/).map(Number);
        const viewBoxRatio = viewBox.length === 4 && viewBox[2] > 0 && viewBox[3] > 0 ? viewBox[2] / viewBox[3] : null;
        return { option: { width:r.width,height:r.height,left:r.left,right:r.right,top:r.top,bottom:r.bottom },
          art: art && { width:a.width,height:a.height,radius:getComputedStyle(art).borderRadius,
            monogram:art.classList.contains("is-monogram") },
          svg: svg && { width:sr.width,height:sr.height,viewBox:svg.getAttribute("viewBox"),viewBoxRatio,
            preserveAspectRatio:svg.getAttribute("preserveAspectRatio") } };
      });
      return { box:{left:box.left,right:box.right,top:box.top,bottom:box.bottom,width:box.width,height:box.height,
        scrollHeight:row.scrollHeight,clientHeight:row.clientHeight,scrollTop:row.scrollTop,overflowY:getComputedStyle(row).overflowY,
        scrollbarWidth:getComputedStyle(row).scrollbarWidth}, options,
        columns:getComputedStyle(row).gridTemplateColumns.split(/\s+/).length };
    });
    const gallery = await capture(page, theme, "profile-avatar-gallery", { avatarAudit, galleryReach, fieldReachability: profileFieldReach });
    if (avatarAudit.options.length !== 21 || avatarAudit.options.some(item => !item.art || item.option.width < 40 || item.option.height < 40
      || Math.abs(item.art.width - item.art.height) > 1 || item.art.radius !== "50%"
      || item.svg && (Math.abs(item.svg.width - item.svg.height) > 1 || Math.abs(item.svg.viewBoxRatio - 1) > .01))) {
      pushFailure(theme, "profile-avatar-gallery", "avatar choices are missing, distorted, non-circular or below the 40px tap target", avatarAudit.options);
    }
    if (avatarAudit.box.width > 0 && avatarAudit.box.scrollHeight > avatarAudit.box.clientHeight + 4) {
      const swipe = await dispatchSwipe(context, page, "#pf-avrow", "up", 220);
      const after = await page.locator("#pf-avrow").evaluate(element => element.scrollTop);
      gallery.avatarTouchScroll = { swipe, after };
      if (!swipe.moved || after <= 0) pushFailure(theme, "profile-avatar-gallery", "avatar gallery does not move under a touch scroll", { swipe, after });
      await capture(page, theme, "profile-avatar-gallery-bottom", { avatarScrollTop: after });
    }

    await page.locator("#scr-setup").evaluate(element => { element.scrollTop = 0; });
    const passwords = await page.locator("#ov-profile details").evaluateAll(elements => elements.map(element => ({
      summary: element.querySelector(":scope > summary")?.textContent.trim(), open: element.open,
    })));
    const passwordSection = page.locator("#ov-profile details").filter({ has: page.locator("#pf-cur") });
    if (await passwordSection.count()) {
      if (!(await passwordSection.evaluate(element => element.open))) await passwordSection.locator("summary").tap();
      await page.locator("#scr-setup").evaluate(element => { element.scrollTop = 0; });
      const passwordReach = await recordReachability(context, page, theme, "profile-password-fields", "#scr-setup", [
        "#pf-cur", "#pf-new", "#pf-new-confirm", "#pf-pw-save",
      ]);
      await capture(page, theme, "profile-password-fields", { passwordReachability: passwordReach, detailsBefore: passwords });
    }

    await page.locator("#scr-setup").evaluate(element => { element.scrollTop = 0; });
    const badgeDetails = page.locator("#pf-badges").locator("xpath=ancestor::details[1]");
    if (!(await badgeDetails.evaluate(element => element.open))) await badgeDetails.locator("summary").tap();
    await page.locator("#scr-setup").evaluate(element => { element.scrollTop = 0; });
    const badgesTopReach = await reachWithTouch(context, page, "profile-badges", "#scr-setup", "#pf-badges .pf-badge");
    await ensureVisibleImages(page, "#pf-badges img");
    const badgeAudit = await page.evaluate(() => {
      const cards = [...document.querySelectorAll("#pf-badges .pf-badge")].map(card => {
        const r = card.getBoundingClientRect();
        const gameIcon = card.querySelector(".pf-b-ico img.ptg-profile-game-artwork");
        const game = gameIcon?.getBoundingClientRect();
        const medals = [...card.querySelectorAll(".pf-medal")].map(medal => {
          const box = medal.getBoundingClientRect(), icon = medal.querySelector("img.ptg-achievement-artwork");
          const ir = icon?.getBoundingClientRect();
          return { text: medal.textContent.trim(), direction:getComputedStyle(medal).direction,
            fontSize:parseFloat(getComputedStyle(medal).fontSize), box:{left:box.left,right:box.right,top:box.top,bottom:box.bottom,width:box.width,height:box.height},
            scrollWidth:medal.scrollWidth,clientWidth:medal.clientWidth,
            icon:icon && { key:icon.dataset.ptgArtwork,width:ir.width,height:ir.height,complete:icon.complete,naturalWidth:icon.naturalWidth,naturalHeight:icon.naturalHeight,fit:getComputedStyle(icon).objectFit } };
        });
        return { name:card.querySelector(".pf-b-nm")?.textContent.trim(), nameFont:parseFloat(getComputedStyle(card.querySelector(".pf-b-nm")).fontSize),
          scoreText:card.querySelector(".pf-b-sc")?.textContent.trim(), scoreFont:parseFloat(getComputedStyle(card.querySelector(".pf-b-sc")).fontSize),
          box:{left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height,scrollHeight:card.scrollHeight,clientHeight:card.clientHeight},
          gameIcon:gameIcon && {key:gameIcon.dataset.ptgArtwork,width:game.width,height:game.height,complete:gameIcon.complete,
            naturalWidth:gameIcon.naturalWidth,naturalHeight:gameIcon.naturalHeight,fit:getComputedStyle(gameIcon).objectFit}, medals };
      });
      return { count:cards.length,cards };
    });
    await ensureVisibleImages(page, "#pf-badges img");
    const badgeState = await capture(page, theme, "profile-badges", { badgeAudit, badgesTopReach });
    if (badgeAudit.count !== 3 || badgeAudit.cards.some(card => !card.gameIcon || !card.gameIcon.key
      || Math.abs(card.gameIcon.width - card.gameIcon.height) > 1 || card.gameIcon.fit !== "cover"
      || !card.medals.length || card.medals.some(medal => medal.direction !== "rtl"
        || !medal.icon || !medal.icon.key || Math.abs(medal.icon.width - medal.icon.height) > 1
        || medal.icon.fit !== "cover" || medal.scrollWidth > medal.clientWidth + 1)
      || card.box.scrollHeight > card.box.clientHeight + 1)) {
      pushFailure(theme, "profile-badges", "badge/game/medallion art or RTL badge text is clipped or distorted", badgeAudit);
    }
    if (badgeAudit.cards.some(card => card.nameFont < 12 || card.scoreFont < 12 || card.medals.some(medal => medal.fontSize < 12))) {
      pushFailure(theme, "profile-badges", "mobile badge/medallion copy is smaller than 12px", badgeAudit.cards.map(card => ({
        name:card.name,nameFont:card.nameFont,scoreText:card.scoreText,scoreFont:card.scoreFont,
        medals:card.medals.map(medal=>({text:medal.text,fontSize:medal.fontSize})),
      })));
    }
    const lastBadge = await reachWithTouch(context, page, "profile-badges-bottom", "#scr-setup", "#pf-badges .pf-badge:last-child");
    const badgeBottomTouch = await touchScrollToBottom(context, page, theme, "profile-badges", "#scr-setup", {
      maxSwipes: 12, distance: 260, afterSwipe: () => ensureVisibleImages(page, "#pf-badges img"),
    });
    badgeState.touchScroll = badgeBottomTouch;
    const badgeImageCoverage = await page.locator("#pf-badges img").evaluateAll(images => images.map(image => ({
      key:image.dataset.ptgArtwork,src:image.getAttribute("src"),complete:image.complete,naturalWidth:image.naturalWidth,naturalHeight:image.naturalHeight,
      width:image.getBoundingClientRect().width,height:image.getBoundingClientRect().height,fit:getComputedStyle(image).objectFit,
    })));
    const badgeImageModes = badgeImageCoverage.map(image => image.key);
    if (badgeImageCoverage.length !== 11 || badgeImageCoverage.some(image => !image.complete || image.naturalWidth < 1
      || image.naturalHeight < 1 || Math.abs(image.width - image.height) > 1 || image.fit !== "cover")) {
      pushFailure(theme, "profile-badges", "not all 11 profile game/achievement icons loaded with square crop", badgeImageCoverage);
    }
    badgeState.badgeImageCoverage = badgeImageCoverage;
    await capture(page, theme, "profile-badges-bottom", { touchScroll: badgeBottomTouch, lastBadge, badgeImageModes });

    await page.locator("#scr-setup").evaluate(element => { element.scrollTop = 0; });
    const recordsDetails = page.locator("#pf-practice-record-list").locator("xpath=ancestor::details[1]");
    if (!(await recordsDetails.evaluate(element => element.open))) await recordsDetails.locator("summary").tap();
    await page.locator("#scr-setup").evaluate(element => { element.scrollTop = 0; });
    const recordReach = await reachWithTouch(context, page, "profile-personal-records", "#scr-setup", "#pf-practice-record-list .pf-practice-record");
    await ensureVisibleImages(page, "#pf-practice-record-list img");
    const recordsAudit = await page.evaluate(() => {
      const rows = [...document.querySelectorAll("#pf-practice-record-list .pf-practice-record")].map(row => {
        const r = row.getBoundingClientRect();
        const image = row.querySelector("img.ptg-profile-game-artwork"), ir = image?.getBoundingClientRect();
        const copy = row.querySelector(".pf-record-copy"), cr = copy?.getBoundingClientRect();
        return { name:copy?.querySelector("b")?.textContent.trim(), copyText:copy?.innerText.trim(), direction:copy ? getComputedStyle(copy).direction : "",
          fontSize:copy ? parseFloat(getComputedStyle(copy).fontSize) : 0,
          nameFont:copy?.querySelector("b") ? parseFloat(getComputedStyle(copy.querySelector("b")).fontSize) : 0,
          detailFont:copy?.querySelector("span") ? parseFloat(getComputedStyle(copy.querySelector("span")).fontSize) : 0,
          box:{left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height,scrollHeight:row.scrollHeight,clientHeight:row.clientHeight},
          icon:image && { key:image.dataset.ptgArtwork,complete:image.complete,naturalWidth:image.naturalWidth,naturalHeight:image.naturalHeight,
            width:ir.width,height:ir.height,left:ir.left,right:ir.right,top:ir.top,bottom:ir.bottom,fit:getComputedStyle(image).objectFit },
          copyBox:cr && {left:cr.left,right:cr.right,top:cr.top,bottom:cr.bottom,width:cr.width,height:cr.height} };
      });
      return { count:rows.length, rows, list:{scrollHeight:document.querySelector("#pf-practice-record-list").scrollHeight,
        clientHeight:document.querySelector("#pf-practice-record-list").clientHeight,
        width:document.querySelector("#pf-practice-record-list").getBoundingClientRect().width} };
    });
    const recordState = await capture(page, theme, "profile-personal-records", { recordsAudit, recordReach });
    if (recordsAudit.count !== 9 || recordsAudit.rows.some(row => !row.icon || !row.icon.key
      || Math.abs(row.icon.width - row.icon.height) > 1 || row.icon.fit !== "cover" || row.direction !== "rtl"
      || row.box.scrollHeight > row.box.clientHeight + 1
      || row.copyBox && row.icon && Math.min(row.copyBox.right,row.icon.right)-Math.max(row.copyBox.left,row.icon.left) > 1
        && Math.min(row.copyBox.bottom,row.icon.bottom)-Math.max(row.copyBox.top,row.icon.top) > 1)) {
      pushFailure(theme, "profile-personal-records", "one or more new game icons/RTL record rows are missing, clipped or overlapping", recordsAudit.rows);
    }
    if (recordsAudit.rows.some(row => row.nameFont < 12 || row.detailFont < 12)) {
      pushFailure(theme, "profile-personal-records", "mobile personal-record title/detail copy is smaller than 12px", recordsAudit.rows.filter(row => row.nameFont < 12 || row.detailFont < 12)
        .map(row => ({name:row.name,nameFont:row.nameFont,detailFont:row.detailFont,copyText:row.copyText})));
    }
    const lastRecord = await reachWithTouch(context, page, "profile-personal-records-bottom", "#scr-setup", "#pf-practice-record-list .pf-practice-record:last-child");
    const recordsBottomTouch = await touchScrollToBottom(context, page, theme, "profile-personal-records", "#scr-setup", {
      maxSwipes: 14, distance: 260, afterSwipe: () => ensureVisibleImages(page, "#pf-practice-record-list img"),
    });
    recordState.touchScroll = recordsBottomTouch;
    const recordImageCoverage = await page.locator("#pf-practice-record-list img").evaluateAll(images => images.map(image => ({
      key:image.dataset.ptgArtwork,src:image.getAttribute("src"),complete:image.complete,naturalWidth:image.naturalWidth,naturalHeight:image.naturalHeight,
      width:image.getBoundingClientRect().width,height:image.getBoundingClientRect().height,fit:getComputedStyle(image).objectFit,
    })));
    if (recordImageCoverage.length !== 9 || recordImageCoverage.some(image => !expectedPracticeModes.includes(image.key)
      || !image.complete || image.naturalWidth < 1 || image.naturalHeight < 1
      || Math.abs(image.width - image.height) > 1 || image.fit !== "cover")) {
      pushFailure(theme, "profile-personal-records", "not all 9 personal-record game icons loaded with square crop", recordImageCoverage);
    }
    recordState.recordImageCoverage = recordImageCoverage;
    await capture(page, theme, "profile-personal-records-bottom", { touchScroll: recordsBottomTouch, lastRecord, recordImageCoverage });
    return { context, page };
  } catch (error) {
    pushFailure(theme, "profile-runner", error.message, error.stack);
    throw error;
  } finally {
    await context.close();
  }
}

async function auditLeaderboard(theme) {
  const { context, page } = await makePage(theme, true);
  page._auditTheme = theme;
  try {
    await page.waitForSelector("#scr-setup.lobby-active > .lobby-nav:not([hidden])", { timeout: 15000 });
    await page.waitForFunction(() => document.querySelector("#today-card")?.getAttribute("aria-busy") === "false", null, { timeout: 15000 });
    await page.locator("#btn-board-top").tap();
    await page.waitForSelector("#rankings .rank-card[aria-busy='false']", { timeout: 15000 });
    const board = await page.evaluate(() => {
      const podium = [...document.querySelectorAll("#rankings .rank-podium-card")].map(card => {
        const r = card.getBoundingClientRect();
        return { name:card.querySelector(".rank-podium-name")?.textContent.trim(),
          box:{left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height},
          avatar:card.querySelector(".rank-avatar")?.getBoundingClientRect().toJSON() || null,
          direction:getComputedStyle(card.querySelector(".rank-podium-name")).direction };
      });
      const rows = [...document.querySelectorAll("#rankings .rank-list .rank-player")].map(row => {
        const r = row.getBoundingClientRect(), name = row.querySelector(".rank-player-name"), nr = name.getBoundingClientRect();
        return { name:name.textContent.trim(), direction:getComputedStyle(name).direction,
          box:{left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height},
          nameBox:{left:nr.left,right:nr.right,top:nr.top,bottom:nr.bottom,width:nr.width,height:nr.height},
          score:row.querySelector(".rank-player-score")?.textContent.trim(),games:row.querySelector(".rank-player-games")?.textContent.trim() };
      });
      const card = document.querySelector("#rankings > .rank-card"), cr = card.getBoundingClientRect();
      return { podiumCount:podium.length,rowCount:rows.length,podium,rows,
        width:Math.max(document.documentElement.scrollWidth,document.body.scrollWidth),clientWidth:document.documentElement.clientWidth,
        card:{left:cr.left,right:cr.right,top:cr.top,bottom:cr.bottom,width:cr.width,height:cr.height},
        footer:document.querySelector("#scr-setup > .ptg-site-footer")?.getBoundingClientRect().toJSON() || null };
    });
    const leaderboard = await capture(page, theme, "leaderboard", { board });
    if (board.podiumCount !== 3 || board.rowCount !== 6 || board.podium.some(card => card.direction !== "rtl" || card.box.width <= 0)
      || board.rows.some(row => row.direction !== "rtl" || row.box.width <= 0 || row.nameBox.right > 391 || row.nameBox.left < -1)) {
      pushFailure(theme, "leaderboard", "leaderboard structure or RTL player rows are incomplete/clipped", board);
    }
    const bottom = await touchScrollToBottom(context, page, theme, "leaderboard", "#scr-setup", { maxSwipes: 12, distance: 310 });
    leaderboard.touchScroll = bottom;
    const last = await withinViewport(page, "#rankings .rank-list .rank-player:last-child");
    if (!last.visible) pushFailure(theme, "leaderboard", "last leaderboard row is not reachable by touch scroll", last);
    const footer = await withinViewport(page, "#scr-setup > .ptg-site-footer");
    if (!footer.visible) pushFailure(theme, "leaderboard", "leaderboard footer is not reachable by touch scroll", footer);
    await capture(page, theme, "leaderboard-bottom", { touchScroll:bottom,lastRow:last,footer });
    return { context, page };
  } catch (error) {
    pushFailure(theme, "leaderboard-runner", error.message, error.stack);
    throw error;
  } finally {
    await context.close();
  }
}

async function auditGamesAndResult(theme) {
  const { context, page } = await makePage(theme, true);
  page._auditTheme = theme;
  try {
    await page.waitForSelector("#scr-setup.lobby-active > .lobby-nav:not([hidden])", { timeout: 15000 });
    await page.waitForFunction(() => document.querySelector("#today-card")?.getAttribute("aria-busy") === "false", null, { timeout: 15000 });

    await startPractice(page, "predict");
    const mcq = await capture(page, theme, "mcq-hud-predict");
    const mcqState = await page.evaluate(() => {
      const root = document.querySelector("#ptg-quiz");
      const selectors = ["#hud-score", "#hud-progress", "#hud-clock", "#hud-shields", "#hud-level", "#hud-lang"];
      const hud = selectors.map(selector => {
        const element = document.querySelector(selector), r = element?.getBoundingClientRect();
        return { selector, visible:!!element && getComputedStyle(element).display !== "none" && r.width > 0 && r.height > 0,
          text:element?.textContent.trim(),box:r && {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height} };
      });
      const code = root.querySelector("pre.q-code,.q-code,pre");
      const codeStyle = code && getComputedStyle(code);
      const choices = [...root.querySelectorAll(".q-choice")].map(button => {
        const r = button.getBoundingClientRect();
        return { text:button.innerText.trim(),width:r.width,height:r.height,left:r.left,right:r.right,top:r.top,bottom:r.bottom,
          direction:getComputedStyle(button).direction };
      });
      const image = root.querySelector(".q-game-artwork");
      return { title:root.querySelector(".q-title")?.textContent.trim(),prompt:root.querySelector(".q-prompt")?.textContent.trim(),
        code:code && {text:code.innerText.trim(),direction:codeStyle.direction,align:codeStyle.textAlign,scrollWidth:code.scrollWidth,clientWidth:code.clientWidth},
        hud,choices,image:image && {key:image.dataset.ptgArtwork,complete:image.complete,naturalWidth:image.naturalWidth,naturalHeight:image.naturalHeight,
          width:image.getBoundingClientRect().width,height:image.getBoundingClientRect().height,fit:getComputedStyle(image).objectFit} };
    });
    mcq.mcqState = mcqState;
    const hudMissing = mcqState.hud.filter(item => !item.visible);
    if (hudMissing.length) pushFailure(theme, "mcq-hud-predict", "one or more HUD metrics are missing or obscured", hudMissing);
    if (!mcqState.code || mcqState.code.direction !== "ltr" || mcqState.code.align !== "left" || mcqState.code.scrollWidth > mcqState.code.clientWidth + 2) {
      pushFailure(theme, "mcq-hud-predict", "code is clipped or not LTR/left-aligned beside Persian copy", mcqState.code);
    }
    if (mcqState.choices.length !== 4 || mcqState.choices.some(choice => choice.height < 40 || choice.left < -1 || choice.right > 391)) {
      pushFailure(theme, "mcq-hud-predict", "MCQ options are undersized or outside the viewport", mcqState.choices);
    }
    if (!mcqState.image?.complete || mcqState.image.naturalWidth < 1 || Math.abs(mcqState.image.width - mcqState.image.height) > 1
      || mcqState.image.fit !== "cover") pushFailure(theme, "mcq-hud-predict", "game icon is not visible and square-cropped", mcqState.image);

    const correctChoiceId = gameFor("predict").data.choices[0].id;
    await page.locator(`#ptg-quiz .q-choice`).first().tap();
    await page.waitForSelector("#ov-win.on", { timeout: 15000 });
    await page.waitForTimeout(100);
    const win = await capture(page, theme, "win-result-dialog");
    const winState = await page.evaluate(() => {
      const dialog = document.querySelector("#ov-win"), r = dialog.getBoundingClientRect();
      const sheet = dialog.querySelector(".result-sheet"), sr = sheet.getBoundingClientRect();
      const buttons = ["#btn-next-vol", "#btn-to-board", "#btn-stop-contest-win"].map(selector => {
        const element = dialog.querySelector(selector), b = element?.getBoundingClientRect();
        return { selector, text:element?.textContent.trim(),visible:!!element && getComputedStyle(element).display !== "none"
          && !element.closest("[hidden]") && b.width > 0 && b.height > 0,
          box:b && {left:b.left,right:b.right,top:b.top,bottom:b.bottom,width:b.width,height:b.height} };
      });
      const text = [...dialog.querySelectorAll("h1,h2,p,button,.result-title,.result-subtitle")].filter(element => {
        const style = getComputedStyle(element), b = element.getBoundingClientRect();
        return style.display !== "none" && style.visibility !== "hidden" && b.width > 0 && b.height > 0;
      }).map(element => ({ text:element.innerText.trim(), direction:getComputedStyle(element).direction,
        fontSize:parseFloat(getComputedStyle(element).fontSize), box:(()=>{const b=element.getBoundingClientRect();return {left:b.left,right:b.right,top:b.top,bottom:b.bottom,width:b.width,height:b.height};})() }));
      return { open:dialog.classList.contains("on"), title:document.querySelector("#win-title")?.textContent.trim(),
        rect:{left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height},
        sheet:{left:sr.left,right:sr.right,top:sr.top,bottom:sr.bottom,width:sr.width,height:sr.height,scrollHeight:sheet.scrollHeight,clientHeight:sheet.clientHeight},
        buttons,text,outcome:dialog.dataset.outcome };
    });
    win.winState = winState;
    if (!winState.open || !winState.title?.includes("حدس خروجی") || winState.rect.left < -1 || winState.rect.right > 391
      || winState.rect.top < -1 || winState.rect.bottom > 845 || winState.sheet.scrollHeight > winState.sheet.clientHeight + 2
      || winState.buttons.some(button => !button.visible || button.box.height < 40 || button.box.left < -1 || button.box.right > 391)) {
      pushFailure(theme, "win-result-dialog", "win/result sheet or actions are clipped, missing or undersized", winState);
    }
    const winReach = await recordReachability(context, page, theme, "win-result-dialog", "#ov-win", [
      "#btn-next-vol", "#btn-to-board", "#btn-stop-contest-win",
    ]);
    win.touchReachability = winReach;

    await resetPractice(page);
    await startPractice(page, "graph");
    const graph = await capture(page, theme, "lost-path-graph");
    const graphState = await page.evaluate(() => {
      const root = document.querySelector("#ptg-quiz");
      const svg = root.querySelector("svg.q-graph-svg,svg.q-graph, .q-graph-svg");
      const nodes = [...root.querySelectorAll(".q-node,.q-graph-node,button")].filter(element => getComputedStyle(element).display !== "none" && element.getBoundingClientRect().width > 0).map(element => {
        const r = element.getBoundingClientRect(); return { text:element.innerText.trim(),left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height };
      });
      const scene = root.querySelector(".q-stage");
      const sr = scene?.getBoundingClientRect();
      const edgeCount = root.querySelectorAll(".q-edge-list .q-edge").length;
      return { title:root.querySelector(".q-title")?.textContent.trim(),prompt:root.querySelector(".q-prompt")?.textContent.trim(),
        hasGraph:edgeCount >= 5 && !!root.querySelector(".q-graph-node-grid"),edgeCount,nodeCount:nodes.length,nodes,
        scene:sr && {left:sr.left,right:sr.right,top:sr.top,bottom:sr.bottom,width:sr.width,height:sr.height} };
    });
    graph.graphState = graphState;
    if (!graphState.title?.includes("مسیر گمشده") || !graphState.hasGraph || graphState.nodeCount !== 6
      || graphState.edgeCount < 5 || graphState.nodes.some(node => node.left < -1 || node.right > 391 || node.width < 40 || node.height < 40)) {
      pushFailure(theme, "lost-path-graph", "مسیر گمشده graph edges/nodes are missing, clipped horizontally or undersized", graphState);
    }
    const graphScroll = await page.locator("#ptg-quiz").evaluate(element => ({ scrollHeight:element.scrollHeight,clientHeight:element.clientHeight,scrollTop:element.scrollTop,
      overflowY:getComputedStyle(element).overflowY }));
    if (graphScroll.scrollHeight > graphScroll.clientHeight + 4) {
      const lastGraphNode = await reachWithTouch(context, page, theme, "#ptg-quiz", "#ptg-quiz .q-graph-node-grid > .q-node:last-child");
      graph.lastGraphNode = lastGraphNode;
      if (!lastGraphNode.visible || !lastGraphNode.hit) pushFailure(theme, "lost-path-graph", "last graph node is not touch-reachable inside the game scroller", lastGraphNode);
      await capture(page, theme, "lost-path-graph-scroll-bottom", { graphScroll, lastGraphNode });
    }

    await resetPractice(page);
    await startPractice(page, "dfa");
    const dfa = await capture(page, theme, "state-machine-dfa");
    const dfaState = await page.evaluate(() => {
      const root = document.querySelector("#ptg-quiz");
      const nodes = [...root.querySelectorAll(".q-dfa-node-grid > .q-node")].map(button => {
        const r = button.getBoundingClientRect(); return { text:button.textContent.trim(),left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height,
          direction:getComputedStyle(button).direction };
      });
      const input = root.querySelector(".q-bit-row,.q-bits,.q-dfa-bits");
      const ir = input?.getBoundingClientRect();
      const state = root.querySelector(".q-pill");
      const sr = state?.getBoundingClientRect();
      return { title:root.querySelector(".q-title")?.textContent.trim(),prompt:root.querySelector(".q-prompt")?.textContent.trim(),
        inputText:input?.textContent.trim(),input:ir && {left:ir.left,right:ir.right,top:ir.top,bottom:ir.bottom,width:ir.width,height:ir.height},
        stateText:state?.textContent.trim(),state:sr && {left:sr.left,right:sr.right,top:sr.top,bottom:sr.bottom,width:sr.width,height:sr.height},
        nodes,count:nodes.length };
    });
    dfa.dfaState = dfaState;
    if (!dfaState.title?.includes("ماشین حالت") || dfaState.count < 2 || dfaState.nodes.some(node => node.left < -1 || node.right > 391 || node.width < 40 || node.height < 40)) {
      pushFailure(theme, "state-machine-dfa", "ماشین حالت nodes/input are missing, clipped or undersized", dfaState);
    }
    return { context, page };
  } catch (error) {
    pushFailure(theme, "game-runner", error.message, error.stack);
    throw error;
  } finally {
    await context.close();
  }
}

assert(expectedModes.length === 24, `Expected 24 game fixtures; received ${expectedModes.length}`);
assert(themes.length === 2 || process.env.MOBILE_AUDIT_THEMES, `Expected both themes by default; got ${themes.join(",")}`);
const allowedAreas = ["auth", "lobby", "profile", "leaderboard", "games"];
const areas = process.env.MOBILE_AUDIT_AREAS
  ? process.env.MOBILE_AUDIT_AREAS.split(",").filter(area => allowedAreas.includes(area))
  : allowedAreas;
assert(areas.length > 0, `Select at least one audit area from: ${allowedAreas.join(", ")}`);
const themeResults = [];
for (const theme of themes) {
  const before = results.length;
  try {
    if (areas.includes("auth")) await auditAuth(theme);
    if (areas.includes("lobby")) await auditLobbyAndPicker(theme);
    if (areas.includes("profile")) await auditProfile(theme);
    if (areas.includes("leaderboard")) await auditLeaderboard(theme);
    if (areas.includes("games")) await auditGamesAndResult(theme);
  } catch (error) {
    console.error(`Runner error for ${theme}: ${error.stack || error.message}`);
  }
  themeResults.push({ theme, stateCount: results.length - before,
    screens: results.slice(before).map(result => result.screen) });
}
await browser.close();
await new Promise(resolve => { server.close(resolve); server.closeAllConnections?.(); });
const report = {
  generatedAt: new Date().toISOString(),
  viewport: { width: 390, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 1, locale: "fa-IR" },
  themes: themeResults,
  areas,
  fixture: { gameCount: games.length, practiceRecordRows: expectedPracticeModes.length, earnedBadgeCards: Object.keys(badges).length,
    avatarChoicesExpected: 21 },
  apiCalls,
  pageErrors, requestErrors, badResponses, notFound,
  failures,
  results,
  summary: { status: failures.length || pageErrors.length || requestErrors.length || badResponses.length || notFound.length ? "FAIL" : "PASS",
    states: results.length, screenshots: results.filter(result => result.screenshot).length,
    failures: failures.length, pageErrors:pageErrors.length, requestErrors:requestErrors.length,
    badResponses:badResponses.length, notFound:notFound.length },
};
fs.writeFileSync(path.join(out, "summary.json"), JSON.stringify(report, null, 2));
console.log(JSON.stringify({ status: report.summary.status, viewport: report.viewport, themes: themeResults,
  states: report.summary.states, screenshots: report.summary.screenshots, failures: failures.length,
  failureDetails: failures.map(({ theme, screen, message }) => ({ theme, screen, message })),
  pageErrors, requestErrors, badResponses, notFound }, null, 2));
if (failures.length || pageErrors.length || requestErrors.length || badResponses.length || notFound.length) process.exitCode = 1;
