/* Shared pink mascot renderer and lightweight interactions for player + organizer pages. */
(() => {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const VALID_POSES = new Set(["neutral", "wave", "think", "present", "celebrate", "gamepad", "book", "profile"]);
  const VALID_PROPS = new Set(["none", "trophy", "gamepad", "book", "badge", "bulb", "medal", "heart", "star"]);
  const SECTION_PRESETS = [
    ["ptg-robot-result-win", "celebrate", "trophy", "results"],
    ["ptg-robot-result-lose", "think", "bulb", "results"],
    ["ptg-robot-free-play", "gamepad", "gamepad", "free-play"],
    ["ptg-robot-learning", "think", "book", "learning"],
    ["ptg-robot-empty-records", "think", "book", "profile-empty"],
    ["ptg-robot-empty-badges", "wave", "medal", "profile-empty"],
    ["ptg-robot-status", "think", "bulb", "status"],
    ["ptg-robot-board", "present", "trophy", "leaderboard"],
    ["ptg-robot-profile", "profile", "badge", "profile"],
    ["ptg-robot-lobby", "wave", "trophy", "lobby"],
    ["ptg-robot-header", "wave", "none", "brand"],
    ["ptg-robot-footer", "wave", "none", "brand"],
    ["ptg-robot-feedback", "wave", "heart", "feedback"],
    ["ptg-robot-dialog", "wave", "star", "dialog"],
    ["ptg-robot-access", "wave", "none", "auth"],
    ["ptg-robot-avatar", "wave", "none", "avatar"],
    ["ptg-admin-robot", "wave", "badge", "admin"],
    ["ptg-robot-boot", "think", "bulb", "boot"],
  ];
  let sequence = 0;
  let gazeFrame = 0;
  let pendingPoint = null;
  let blinkTimer = 0;
  let observer = null;
  let booted = false;

  const escapeAttribute = value => String(value ?? "").replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);
  const reducedMotion = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches === true;
  const classTokens = value => String(value || "").split(/\s+/).filter(token => /^[a-z0-9_-]+$/i.test(token));

  function presetFor(classes) {
    const joined = classes.join(" ");
    for (const [name, pose, prop, section] of SECTION_PRESETS) {
      if (joined.includes(name)) return { pose, prop, section };
    }
    return { pose: "neutral", prop: "none", section: "site" };
  }

  function mascotMarkup(id) {
    return `
      <defs>
        <linearGradient id="${id}-shell" x1="42" y1="34" x2="161" y2="152" gradientUnits="userSpaceOnUse">
          <stop offset="0" stop-color="var(--ptg-mascot-shell, #fff8fc)"/>
          <stop offset=".58" stop-color="var(--ptg-mascot-shell, #fff8fc)"/>
          <stop offset="1" stop-color="var(--ptg-mascot-shell-shade, #f8e5ef)"/>
        </linearGradient>
        <linearGradient id="${id}-pink" x1="69" y1="37" x2="136" y2="128" gradientUnits="userSpaceOnUse">
          <stop offset="0" stop-color="var(--ptg-mascot-pink-light, #ffc0d7)"/>
          <stop offset="1" stop-color="var(--ptg-mascot-pink, #ee8eb5)"/>
        </linearGradient>
        <linearGradient id="${id}-chest" x1="77" y1="148" x2="126" y2="179" gradientUnits="userSpaceOnUse">
          <stop offset="0" stop-color="var(--ptg-mascot-pink-light, #ffc0d7)"/>
          <stop offset="1" stop-color="var(--ptg-mascot-pink, #ee8eb5)"/>
        </linearGradient>
        <linearGradient id="${id}-visor" x1="59" y1="65" x2="146" y2="124" gradientUnits="userSpaceOnUse">
          <stop offset="0" stop-color="var(--ptg-mascot-screen-top, #37314c)"/>
          <stop offset="1" stop-color="var(--ptg-mascot-screen, #211e35)"/>
        </linearGradient>
        <linearGradient id="${id}-lilac" x1="31" y1="65" x2="170" y2="136" gradientUnits="userSpaceOnUse">
          <stop offset="0" stop-color="var(--ptg-mascot-lilac-light, #d8c8ef)"/>
          <stop offset="1" stop-color="var(--ptg-mascot-lilac, #a98bd6)"/>
        </linearGradient>
      </defs>
      <ellipse class="ptg-mascot-ground" cx="100" cy="207" rx="46" ry="7"/>
      <g class="ptg-mascot-back-limbs">
        <path class="ptg-mascot-leg" d="M79 169v18q0 8-9 9l-10 1q-7 1-7 7h36q6 0 6-6v-29Z"/>
        <path class="ptg-mascot-leg" d="M121 169v18q0 8 9 9l10 1q7 1 7 7h-36q-6 0-6-6v-29Z"/>
        <path class="ptg-mascot-arm-rest ptg-mascot-arm-left" d="M69 137q-12 2-20 13l-10 13q-5 7 2 12l3 2q7 4 13-2l16-17"/>
        <path class="ptg-mascot-arm-rest ptg-mascot-arm-right" d="M131 137q12 2 20 13l10 13q5 7-2 12l-3 2q-7 4-13-2l-16-17"/>
      </g>
      <path class="ptg-mascot-neck" d="M88 129h24v18q0 7-12 7t-12-7Z"/>
      <path class="ptg-mascot-body" fill="url(#${id}-shell)" d="M64 151q1-17 18-20h36q17 3 18 20l4 24q1 10-10 12-30 8-60 0-11-2-10-12Z"/>
      <path class="ptg-mascot-body-glint" d="M80 141q20-8 40 0"/>
      <path class="ptg-mascot-chest" fill="url(#${id}-chest)" d="M77 148q23-8 46 0l5 29q-28 11-56 0Z"/>
      <path class="ptg-mascot-pencil" d="m88 171 14-20 7 5-14 20-8 2Z"/>
      <path class="ptg-mascot-pencil-line" d="m102 151 7 5m-16 11 7 5m-10 4 3-5"/>
      <path class="ptg-mascot-chest-heart" d="M108 181s-4-2.6-4-5.4a2.5 2.5 0 0 1 4-1.9 2.5 2.5 0 0 1 4 1.9c0 2.8-4 5.4-4 5.4Z"/>
      <path class="ptg-mascot-antenna" d="M100 39V24"/>
      <path class="ptg-mascot-antenna-heart" d="M100 24c-4-3-13-9-13-15 0-7 9-9 13-3 4-6 13-4 13 3 0 6-9 12-13 15Z"/>
      <rect class="ptg-mascot-ear-cup" x="26" y="76" width="28" height="51" rx="14"/>
      <rect class="ptg-mascot-ear-cup" x="146" y="76" width="28" height="51" rx="14"/>
      <rect class="ptg-mascot-ear-inset" x="31" y="84" width="17" height="35" rx="8.5"/>
      <rect class="ptg-mascot-ear-inset" x="152" y="84" width="17" height="35" rx="8.5"/>
      <path class="ptg-mascot-ear-glint" d="M33 91q2-7 8-7m121 7q-2-7-8-7"/>
      <path class="ptg-mascot-shell" fill="url(#${id}-shell)" d="M100 35c-38 0-65 27-65 64v7c0 31 26 51 65 51s65-20 65-51v-7c0-37-27-64-65-64Z"/>
      <path class="ptg-mascot-band" fill="url(#${id}-pink)" d="M43 69q12-33 57-35 45 2 57 35l-7 8q-10-27-50-30-40 3-50 30Z"/>
      <path class="ptg-mascot-band-trim" d="M49 77q16-28 51-29 35 1 51 29"/>
      <path class="ptg-mascot-shell-glint" d="M60 57q16-12 40-12 23 0 39 12"/>
      <rect class="ptg-mascot-face" x="47" y="54" width="106" height="96" rx="43"/>
      <path class="ptg-mascot-face-glint" d="M62 69q10-8 23-8"/>
      <g class="ptg-mascot-eyes">
        <ellipse class="ptg-mascot-eye ptg-mascot-eye-left" cx="79" cy="98" rx="11" ry="15"/>
        <ellipse class="ptg-mascot-eye ptg-mascot-eye-right" cx="121" cy="98" rx="11" ry="15"/>
        <ellipse class="ptg-mascot-eye-glint" cx="75" cy="92" rx="3.1" ry="4"/>
        <ellipse class="ptg-mascot-eye-glint" cx="117" cy="92" rx="3.1" ry="4"/>
        <circle class="ptg-mascot-eye-glint-small" cx="84" cy="103" r="1.5"/>
        <circle class="ptg-mascot-eye-glint-small" cx="126" cy="103" r="1.5"/>
      </g>
      <g class="ptg-mascot-lids"><path d="M68 99q11 8 22 0m20 0q11 8 22 0"/></g>
      <circle class="ptg-mascot-cheek ptg-mascot-cheek-left" cx="63" cy="116" r="7"/>
      <circle class="ptg-mascot-cheek ptg-mascot-cheek-right" cx="137" cy="116" r="7"/>
      <path class="ptg-mascot-mouth ptg-mascot-mouth-neutral" d="M94 127q6 4 12 0"/>
      <path class="ptg-mascot-mouth ptg-mascot-mouth-happy" d="M89 123q11 16 22 0"/>
      <ellipse class="ptg-mascot-mouth ptg-mascot-mouth-surprised" cx="100" cy="127" rx="4.5" ry="6"/>
      <path class="ptg-mascot-mouth ptg-mascot-mouth-thinking" d="M96 128q5-3 10 0"/>
      <path class="ptg-mascot-mouth ptg-mascot-mouth-sad" d="M90 130q10-10 20 0"/>
      <g class="ptg-mascot-arms ptg-mascot-arm-wave">
        <path class="ptg-mascot-pose-arm" d="M130 148q14-8 19-24l2-23"/>
        <ellipse class="ptg-mascot-hand" cx="151" cy="94" rx="10" ry="9" transform="rotate(16 151 94)"/>
        <path class="ptg-mascot-fingers" d="m146 87-2-8m8 7 1-9m5 12 4-6"/>
      </g>
      <g class="ptg-mascot-arms ptg-mascot-arm-think">
        <path class="ptg-mascot-pose-arm" d="M130 148q14-8 15-24l-8-15"/>
        <ellipse class="ptg-mascot-hand" cx="134" cy="105" rx="10" ry="8" transform="rotate(-35 134 105)"/>
        <path class="ptg-mascot-fingers" d="m129 101-4-5m11 3-1-7"/>
      </g>
      <g class="ptg-mascot-arms ptg-mascot-arm-present">
        <path class="ptg-mascot-pose-arm" d="M70 148q-15-8-19-23l-1-9m80 32q15-8 19-23l1-9"/>
        <ellipse class="ptg-mascot-hand" cx="50" cy="112" rx="9" ry="8"/>
        <ellipse class="ptg-mascot-hand" cx="150" cy="112" rx="9" ry="8"/>
      </g>
      <g class="ptg-mascot-arms ptg-mascot-arm-celebrate">
        <path class="ptg-mascot-pose-arm" d="M70 148q-14-9-17-24L48 96m82 52q14-9 17-24l5-28"/>
        <ellipse class="ptg-mascot-hand" cx="47" cy="89" rx="10" ry="9"/>
        <ellipse class="ptg-mascot-hand" cx="153" cy="88" rx="10" ry="9"/>
        <path class="ptg-mascot-fingers" d="m41 82-2-8m9 6 1-9m6 10 4-7m87 8 2-8m7 7 4-7m-1 13 7-3"/>
      </g>
      <g class="ptg-mascot-arms ptg-mascot-arm-gamepad">
        <path class="ptg-mascot-pose-arm" d="M70 148q8 8 15 12m45-12q-8 8-15 12"/>
        <ellipse class="ptg-mascot-hand" cx="84" cy="159" rx="8" ry="7"/>
        <ellipse class="ptg-mascot-hand" cx="116" cy="159" rx="8" ry="7"/>
      </g>
      <g class="ptg-mascot-arms ptg-mascot-arm-book">
        <path class="ptg-mascot-pose-arm" d="M70 148q8 9 17 13m43-13q-8 9-17 13"/>
        <ellipse class="ptg-mascot-hand" cx="87" cy="161" rx="7" ry="6"/>
        <ellipse class="ptg-mascot-hand" cx="113" cy="161" rx="7" ry="6"/>
      </g>
      <g class="ptg-mascot-arms ptg-mascot-arm-profile">
        <path class="ptg-mascot-pose-arm" d="M70 148q8 9 17 13m43-13q9-7 17-12"/>
        <ellipse class="ptg-mascot-hand" cx="87" cy="161" rx="7" ry="6"/>
        <ellipse class="ptg-mascot-hand" cx="149" cy="136" rx="7" ry="6"/>
      </g>
      <g class="ptg-mascot-arms ptg-mascot-password-hands">
        <path class="ptg-mascot-pose-arm" d="M70 148q4-19 16-35m44 35q-4-19-16-35"/>
        <path class="ptg-mascot-cover-hand" d="M72 83q-2-8 5-12l4-2q5-2 8 3l5 8q3 6-3 10l-6 4q-8 4-12-4Zm56 0q2-8-5-12l-4-2q-5-2-8 3l-5 8q-3 6 3 10l6 4q8 4 12-4Z"/>
        <path class="ptg-mascot-cover-fingers" d="m77 76 9 14m38-14-9 14m-32-16 11 15m33-15-11 15"/>
      </g>
      <g class="ptg-mascot-prop ptg-mascot-prop-trophy">
        <path d="M138 41h27v21q0 15-13.5 15T138 62V41Z"/>
        <path class="ptg-mascot-prop-line" d="M138 47h-9v8q0 11 13 11m23-19h9v8q0 11-13 11m-9 10v9m-11 4h22m-18-4h14"/>
        <path class="ptg-mascot-prop-star" d="m151 47 2 5 5 .5-3.8 3.2 1.2 5-4.4-2.6-4.4 2.6 1.2-5-3.8-3.2 5-.5 2-5Z"/>
      </g>
      <g class="ptg-mascot-prop ptg-mascot-prop-gamepad">
        <path d="M78 150q2-6 8-6h28q6 0 8 6l4 15q1 5-4 7-3 1-6-2l-5-4H89l-5 4q-3 3-6 2-5-2-4-7l4-15Z"/>
        <path class="ptg-mascot-prop-line" d="M88 151v10m-5-5h10m23-4h.1m-5 10h.1"/>
      </g>
      <g class="ptg-mascot-prop ptg-mascot-prop-book">
        <path d="M79 145q11-5 21 2 10-7 21-2v27q-11-4-21 3-10-7-21-3v-27Z"/>
        <path class="ptg-mascot-prop-line" d="M100 147v28m-15-20q6-2 11 1m8-1q5-3 11-1m-19 9q-5-3-10-1m18 0q5-3 10-1"/>
      </g>
      <g class="ptg-mascot-prop ptg-mascot-prop-badge">
        <path d="M133 120h31q4 0 4 4v21q0 4-4 4h-31q-4 0-4-4v-21q0-4 4-4Z"/>
        <circle class="ptg-mascot-prop-light" cx="141" cy="135" r="6"/>
        <path class="ptg-mascot-prop-line" d="M151 131h11m-11 7h8"/>
        <path class="ptg-mascot-prop-ribbon" d="m138 140-2 8 5-2 4 2-2-8"/>
      </g>
      <g class="ptg-mascot-prop ptg-mascot-prop-bulb">
        <path d="M149 43a13 13 0 0 0-8 23q4 3 4 8h10q0-5 4-8a13 13 0 0 0-10-23Z"/>
        <path class="ptg-mascot-prop-line" d="M145 77h9m-8 5h7m-7-27 3 5 4-7"/>
      </g>
      <g class="ptg-mascot-prop ptg-mascot-prop-medal">
        <path class="ptg-mascot-prop-ribbon" d="m144 40 7 16 7-16"/>
        <circle cx="151" cy="64" r="12"/>
        <path class="ptg-mascot-prop-star" d="m151 56 2.4 5 5.4.8-3.9 3.8.9 5.4-4.8-2.5-4.8 2.5.9-5.4-3.9-3.8 5.4-.8 2.4-5Z"/>
      </g>
      <g class="ptg-mascot-prop ptg-mascot-prop-heart">
        <path d="M151 51c-8-9-20 2-9 12l9 8 9-8c11-10-1-21-9-12Z"/>
        <path class="ptg-mascot-prop-line" d="m145 59 4 4 8-9"/>
      </g>
      <g class="ptg-mascot-prop ptg-mascot-prop-star">
        <path d="m151 41 5 11 12 2-9 8 2 12-10-6-10 6 2-12-9-8 12-2 5-11Z"/>
        <circle class="ptg-mascot-prop-light" cx="151" cy="60" r="3"/>
      </g>
      <g class="ptg-mascot-sparkles">
        <path d="m31 48 3 7 7 3-7 3-3 7-3-7-7-3 7-3 3-7Zm139 66 2 5 5 2-5 2-2 5-2-5-5-2 5-2 2-5Z"/>
        <circle cx="31" cy="127" r="2.5"/><circle cx="170" cy="77" r="2"/>
      </g>
      <g class="ptg-mascot-confetti">
        <path d="m38 71 8 4-2 4-8-4Zm121 36 7-5 3 4-7 5Zm-122 43 7-2 2 5-7 2Z"/>
        <circle cx="29" cy="101" r="2"/><circle cx="174" cy="145" r="2.5"/>
      </g>`;
  }

  function PTGMascotSvg(className = "", options = {}) {
    const classes = ["ptg-robot-svg", ...classTokens(className).filter(token => token !== "ptg-robot-svg")];
    const preset = presetFor(classes);
    const pose = VALID_POSES.has(options.pose) ? options.pose : preset.pose;
    const prop = VALID_PROPS.has(options.prop) ? options.prop : preset.prop;
    const section = String(options.section || preset.section).replace(/[^a-z0-9_-]/gi, "") || "site";
    const expression = ["neutral", "happy", "surprised", "wink", "thinking", "sad"].includes(options.expression)
      ? options.expression : (["wave", "present", "celebrate"].includes(pose) ? "happy" : "neutral");
    const id = `ptg-mascot-${++sequence}`;
    return `<svg class="${classes.join(" ")}" viewBox="0 0 200 220" role="img" aria-hidden="true" focusable="false"
      data-ptg-mascot="true" data-section="${escapeAttribute(section)}" data-pose="${pose}" data-pose-base="${pose}"
      data-prop="${prop}" data-expression="${expression}" data-blink="false" data-password-active="false"
      data-celebrating="false" data-pressed="false" style="--ptg-mascot-instance:${sequence}">${mascotMarkup(id)}</svg>`;
  }

  window.PTGMascotSvg = PTGMascotSvg;
  window.PTGRobotSvg = PTGMascotSvg;

  function fillSlots(root) {
    if (!root?.querySelectorAll) return;
    const slots = [];
    if (root.matches?.("[data-ptg-mascot-slot]:not([data-ptg-mascot-mounted])")) slots.push(root);
    slots.push(...root.querySelectorAll("[data-ptg-mascot-slot]:not([data-ptg-mascot-mounted])"));
    slots.forEach(slot => {
      slot.dataset.ptgMascotMounted = "true";
      const className = slot.dataset.ptgMascotClass || "ptg-robot-svg";
      const options = {
        pose: slot.dataset.ptgMascotPose,
        prop: slot.dataset.ptgMascotProp,
        section: slot.dataset.ptgMascotSection,
        expression: slot.dataset.ptgMascotExpression,
      };
      slot.innerHTML = PTGMascotSvg(className, options);
    });
  }

  function visibleMascot(robot) {
    if (!robot?.isConnected || !robot.getClientRects().length) return false;
    const rect = robot.getBoundingClientRect();
    return rect.width > 1 && rect.height > 1 && getComputedStyle(robot).visibility !== "hidden";
  }

  function setGaze(robot, point) {
    const rect = robot.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const reachX = Math.min(2.8, rect.width * .025);
    const reachY = Math.min(2.5, rect.height * .02);
    const x = Math.max(-1, Math.min(1, (point.x - rect.left - rect.width / 2) / (rect.width * .58))) * reachX;
    const y = Math.max(-1, Math.min(1, (point.y - rect.top - rect.height * .41) / (rect.height * .62))) * reachY;
    robot.style.setProperty("--ptg-mascot-gaze-x", `${x.toFixed(2)}px`);
    robot.style.setProperty("--ptg-mascot-gaze-y", `${y.toFixed(2)}px`);
  }

  function bindMascot(robot) {
    if (!robot || robot.dataset.ptgMascotBound === "true") return;
    robot.dataset.ptgMascotBound = "true";
    robot.dataset.expression ||= "neutral";
    robot.dataset.pose ||= robot.dataset.poseBase || "neutral";
    robot.dataset.passwordActive ||= "false";
    robot.dataset.blink ||= "false";
    robot.dataset.celebrating ||= "false";
    const hoverTarget = robot.closest("#today-card, .learning-preview") || robot;
    let pointer = null;
    let hovered = false;
    let holdTimer = 0;
    let resetTimer = 0;

    const restore = () => {
      if (pointer !== null) return;
      window.clearTimeout(resetTimer);
      robot.dataset.pressed = "false";
      robot.dataset.expression = hovered ? "happy" : "neutral";
      if (robot.dataset.passwordActive !== "true" && robot.dataset.thinking !== "true") {
        robot.dataset.pose = robot.dataset.poseBase || "neutral";
      }
    };
    hoverTarget.addEventListener("pointerenter", event => {
      if (event.pointerType !== "mouse" && event.pointerType !== "pen") return;
      hovered = true;
      if (pointer === null && robot.dataset.passwordActive !== "true" && robot.dataset.thinking !== "true") {
        robot.dataset.expression = "happy";
      }
    });
    hoverTarget.addEventListener("pointerleave", event => {
      if (event.pointerType !== "mouse" && event.pointerType !== "pen") return;
      hovered = false;
      if (pointer === null && robot.dataset.passwordActive !== "true" && robot.dataset.thinking !== "true") {
        robot.dataset.expression = "neutral";
      }
    });
    robot.addEventListener("pointerdown", event => {
      if (event.isPrimary === false || (event.button !== undefined && event.button !== 0)) return;
      pointer = event.pointerId;
      hovered = event.pointerType === "mouse" || event.pointerType === "pen";
      robot.dataset.pressed = "true";
      robot.dataset.expression = "surprised";
      window.clearTimeout(holdTimer);
      window.clearTimeout(resetTimer);
      holdTimer = window.setTimeout(() => {
        if (pointer === event.pointerId) {
          robot.dataset.expression = "wink";
          robot.dataset.hold = "true";
        }
      }, 460);
      try { robot.setPointerCapture(event.pointerId); } catch {}
    });
    const release = event => {
      if (pointer === null || event.pointerId !== pointer) return;
      pointer = null;
      window.clearTimeout(holdTimer);
      holdTimer = 0;
      robot.dataset.hold = "false";
      if (event.pointerType === "touch") hovered = false;
      else hovered = hoverTarget.matches(":hover");
      resetTimer = window.setTimeout(restore, 260);
    };
    robot.addEventListener("pointerup", release);
    robot.addEventListener("pointercancel", release);
    robot.addEventListener("lostpointercapture", release);
    robot.addEventListener("keydown", event => {
      if (event.key !== "Enter" && event.key !== " ") return;
      robot.dataset.pressed = "true";
      robot.dataset.expression = "surprised";
      window.clearTimeout(resetTimer);
    });
    robot.addEventListener("keyup", event => {
      if (event.key !== "Enter" && event.key !== " ") return;
      robot.dataset.pressed = "false";
      restore();
    });
    robot.addEventListener("blur", () => {
      pointer = null;
      window.clearTimeout(holdTimer);
      robot.dataset.hold = "false";
      restore();
    });
  }

  function scan(root = document) {
    fillSlots(root);
    if (root.matches?.(".ptg-robot-svg")) bindMascot(root);
    root.querySelectorAll?.(".ptg-robot-svg").forEach(bindMascot);
  }

  function scheduleBlink() {
    window.clearTimeout(blinkTimer);
    blinkTimer = 0;
    if (reducedMotion() || document.hidden) return;
    blinkTimer = window.setTimeout(() => {
      blinkTimer = 0;
      const visible = [...document.querySelectorAll(".ptg-robot-svg")].filter(robot => visibleMascot(robot)
        && robot.dataset.passwordActive !== "true" && robot.dataset.pressed !== "true");
      visible.forEach((robot, index) => {
        window.setTimeout(() => {
          if (!visibleMascot(robot) || robot.dataset.passwordActive === "true" || robot.dataset.pressed === "true") return;
          robot.dataset.blink = "true";
          window.setTimeout(() => { robot.dataset.blink = "false"; }, 150);
        }, index * 95 + Math.random() * 120);
      });
      scheduleBlink();
    }, 2200 + Math.random() * 2600);
  }

  function onPointerMove(event) {
    pendingPoint = { x: event.clientX, y: event.clientY };
    if (gazeFrame) return;
    gazeFrame = window.requestAnimationFrame(() => {
      gazeFrame = 0;
      const point = pendingPoint;
      pendingPoint = null;
      if (!point) return;
      document.querySelectorAll(".ptg-robot-svg").forEach(robot => {
        if (visibleMascot(robot)) setGaze(robot, point);
      });
    });
  }

  function boot() {
    if (booted) return;
    booted = true;
    scan(document);
    document.addEventListener("pointermove", onPointerMove, { passive: true });
    document.addEventListener("visibilitychange", scheduleBlink);
    window.matchMedia?.("(prefers-reduced-motion: reduce)").addEventListener?.("change", scheduleBlink);
    if (window.MutationObserver && document.documentElement) {
      observer = new MutationObserver(records => records.forEach(record => record.addedNodes.forEach(node => {
        if (node.nodeType === Node.ELEMENT_NODE) scan(node);
      })));
      observer.observe(document.documentElement, { childList: true, subtree: true });
    }
    scheduleBlink();
  }

  if (document.body) boot();
  else document.addEventListener("DOMContentLoaded", boot, { once: true });
})();
