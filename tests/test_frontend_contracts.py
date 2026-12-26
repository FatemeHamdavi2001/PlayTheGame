"""Static UI contracts for flows that need a browser to inspect visually.

These checks verify the generated client wiring and responsive CSS without
claiming to replace manual browser/device visual review.
"""
from html.parser import HTMLParser
from pathlib import Path
import hashlib
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import practice_games, quiz_games, state
ONLINE = (ROOT / "src/online.js").read_text(encoding="utf-8")
MASCOT = (ROOT / "src/mascot.js").read_text(encoding="utf-8")
THEME_CSS = (ROOT / "src/theme.css").read_text(encoding="utf-8")
QUIZ_CLIENT = (ROOT / "src/quiz_client.js").read_text(encoding="utf-8")
DIALOGS_CSS = (ROOT / "src/dialogs.css").read_text(encoding="utf-8")
POSTER_CSS = (ROOT / "src/poster.css").read_text(encoding="utf-8")
QUIZ_CSS = (ROOT / "src/quiz.css").read_text(encoding="utf-8")
FREE_PLAY_CSS = (ROOT / "src/free_play.css").read_text(encoding="utf-8")
ARTWORK_CSS = (ROOT / "src/artwork.css").read_text(encoding="utf-8")
PROFILE_BADGE_CSS = (ROOT / "src/profile-badges.css").read_text(encoding="utf-8")
DESIGN_CORRECTION_CSS = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
CODE_CONSTELLATION_CSS = (ROOT / "src/code-constellation.css").read_text(encoding="utf-8")
ADMIN_JS = (ROOT / "src/admin.js").read_text(encoding="utf-8")
ADMIN_CSS = (ROOT / "src/admin.css").read_text(encoding="utf-8")
ADMIN_API = (ROOT / "src/admin_api.py").read_text(encoding="utf-8")
STATE = (ROOT / "src/state.py").read_text(encoding="utf-8")
SERVER = (ROOT / "src/server.py").read_text(encoding="utf-8")
BASE_HTML = (ROOT / "base/play-the-game.html").read_text(encoding="utf-8")
BUILD = (ROOT / "scripts/build.py").read_text(encoding="utf-8")
PUBLIC_HTML = (ROOT / "public/play-the-game.html").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8").strip()


class _Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = []

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


class FrontendContractTest(unittest.TestCase):
    def test_login_remember_checkbox_sits_inside_its_label_and_autofill_is_styled(self):
        self.assertRegex(
            ONLINE,
            r'<label for="remember-me" class="ptg-remember-row"><input id="remember-me"[^>]*>'
            r'\s*مرا به خاطر بسپار</label>',
        )
        self.assertIn("align-items:center", DIALOGS_CSS)
        self.assertIn("-webkit-autofill", DIALOGS_CSS)
        self.assertIn("input:autofill", DIALOGS_CSS)

    def test_auth_autofill_inline_signup_errors_and_phone_hint_are_explicit(self):
        self.assertIn('aria-describedby="su-phone-hint su-phone-error"', ONLINE)
        self.assertIn('نمونه: <bdi dir="ltr">09123456789</bdi>', ONLINE)
        self.assertIn('aria-invalid', ONLINE)
        self.assertIn('classList.toggle("is-invalid", visible)', ONLINE)
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        self.assertIn(".access-field-error {", appearance)
        self.assertIn(".access-form .btn[type=\"submit\"]:disabled", appearance)

    def test_prefilled_or_autofilled_login_keeps_submit_state_in_sync(self):
        login_sheet = ONLINE[ONLINE.index("function loginSheet() {"):ONLINE.index("function signupFieldErrors")]
        self.assertIn("const readLoginCredentials = form => {", login_sheet)
        self.assertIn('Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.get', login_sheet)
        self.assertIn("input.defaultValue", login_sheet)
        self.assertIn('input.getAttribute("value")', login_sheet)
        self.assertIn("new FormData(form)", login_sheet)
        self.assertIn("const browserAutofilled = input => {", login_sheet)
        self.assertIn('input.matches(":autofill")', login_sheet)
        self.assertIn('input.matches(":-webkit-autofill")', login_sheet)
        self.assertIn("const browserCredentialAutofill = browserAutofilled(credentials.usernameInput) || browserAutofilled(credentials.passwordInput);", login_sheet)
        self.assertIn("const credentialsReady = (!!credentials.username.trim() && !!credentials.password) || browserCredentialAutofill;", login_sheet)
        self.assertIn('loginSubmit.dataset.state = loginState.pending ? "pending" : credentialsReady ? "ready" : "empty";', login_sheet)
        self.assertIn("loginSubmit.disabled = loginState.pending;", login_sheet)
        self.assertIn("const syncAutofilledLogin = () => {", login_sheet)
        self.assertIn("syncLoginFormState();\n      syncAccessSubmitButtons();", login_sheet)
        self.assertIn("syncAutofilledLogin();\n\n    // قدرت رمز", login_sheet)
        self.assertIn('["input", "change", "keyup", "paste", "focusin", "focusout", "animationstart", "transitionstart"]', login_sheet)
        self.assertIn('window.addEventListener("pageshow", syncAutofilledLogin);', login_sheet)
        self.assertIn('window.addEventListener("popstate", syncAutofilledLogin);', login_sheet)
        self.assertIn('document.addEventListener("visibilitychange", syncAutofilledLogin);', login_sheet)
        self.assertIn("el._ptgAutofillTimer = window.setInterval(() => {\n      if (!el.isConnected) {", login_sheet)
        self.assertIn("syncAutofilledLogin();\n    }, 100);", login_sheet)
        self.assertIn("@keyframes ptg-login-autofill-detected", DIALOGS_CSS)
        self.assertIn("await new Promise((resolve) => requestAnimationFrame(resolve));", ONLINE)
        self.assertNotIn("autofillPolls", login_sheet)

    def test_login_keeps_silent_saved_credentials_actionable_and_retries_native_reads(self):
        login_sheet = ONLINE[ONLINE.index("function loginSheet() {"):ONLINE.index("function signupFieldErrors")]
        ask_login = ONLINE[ONLINE.index("function askLogin() {"):ONLINE.index("function showAdminShellError")]
        self.assertIn('manager.get({ password: true, mediation: "silent" })', login_sheet)
        self.assertIn("window.PasswordCredential", login_sheet)
        self.assertIn("loginSubmit.disabled = loginState.pending;", login_sheet)
        self.assertIn('loginSubmit.dataset.state = loginState.pending ? "pending" : credentialsReady ? "ready" : "empty";', login_sheet)
        self.assertIn("for (let frame = 0; frame < 8", ask_login)
        self.assertIn("Promise.race([", ask_login)
        self.assertIn('el._ptgSetLoginFieldError?.("username", "نام کاربری را وارد کن.")', ask_login)
        self.assertIn('el._ptgSetLoginFieldError?.("password", "رمز عبور را وارد کن.")', ask_login)
        self.assertIn('role="alert"', login_sheet)
        self.assertIn('loginForm.addEventListener(eventName, (event) => {', login_sheet)
        design = (ROOT / "src/design-pass.css").read_text(encoding="utf-8")
        self.assertIn('#pane-login button[type="submit"][data-state="empty"]', design)
        self.assertIn("background: var(--ptg-ui-accent-soft) !important;", design)
        self.assertIn('#pane-login button[type="submit"][data-state="ready"]', design)
        self.assertIn('#pane-login button[type="submit"][aria-busy="true"]', design)

    def test_login_submit_shares_autofill_reader_and_has_visible_guarded_outcomes(self):
        login_sheet = ONLINE[ONLINE.index("function loginSheet() {"):ONLINE.index("function signupFieldErrors")]
        ask_login = ONLINE[ONLINE.index("function askLogin() {"):ONLINE.index("function showAdminShellError")]
        self.assertIn("el._ptgReadLoginCredentials = readLoginCredentials;", login_sheet)
        self.assertIn("el._ptgLoginState = loginState;", login_sheet)
        self.assertIn("loginSubmit.disabled = loginState.pending;", login_sheet)
        self.assertIn("el._ptgNativeCredentialSync?.()", ask_login)
        self.assertIn("el._ptgReadLoginCredentials(form)", ask_login)
        self.assertIn("if (el._ptgLoginState.pending) return;", ask_login)
        self.assertIn('btn.setAttribute("aria-busy", "true")', ask_login)
        self.assertIn('btn.textContent = "در حال ورود…"', ask_login)
        self.assertIn("el._ptgSyncAccessSubmitButtons();", ask_login)
        self.assertIn('fieldError("ارتباط با سرور برقرار نشد؛ لطفاً دوباره تلاش کن.")', ask_login)
        self.assertIn("status >= 500", ask_login)
        self.assertIn('d.ok !== true', ask_login)
        self.assertIn('!Number.isSafeInteger(d.player_id)', ask_login)

    def test_auth_uses_one_natural_scroll_area_and_keeps_the_app_behind_it_hidden(self):
        login_sheet = ONLINE[ONLINE.index("function loginSheet() {"):ONLINE.index("function signupFieldErrors")]
        self.assertIn('classList.add("ptg-auth-open")', login_sheet)
        self.assertIn("el.tabIndex = 0;", login_sheet)
        self.assertIn('el.setAttribute("role", "region");', login_sheet)
        self.assertIn('el.setAttribute("aria-label", "ورود یا ثبت‌نام");', login_sheet)
        self.assertIn('document.documentElement.classList.remove("ptg-auth-open")', ONLINE)
        self.assertIn('document.body.classList.remove("ptg-auth-open")', ONLINE)
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        self.assertIn("body.ptg-auth-open > .wrap", appearance)
        self.assertIn("body.ptg-auth-open #ptg-galaxy", appearance)
        self.assertIn("overscroll-behavior: contain", appearance)
        self.assertIn("flex: 0 0 auto;", appearance)
        self.assertIn("align-content: start;", appearance)
        self.assertIn("min-height: 3em;", appearance)
        self.assertIn("color: var(--ptg-ui-danger);", appearance)
        self.assertIn('el.addEventListener("wheel", (event) => {', login_sheet)
        self.assertIn('case "PageDown":', login_sheet)
        self.assertIn('case "PageUp":', login_sheet)

    def test_public_auth_phone_layout_grows_the_stage_and_stacks_footer_items(self):
        login_sheet = ONLINE[ONLINE.index("function loginSheet() {"):ONLINE.index("function signupFieldErrors")]
        self.assertIn('const footerOrganization = footer.querySelector(".ptg-footer-brand-copy small")?.cloneNode(true);', login_sheet)
        self.assertIn('footerOrganization.classList.add("access-footer-organization");', login_sheet)
        self.assertIn('footerInner?.insertBefore(footerOrganization, footerInner.querySelector(".ptg-footer-line"));', login_sheet)
        self.assertIn('const accessCredit = el.querySelector(".access-credit");', login_sheet)
        self.assertIn('footerCredit.classList.add("access-footer-credit");', login_sheet)
        self.assertIn('classList.toggle("is-organization-copy"', ONLINE)

        mobile = DESIGN_CORRECTION_CSS.split("/* Public auth phone layout:", 1)[1]
        self.assertIn("@media (max-width: 760px)", mobile)
        self.assertIn("height: auto !important;", mobile)
        self.assertIn("max-height: none !important;", mobile)
        self.assertIn("overflow: visible !important;", mobile)
        self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr)) !important;", mobile)
        self.assertIn("white-space: normal !important;", mobile)
        self.assertIn("grid-row: 1 !important;", mobile)
        self.assertIn("grid-row: 2 !important;", mobile)
        self.assertIn("grid-row: 3 !important;", mobile)
        self.assertIn("grid-row: 4 !important;", mobile)
        self.assertIn("grid-row: 5 !important;", mobile)
        self.assertIn(".access-footer-credit .access-credit-link", mobile)
        self.assertIn("min-height: 44px;", mobile)

    def test_password_eye_toggles_all_player_fields_accessibly_and_stays_centered(self):
        start = ONLINE.index("function installPasswordVisibilityControls(root = document)")
        end = ONLINE.index("window.PTGInstallPasswordVisibilityControls = installPasswordVisibilityControls;", start)
        controls = ONLINE[start:end]
        self.assertIn('toggle.addEventListener("keydown", event => {', controls)
        self.assertIn('event.key === " " || event.code === "Space"', controls)
        self.assertIn('toggle.addEventListener("pointerdown", event => {', controls)
        self.assertIn('toggle.addEventListener("pointerup", () => {', controls)
        self.assertIn('toggle.addEventListener("pointercancel", () => {', controls)
        self.assertIn('toggle.addEventListener("click", event => {', controls)
        self.assertIn("if (pointerActivation)", controls)
        self.assertIn("event.preventDefault();", controls)
        self.assertIn("event.stopPropagation();", controls)
        self.assertIn('input.type = visible ? "text" : "password";', controls)
        self.assertIn('toggle.setAttribute("aria-pressed", String(visible));', controls)
        self.assertIn('visible ? "پنهان کردن رمز عبور" : "نمایش رمز عبور"', controls)
        self.assertIn('ptgIcon(visible ? "eyeOff" : "eye")', controls)
        for input_id in ("in-pass", "su-pass", "pf-cur", "pf-new", "pf-new-confirm"):
            with self.subTest(input_id=input_id):
                self.assertIn(f'id="{input_id}"', ONLINE)
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        eye_css = appearance[appearance.index(".ptg-password-toggle {"):appearance.index(".ptg-password-toggle:hover")]
        self.assertIn("top: 2px;", eye_css)
        self.assertIn("bottom: 2px;", eye_css)
        self.assertIn("place-items: center;", eye_css)
        self.assertNotIn("transform: translateY(-50%)", eye_css)

    def test_auth_mascot_is_theme_aware_interactive_and_scoped_to_the_login_sheet(self):
        login_sheet = ONLINE[ONLINE.index("function loginSheet() {"):ONLINE.index("function signupFieldErrors")]
        ask_login = ONLINE[ONLINE.index("function askLogin() {"):ONLINE.index("function showAdminShellError")]
        signup_submit = ask_login[ask_login.index('el.querySelector("#pane-signup").onsubmit'):]
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        lockup_rule = appearance[appearance.index(".access-brand-lockup {"):appearance.index(".access-brand-mark {")]
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        theme = (ROOT / "src/theme.css").read_text(encoding="utf-8")
        mascot = (ROOT / "src/mascot.js").read_text(encoding="utf-8")
        self.assertIn('robotSvg("ptg-robot-access ptg-auth-robot"', ONLINE)
        self.assertIn("${authRobotSvg()}", login_sheet)
        self.assertIn("function installAuthMascot(el)", ONLINE)
        self.assertIn("installAuthMascot(el);", login_sheet)
        self.assertIn('document.addEventListener("pointermove", onPointerMove, { passive: true });', mascot)
        self.assertIn('robot.dataset.expression = "surprised";', mascot)
        self.assertIn('robot.dataset.expression = "wink";', mascot)
        self.assertIn('robot.dataset.passwordActive = "true";', ONLINE)
        self.assertIn('robot.dataset.pose = "think";', ONLINE)
        self.assertIn('robot.dataset.expression = "thinking";', ONLINE)
        self.assertIn('"#in-pass, #su-pass"', ONLINE)
        self.assertIn('target.closest("#pane-signup")', ONLINE)
        self.assertIn('robot.dataset.pose = "celebrate";', ONLINE)
        self.assertIn('robot.dataset.celebrating = "true";', ONLINE)
        self.assertIn('await el._ptgCelebrateAuthMascot?.();', ask_login)
        self.assertIn('await el._ptgCelebrateAuthMascot?.();', signup_submit)
        self.assertLess(signup_submit.index("saveSession(res);"), signup_submit.index("await el._ptgCelebrateAuthMascot?.();"))
        self.assertIn('el.removeEventListener("focusin", onFocusIn, true);', ONLINE)
        self.assertIn('el.removeEventListener("input", onSignupEdit, true);', ONLINE)
        self.assertIn("var(--ptg-mascot-shell", theme)
        self.assertIn("var(--ptg-mascot-screen", theme)
        self.assertIn('body #ov-login .ptg-auth-robot', design)
        self.assertNotIn(".access-art::", lockup_rule)
        self.assertIn("@keyframes ptg-mascot-success", theme)
        self.assertIn("prefers-reduced-motion: no-preference", theme)
        self.assertIn('body #ov-login .ptg-auth-robot[data-celebrating="true"]:not(#ptg-static-never-a):not(#ptg-static-never-b)', design)
        self.assertIn("animation: ptg-mascot-success 740ms cubic-bezier(.2,.82,.3,1) both !important;", design)
        self.assertNotIn("ptg-auth-mascot-toggle", ONLINE + design)

    def test_shared_mascot_runtime_covers_themes_sections_and_game_results(self):
        build = (ROOT / "scripts/build.py").read_text(encoding="utf-8")
        public_html = (ROOT / "public/play-the-game.html").read_text(encoding="utf-8")
        themes = (
            "candy-robot", "mint-playground", "lavender-dream", "sky-quest",
            "peach-soda", "forest-buddy", "midnight-mascot", "royal-game",
            "galaxy-violet", "night-emerald", "charcoal-rose",
        )
        for theme in themes:
            with self.subTest(theme=theme):
                selector = f'html[data-ptg-theme="{theme}"] {{'
                start = THEME_CSS.index(selector)
                block = THEME_CSS[start:THEME_CSS.index("}", start)]
                for token in ("--ptg-mascot-shell:", "--ptg-mascot-outline:"):
                    self.assertIn(token, block)
                for token in ("--ptg-mascot-pink:", "--ptg-mascot-pink-light:", "--ptg-mascot-pink-deep:", "--ptg-mascot-pink-outline:"):
                    self.assertNotIn(token, block)
        fixed_pink_start = THEME_CSS.index("/* The mascot keeps one pink identity independent of the active UI palette. */")
        fixed_pink = THEME_CSS[fixed_pink_start:THEME_CSS.index("}", fixed_pink_start)]
        for token in (
            "--ptg-mascot-pink: #ed8eb5;",
            "--ptg-mascot-pink-light: #ffc3d9;",
            "--ptg-mascot-pink-deep: #d66b98;",
            "--ptg-mascot-pink-outline: #c3537e;",
        ):
            self.assertIn(token, fixed_pink)
        self.assertIn("stroke: var(--ptg-mascot-pink-outline);", THEME_CSS)
        self.assertIn(".ptg-robot-svg:not(#ptg-static-never-a):not(#ptg-static-never-b) .ptg-mascot-arm-rest", THEME_CSS)
        self.assertIn("drop-shadow(0 0 1.2px var(--ptg-mascot-pink-outline))", THEME_CSS)
        self.assertIn("transparent)) !important;", THEME_CSS)
        for contract in (
            'const VALID_POSES = new Set(["neutral", "wave", "think", "present", "celebrate", "gamepad", "book", "profile"]);',
            'const VALID_PROPS = new Set(["none", "trophy", "gamepad", "book", "badge", "bulb", "medal", "heart", "star"]);',
            'window.PTGMascotSvg = PTGMascotSvg;',
            'window.PTGRobotSvg = PTGMascotSvg;',
            'data-pose-base="${pose}"',
            'class="ptg-mascot-antenna-heart"',
            'class="ptg-mascot-ear-cup"',
            'class="ptg-mascot-face"',
            'class="ptg-mascot-pencil"',
            'ptg-mascot-password-hands',
        ):
            with self.subTest(contract=contract):
                self.assertIn(contract, MASCOT)
        self.assertIn('robotSvg("ptg-robot-lobby")', ONLINE)
        self.assertIn('robotSvg("ptg-robot-profile")', ONLINE)
        self.assertIn('robotSvg("ptg-robot-feedback")', ONLINE)
        self.assertIn('robotSvg("ptg-robot-empty ptg-robot-empty-records"', ONLINE)
        self.assertIn('robotSvg("ptg-robot-empty ptg-robot-empty-badges"', ONLINE)
        self.assertIn('data-ptg-mascot-slot data-ptg-mascot-class="ptg-robot-result-win"', BASE_HTML)
        self.assertIn('data-ptg-mascot-slot data-ptg-mascot-class="ptg-robot-result-lose"', BASE_HTML)
        self.assertIn('data-ptg-mascot-slot data-ptg-mascot-class="ptg-admin-robot"', ADMIN_API)
        self.assertIn('id="ptg-mascot-runtime"', BUILD)
        self.assertLess(BUILD.index('{mascot}'), BUILD.index('{online}'))
        self.assertIn('id="ptg-mascot-runtime"', public_html)
        self.assertLess(public_html.index('id="ptg-mascot-runtime"'), public_html.index("PTG ONLINE PATCH"))
        self.assertIn('ptg-robot-result-win', public_html)
        self.assertIn('ptg-robot-result-lose', public_html)
        self.assertIn('ptg-mascot-success', THEME_CSS)

    def test_new_dark_palettes_meet_wcag_aa_and_keep_game_states_legible(self):
        themes = ("galaxy-violet", "night-emerald", "charcoal-rose")

        def contrast(foreground, background):
            def luminance(value):
                channels = [int(value[index:index + 2], 16) / 255 for index in (1, 3, 5)]
                linear = [channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4 for channel in channels]
                return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
            lighter, darker = sorted((luminance(foreground), luminance(background)), reverse=True)
            return (lighter + 0.05) / (darker + 0.05)

        for theme in themes:
            with self.subTest(theme=theme):
                selector = f'html[data-ptg-theme="{theme}"] {{'
                start = THEME_CSS.index(selector)
                block = THEME_CSS[start:THEME_CSS.index("}", start)]
                tokens = dict(re.findall(r"(--ptg-ui-[a-z0-9-]+):\s*(#[0-9a-f]{6})", block, re.I))
                self.assertIn("color-scheme: dark", block)
                surfaces = ("--ptg-ui-bg", "--ptg-ui-bg-soft", "--ptg-ui-surface", "--ptg-ui-surface-2")
                for text_token in ("--ptg-ui-ink", "--ptg-ui-muted"):
                    for surface_token in surfaces:
                        ratio = contrast(tokens[text_token], tokens[surface_token])
                        self.assertGreaterEqual(ratio, 4.5, f"{text_token} on {surface_token}: {ratio:.2f}:1")
                for accent_token in ("--ptg-ui-accent", "--ptg-ui-accent-2", "--ptg-ui-accent-strong"):
                    self.assertGreaterEqual(contrast(tokens[accent_token], tokens["--ptg-ui-surface-2"]), 4.5)
                self.assertGreaterEqual(contrast(tokens["--ptg-ui-on-accent"], tokens["--ptg-ui-accent"]), 4.5)
                for state in ("success", "danger", "warn"):
                    self.assertGreaterEqual(contrast(tokens[f"--ptg-ui-{state}"], tokens[f"--ptg-ui-{state}-soft"]), 4.5)
                self.assertIn("--ptg-mascot-outline:", block)
                self.assertNotIn("--ptg-mascot-pink:", block)
        self.assertIn('const PTG_DARK_THEME_IDS = new Set(["midnight-mascot", "galaxy-violet", "night-emerald", "charcoal-rose"]);', ONLINE)
        self.assertIn('classList.add("warn")', QUIZ_CLIENT)
        self.assertIn('classList.add("danger")', QUIZ_CLIENT)
        self.assertIn(".hud > .clock.warn", (ROOT / "src/appearance.css").read_text(encoding="utf-8"))
        self.assertIn(".hud .pill.warn", (ROOT / "src/appearance.css").read_text(encoding="utf-8"))

    def test_signup_first_open_clears_browser_injected_values_without_erasing_typing(self):
        login_sheet = ONLINE[ONLINE.index("function loginSheet() {"):ONLINE.index("function signupFieldErrors")]
        self.assertIn("clearSignupCredentials();", login_sheet)
        self.assertNotIn("requestAnimationFrame(clearSignupCredentials)", login_sheet)
        self.assertNotIn("setTimeout(clearSignupCredentials", login_sheet)
        self.assertIn('signupForm.addEventListener("input", (event) => {', login_sheet)
        self.assertIn("signupSubmit.disabled = signupState.pending;", login_sheet)
        self.assertIn('signupContinue.addEventListener("click", advanceSignup);', login_sheet)
        self.assertIn('signupBack.addEventListener("click", () => setSignupStep(1, true));', login_sheet)

    def test_signup_is_a_validated_two_step_flow_with_preserved_values(self):
        login_sheet = ONLINE[ONLINE.index("function loginSheet() {"):ONLINE.index("function signupFieldErrors")]
        first_step = login_sheet[login_sheet.index('id="signup-step-identity"'):login_sheet.index('id="signup-step-details"')]
        second_step = login_sheet[login_sheet.index('id="signup-step-details"'):login_sheet.index('class="signup-actions"')]
        self.assertLess(first_step.index('id="su-first"'), first_step.index('id="su-last"'))
        self.assertLess(first_step.index('id="su-last"'), first_step.index('id="su-user"'))
        for field_id in ("su-sid", "su-phone", "su-degree-group", "su-major", "su-pass"):
            self.assertIn(f'id="{field_id}"', second_step)
        self.assertIn('id="signup-continue" type="button"', login_sheet)
        self.assertIn('id="signup-back" type="button"', login_sheet)
        self.assertIn('id="signup-submit" type="submit"', login_sheet)
        self.assertIn('const invalidField = firstSignupErrorField(1);', login_sheet)
        self.assertIn('const invalidDetailsField = el._ptgFindSignupErrorField(2);', ONLINE)
        self.assertIn('const setSignupStep = (step, focus = false) => {', login_sheet)
        set_step = login_sheet[login_sheet.index('const setSignupStep = (step, focus = false) => {'):login_sheet.index('const advanceSignup = () => {')]
        self.assertNotIn(".value =", set_step, "step navigation must leave entered values intact")
        self.assertIn('signupStepIdentity.hidden = isDetails;', login_sheet)
        self.assertIn('signupStepDetails.hidden = !isDetails;', login_sheet)
        self.assertIn('const activeStepFields = new Set(signupStepFields[signupState.step]);', login_sheet)
        self.assertIn('role="status" aria-live="polite"', login_sheet)
        self.assertIn('role="alert" hidden', login_sheet)
        self.assertNotIn("ptg-theme-picker", login_sheet, "themes remain available only in profile settings")

    def test_education_level_chips_and_major_text_are_the_only_required_education_fields(self):
        login_sheet = ONLINE[ONLINE.index("function loginSheet() {"):ONLINE.index("function signupFieldErrors")]
        profile_module = ONLINE[ONLINE.index("const EDUCATION_LEVEL_PICKER = window.PTGEducationLevelRadioGroup;"):ONLINE.index("window.PTGOpenProfile = openProfile")]
        profile = ONLINE[ONLINE.index("async function openProfile() {"):ONLINE.index("window.PTGOpenProfile = openProfile")]
        levels_start = ONLINE.index("const EDUCATION_LEVELS = [")
        levels_end = ONLINE.index("];", levels_start)
        levels = re.findall(r'"([^"]+)"', ONLINE[levels_start:levels_end])
        self.assertEqual(levels, ["کارشناسی", "کارشناسی ارشد", "دکتری", "دانشجو نیستم"])
        self.assertIn('role="radiogroup" aria-labelledby="su-degree-label"', login_sheet)
        self.assertIn('role="radiogroup" aria-labelledby="pf-degree-label"', profile)
        self.assertIn('educationLevelRadioMarkup("su-degree", "register-education-level")', login_sheet)
        self.assertIn('EDUCATION_LEVEL_PICKER.markup("pf-degree", "profile-education-level")', profile)
        self.assertIn('id="su-major" name="register-major" type="text"', login_sheet)
        self.assertIn('id="pf-major" name="profile-major" type="text"', profile)
        self.assertIn('id="su-major-label-text">رشتهٔ تحصیلی</span>', login_sheet)
        self.assertIn('id="pf-major-label-text">رشتهٔ تحصیلی</span>', profile)
        self.assertIn('majorOptional ? "رشته یا حوزه فعالیت (اختیاری)" : "رشتهٔ تحصیلی"', ONLINE)
        self.assertIn('signupMajorInput.required = !majorOptional', ONLINE)
        self.assertIn('profileMajorInput.required = !majorOptional', ONLINE)
        self.assertIn('placeholder="مثلاً علوم کامپیوتر"', login_sheet)
        self.assertIn('placeholder="مثلاً علوم کامپیوتر"', profile)
        self.assertIn('maxlength="80"', login_sheet)
        self.assertIn('maxlength="80"', profile)
        self.assertIn('autocomplete="off"', login_sheet)
        self.assertIn('autocorrect="off" spellcheck="false"', profile)
        self.assertIn('"su-degree-group": d.education_level ? "" : "مقطع تحصیلی را انتخاب کن."', ONLINE)
        self.assertIn('"su-major": !d.major && !majorOptional ? "رشتهٔ تحصیلی را وارد کن."', ONLINE)
        self.assertIn('major: !major && !majorOptional ? "رشتهٔ تحصیلی را وارد کن."', profile)
        self.assertIn('const normalizeMajorText = value => String(value ?? "").replace(/\\s+/g, " ").trim();', profile_module)
        self.assertIn('education_level: EDUCATION_LEVEL_PICKER.value(profileDegreeGroup)', profile)
        self.assertIn('major: normalizeMajorText(profileMajorInput.value)', profile)
        self.assertIn('education_level: submitted.education_level', ONLINE)
        self.assertIn('major: submitted.major', ONLINE)
        self.assertNotIn("سایر رشته‌ها", ONLINE)
        self.assertNotIn("other_major", ONLINE)
        self.assertNotIn("suggest", login_sheet.lower())
        self.assertNotIn("datalist", login_sheet.lower())

    def test_degree_chips_meet_touch_target_and_theme_and_wrap_requirements(self):
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        degree_styles = design[design.index("/* Degree chips stay native-radio accessible"):
                               design.index("@media (max-width: 640px)", design.index("/* Degree chips stay native-radio accessible"))]
        self.assertIn("grid-template-columns: repeat(4, minmax(0, 1fr));", degree_styles)
        self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr));", degree_styles)
        self.assertIn("min-height: 44px", degree_styles)
        self.assertIn("width: 100% !important", degree_styles)
        self.assertIn(":focus-visible + span", degree_styles)
        self.assertIn('input[type="radio"]:checked + span', degree_styles)
        self.assertIn("var(--ptg-ui-surface-2)", degree_styles)
        self.assertIn("var(--ptg-ui-ink)", degree_styles)
        self.assertEqual(degree_styles.count("@media (max-width: 480px)"), 1)
        self.assertIn('window.PTGEducationLevelRadioGroup = Object.freeze({', ONLINE)
        self.assertIn('radio.setAttribute("aria-checked", String(radio.value === selected));', ONLINE)

    def test_free_text_major_normalization_length_and_required_error_contract(self):
        self.assertIn('const normalizeMajorText = value => String(value ?? "").replace(/\\s+/g, " ").trim();', ONLINE)
        self.assertIn('const majorLength = Array.from(d.major).length;', ONLINE)
        self.assertIn('majorLength > 80 ? "رشتهٔ تحصیلی باید حداکثر ۸۰ نویسه باشد."', ONLINE)
        self.assertIn('major: !major && !majorOptional ? "رشتهٔ تحصیلی را وارد کن."', ONLINE)
        self.assertIn('return " ".join(raw.split())', SERVER)
        self.assertIn('MAX_MAJOR_LENGTH = 80', SERVER)
        self.assertIn('"مقطع تحصیلی را انتخاب کن."', SERVER)
        self.assertIn('"رشتهٔ تحصیلی را وارد کن."', SERVER)
        self.assertNotIn("SUGGEST", ONLINE.upper())
        self.assertNotIn("datalist", ONLINE.lower())

    def test_admin_player_list_displays_degree_and_searches_major_or_degree(self):
        self.assertIn('<th>مقطع تحصیلی</th><th>رشته</th>', ADMIN_API)
        self.assertIn('<td data-label="مقطع تحصیلی">${esc(p.education_level) ||', ADMIN_JS)
        self.assertIn('p.student_id, p.major, p.education_level', STATE)
        self.assertIn('p.student_id, p.major, p.education_level)', STATE)

    def test_auth_layout_fills_desktop_and_compacts_mobile_hero_without_clipping(self):
        login_sheet = ONLINE[ONLINE.index("function loginSheet() {"):ONLINE.index("function signupFieldErrors")]
        self.assertIn("if (!isLogin) {\n        el.scrollTop = 0;", login_sheet)
        self.assertIn("requestAnimationFrame(() => { if (el.isConnected) el.scrollTop = 0; });", login_sheet)
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        self.assertIn("flex: 1 0 auto;", appearance)
        self.assertIn(".access-form {\n    display: flex;\n    flex-direction: column;\n    justify-content: center;", appearance)
        self.assertIn("width: min(100%, 104px);", appearance)
        self.assertIn("width: min(100%, 96px);", appearance)
        self.assertIn("#su-phone-hint { white-space: nowrap; }", appearance)

    def test_auth_scrollbars_are_hidden_and_signup_uses_natural_page_scroll(self):
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        auth_layout = design[design.rindex("/* Auth-only: one naturally scrollable viewport"):]
        self.assertIn("display: flex;", auth_layout)
        self.assertIn("overflow-y: auto;", auth_layout)
        self.assertIn("scrollbar-width: none;", auth_layout)
        self.assertIn("-ms-overflow-style: none;", auth_layout)
        self.assertIn("::-webkit-scrollbar", auth_layout)
        self.assertIn("display: none !important;", auth_layout)
        self.assertIn("overflow: clip;", auth_layout)
        self.assertIn(".access-form {\n  min-height: 0;\n  max-height: none;\n  overflow: visible;", auth_layout)
        self.assertIn("margin: auto;", auth_layout)
        self.assertIn("width: 100%;", auth_layout)
        signup_wizard = design[design.index("/* Signup-only compact wizard:"):]
        self.assertIn("height: min(700px, calc(100dvh - 150px));", signup_wizard)
        self.assertIn("grid-template-rows: auto minmax(0, 1fr);", signup_wizard)
        self.assertIn(".signup-step[hidden]", signup_wizard)
        self.assertIn("overflow: clip;", signup_wizard)
        self.assertIn("min-height: 72px;", signup_wizard)
        self.assertIn("min-height: 0 !important;", signup_wizard)

    def test_desktop_signed_out_auth_uses_content_sized_contest_and_keeps_mobile_rules_separate(self):
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        desktop_auth_start = design.index("/* Desktop signed-out auth: let the contest card follow its chip rows")
        desktop_auth_end = design.index("/* Lobby cards:", desktop_auth_start)
        desktop_auth = design[desktop_auth_start:desktop_auth_end]
        self.assertIn("@media (min-width: 761px)", desktop_auth)
        self.assertIn('.access-card:has(#pane-signup[style*="display: grid"])', desktop_auth)
        self.assertIn("height: auto !important;", desktop_auth)
        self.assertIn("max-height: none !important;", desktop_auth)
        self.assertIn("grid-template-rows: auto;", desktop_auth)
        self.assertIn(".access-contest {", desktop_auth)
        self.assertIn("height: auto;", desktop_auth)
        self.assertIn("overflow: visible;", desktop_auth)
        self.assertIn("padding: 12px clamp(13px, 1.2vw, 16px);", desktop_auth)
        self.assertIn("height: clamp(150px, 21vh, 190px);", desktop_auth)
        self.assertIn(".ptg-mascot-stage > .ptg-auth-robot {", desktop_auth)
        self.assertIn("height: clamp(150px, 21vh, 190px);", desktop_auth)
        self.assertIn("#site-auth-subtitle.is-organization-copy { display: none !important; }", desktop_auth)
        self.assertNotIn("@media (max-width:", desktop_auth)

    def test_player_scrollbars_are_hidden_sitewide_without_disabling_native_scrolling(self):
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        scrollbar_start = design.index("/* Hide every player-facing scrollbar")
        scrollbar_end = design.index("/* Profile-only polish", scrollbar_start)
        scrollbar_rules = design[scrollbar_start:scrollbar_end]
        self.assertIn("html[data-ptg-appearance] body *", scrollbar_rules)
        self.assertIn("scrollbar-width: none !important;", scrollbar_rules)
        self.assertIn("-ms-overflow-style: none !important;", scrollbar_rules)
        self.assertIn("body *::-webkit-scrollbar", scrollbar_rules)
        self.assertIn("display: none !important;", scrollbar_rules)
        self.assertNotRegex(scrollbar_rules, r"\boverflow(?:-[xy])?\s*:")
        self.assertIn('#scr-game .boardwrap{overflow:auto!important', QUIZ_CSS)
        self.assertIn("width:100%;min-height:100%;display:flex;flex-direction:column;gap:12px;", QUIZ_CSS)
        self.assertIn("padding:clamp(12px,2vw,24px);overflow:auto;overscroll-behavior:contain", QUIZ_CSS)

    def test_game_screen_replaces_lobby_shell_and_returns_to_home_navigation(self):
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        lobby_rule_selector = "html[data-ptg-appearance] body #scr-setup.lobby-active.on {"
        self.assertIn(lobby_rule_selector, design)
        lobby_rule = design[design.index(lobby_rule_selector):design.index("}", design.index(lobby_rule_selector)) + 1]
        self.assertIn("display: flex;", lobby_rule)
        self.assertNotRegex(
            design,
            r"html\[data-ptg-appearance\] body #scr-setup\.lobby-active\s*\{[^}]*\bdisplay\s*:",
        )
        self.assertIn(".screen{display:none;", BASE_HTML)
        self.assertIn(".screen.on{display:flex}", BASE_HTML)
        self.assertIn(".wrap.lobby-layout {height: 100dvh; min-height: 0;", POSTER_CSS)
        self.assertIn("setup.append(nav, main, window.PTGCreateSiteFooter());", ONLINE)
        self.assertIn('window.show?.("scr-game")', QUIZ_CLIENT)
        self.assertIn('window.show?.("scr-setup")', QUIZ_CLIENT)
        self.assertIn('if (id === "scr-setup") home();', ONLINE)

    def test_saved_dark_theme_bootstrap_sets_browser_and_boot_screen_palette_early(self):
        self.assertIn('root.dataset.ptgAppearance = darkThemes.has(theme) ? "dark" : "light";', BASE_HTML)
        self.assertIn('for (const [token, value] of Object.entries(darkBootColors[theme] || {}))', BASE_HTML)
        self.assertIn('if (meta) meta.content = themeColors[theme] || "#fff8fc";', BASE_HTML)
        self.assertIn('background: var(--ptg-boot-bg, var(--ptg-ui-bg, #fff8fc))', BASE_HTML)
        for theme, background in (
            ("midnight-mascot", "#111827"),
            ("galaxy-violet", "#18152b"),
            ("night-emerald", "#102522"),
            ("charcoal-rose", "#211c23"),
        ):
            with self.subTest(theme=theme):
                self.assertIn(f'"{theme}": {{ bg: "{background}"', BASE_HTML)

    def test_shared_eleven_theme_and_password_controls_are_site_wide(self):
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        theme_css = (ROOT / "src/theme.css").read_text(encoding="utf-8")
        self.assertIn('localStorage.getItem("ptg.theme")', BASE_HTML)
        self.assertIn('root.dataset.ptgTheme = theme', BASE_HTML)
        self.assertIn('const THEME_KEY = "ptg.theme"', ONLINE)
        self.assertIn("document.body.dataset.ptgTheme = selected", ONLINE)
        self.assertIn("hasStoredPreference: hasStoredThemePreference", ONLINE)
        self.assertIn("window.PTGTheme?.hasStoredPreference?.()", ONLINE)
        self.assertIn('id="ptg-appearance-style"', BUILD)
        self.assertIn('design_pass_css = (SRC / "design-pass.css")', BUILD)
        self.assertIn("{design_pass_css}", BUILD)
        self.assertIn('html[data-ptg-appearance="light"]', appearance)
        self.assertIn('html[data-ptg-appearance="dark"]', appearance)
        self.assertIn('localStorage.getItem("ptg.theme")', ADMIN_API)
        self.assertIn("SHARED_THEME_CSS", ADMIN_API)
        self.assertNotIn('class="ptg-theme-slot"', ADMIN_API)
        self.assertNotIn("data-ptg-theme-select", ADMIN_API)
        self.assertNotIn("data-ptg-appearance-toggle", ADMIN_API)
        self.assertIn("function applyAdminTheme", ADMIN_JS)
        self.assertNotIn("mountAdminThemeControls()", ADMIN_JS)
        self.assertNotIn("ptg-theme-picker", ADMIN_API + ADMIN_JS + ADMIN_CSS)
        self.assertNotIn("ptg-theme-slot", ADMIN_CSS)
        self.assertIn("ptg-theme-picker", theme_css)
        self.assertIn("color-scheme: light", theme_css)
        self.assertIn("color-scheme: dark", theme_css)
        themes = (
            "candy-robot", "mint-playground", "lavender-dream", "sky-quest",
            "peach-soda", "forest-buddy", "midnight-mascot", "royal-game",
            "galaxy-violet", "night-emerald", "charcoal-rose",
        )
        for theme in themes:
            with self.subTest(theme=theme):
                self.assertIn(f'html[data-ptg-theme="{theme}"]', theme_css)
                self.assertIn(f"'{theme}'", ADMIN_JS)
        self.assertIn('function installPasswordVisibilityControls', ONLINE)
        self.assertIn('window.PTGInstallPasswordVisibilityControls?.(el)', ONLINE)
        self.assertIn('function installAdminPasswordVisibility', ADMIN_JS)
        self.assertIn('input.type = "password"', ONLINE)

    def test_static_theme_code_constellation_is_edge_weighted_and_mobile_reduced(self):
        themes = (
            "candy-robot", "mint-playground", "lavender-dream", "sky-quest",
            "peach-soda", "forest-buddy", "midnight-mascot", "royal-game",
            "galaxy-violet", "night-emerald", "charcoal-rose",
        )
        for theme in themes:
            with self.subTest(theme=theme):
                scene_rule = next((line for line in CODE_CONSTELLATION_CSS.splitlines() if line.startswith(f'html[data-ptg-theme="{theme}"] {{ --ptg-constellation-a:')), "")
                self.assertIn("--ptg-constellation-b:", scene_rule)
        self.assertEqual(BASE_HTML.count('<svg id="ptg-code-constellation"'), 1)
        self.assertIn("ptg-constellation-track-a", BASE_HTML)
        self.assertIn("ptg-constellation-code-a", BASE_HTML)
        self.assertIn("body.ptg-auth-open > #ptg-code-constellation", CODE_CONSTELLATION_CSS)
        self.assertIn("#scr-setup.lobby-active.on", CODE_CONSTELLATION_CSS)
        self.assertIn("#ptg-code-constellation .ptg-constellation-secondary", CODE_CONSTELLATION_CSS)
        self.assertIn("@media (max-width: 600px)", CODE_CONSTELLATION_CSS)
        self.assertIn("pointer-events: none !important", CODE_CONSTELLATION_CSS)
        self.assertNotIn("backdrop-filter", CODE_CONSTELLATION_CSS.lower())
        self.assertNotIn("will-change", CODE_CONSTELLATION_CSS.lower())
        self.assertNotIn("animation", CODE_CONSTELLATION_CSS.lower())
        self.assertNotIn("transition", CODE_CONSTELLATION_CSS.lower())
        self.assertNotIn("#scr-game", CODE_CONSTELLATION_CSS)
        self.assertIn('code_constellation_css = (SRC / "code-constellation.css")', BUILD)
        self.assertIn("{code_constellation_css}", BUILD)

        svg_start = BASE_HTML.index('<svg id="ptg-code-constellation"')
        svg_end = BASE_HTML.index("</svg>", svg_start) + len("</svg>")
        added_asset_bytes = len(CODE_CONSTELLATION_CSS.encode("utf-8")) + len(BASE_HTML[svg_start:svg_end].encode("utf-8"))
        self.assertLess(added_asset_bytes, 30 * 1024)

    def test_profile_theme_ui_uses_one_global_picker_only_in_signed_in_settings(self):
        self.assertNotIn("PROFILE_THEMES", ONLINE)
        self.assertNotIn("themeSaving", ONLINE)
        self.assertNotIn("#pf-theme-grid", ONLINE)
        self.assertIn('id="pf-avatar-upload"', ONLINE)
        self.assertIn('accept="image/png,image/jpeg,image/webp"', ONLINE)
        login_sheet = ONLINE[ONLINE.index("function loginSheet() {"):ONLINE.index("function signupFieldErrors")]
        self.assertNotIn("ptg-theme-picker", login_sheet)
        self.assertNotIn("ptg-access-theme", ONLINE)
        self.assertNotIn("tehranClock.append(createThemeControl())", ONLINE)
        self.assertIn('id="pf-appearance-settings"', ONLINE)
        self.assertIn('id="pf-theme-picker"', ONLINE)
        self.assertIn('{ id: "galaxy-violet", label: "Galaxy Violet" }', ONLINE)
        self.assertIn('{ id: "night-emerald", label: "Night Emerald" }', ONLINE)
        self.assertIn('{ id: "charcoal-rose", label: "Charcoal Rose" }', ONLINE)
        self.assertIn('class="ptg-theme-swatch" aria-hidden="true"', ONLINE)
        self.assertEqual(ONLINE.count("append(window.PTGTheme.createControl())"), 1)
        lobby_builder = ONLINE[ONLINE.index("function buildLobby()"):ONLINE.index("async function startTodayRound()")]
        self.assertNotIn("PTGTheme.createControl", lobby_builder)
        self.assertIn('theme: window.PTGTheme?.current?.() || chosenTheme', ONLINE)
        self.assertIn('const selectedAvatar = chosen ? `avatar:${resolveAvatarPresetId(String(chosen))}` : "";', ONLINE)
        self.assertIn('const active = !isPhoto && button.dataset.av === selectedAvatar;', ONLINE)
        self.assertIn("تصویر فعلی حساب حفظ شده است", ONLINE)
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        self.assertIn("#scr-setup > .lobby-nav[hidden]", appearance)
        self.assertIn("display: none !important", appearance)
        self.assertNotIn("#ov-login .ptg-theme-picker select", appearance)
        self.assertIn("#ov-profile .ptg-theme-picker select", appearance)
        self.assertIn(".pf-theme-settings", appearance)
        self.assertIn("font-size: .66rem !important", appearance)

    def test_profile_initial_avatar_status_distinguishes_an_actual_photo_from_initials(self):
        self.assertIn('const replacingPhoto = String(chosen || "").startsWith("data:image/");', ONLINE)
        self.assertIn("حروف نام انتخاب شدند؛ برای ثبت، پروفایل را ذخیره کن.", ONLINE)
        self.assertIn("تصویر انتخاب‌شده کنار گذاشته شد؛ حروف نام جایگزین می‌شوند.", ONLINE)
        self.assertIn('avatarRemoveButton.onclick = () => selectAvatar("avatar:robot"', ONLINE)
        self.assertIn("تصویر برداشته شد؛ آواتار ربات جایگزین می‌شود.", ONLINE)
        self.assertIn("تصویر قبلی حذف شد و آواتار ربات جایگزین شد.", ONLINE)
        self.assertIn('const removedPhotoForPreset = String(d.avatar || "").startsWith("data:image/")', ONLINE)
        self.assertIn(": removedPhotoForPreset", ONLINE)
        self.assertNotIn('selectAvatar(button.dataset.av, "تصویر برداشته شد', ONLINE)

    def test_public_footer_and_lobby_header_are_theme_aware_and_stay_at_page_bottom(self):
        footer_factory = ONLINE[ONLINE.index("window.PTGCreateSiteFooter ="):ONLINE.index("const PRACTICE_TOKEN_KEY")]
        self.assertIn("ptg-robot-footer", footer_factory)
        self.assertIn("ptg-footer-line", footer_factory)
        self.assertIn("ptg-footer-inner", footer_factory)
        self.assertIn("ptg-footer-brand-name", footer_factory)
        self.assertIn("انجمن علمی علوم کامپیوتر دانشگاه ملایر", footer_factory)
        self.assertIn("بازی، یادگیری و رقابت", footer_factory)
        self.assertNotIn("<a", footer_factory)
        self.assertIn("setup.append(nav, main, window.PTGCreateSiteFooter())", ONLINE)
        self.assertIn('const sharedFooter = setup.querySelector(":scope > .ptg-site-footer");', ONLINE)
        self.assertIn("sharedFooter?.removeAttribute(\"hidden\");", ONLINE)
        self.assertIn('else mainHeader?.setAttribute("hidden", "");', ONLINE)
        self.assertIn("setup.append(page);\n    if (sharedFooter) setup.append(sharedFooter);", ONLINE)
        self.assertIn('sectionPage("جدول افتخار", "rankings", true)', ONLINE)
        self.assertIn('sectionPage("پروفایل من", "ov-profile", true)', ONLINE)
        self.assertIn("page.append(card);", ONLINE)
        self.assertIn("rank-empty-scene", ONLINE)
        self.assertIn("ptg-robot-board", ONLINE)
        self.assertIn("pf-profile-scene", ONLINE)
        self.assertIn("feedback-hero", ONLINE)
        self.assertNotIn("page.append(card, window.PTGCreateSiteFooter())", ONLINE)
        self.assertNotIn("el.append(window.PTGCreateSiteFooter());", ONLINE)
        self.assertIn('aria-label", "جدول افتخار"', ONLINE)
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        design = (ROOT / "src/design-pass.css").read_text(encoding="utf-8")
        self.assertIn('> .ptg-site-footer[hidden]', appearance)
        self.assertIn(".lobby-nav-actions { display: contents; }", appearance)
        self.assertIn(".lobby-clock-reading time", appearance)
        self.assertIn("var(--ptg-ui-ink)", appearance)
        self.assertIn("#scr-setup.lobby-active > .ptg-site-footer", appearance)
        self.assertIn("#scr-setup.lobby-active > .member-page", appearance)
        self.assertIn("grid-template-columns: 42px minmax(0, 1fr) auto auto", appearance)
        self.assertIn("body .wrap:has(> #scr-setup.lobby-active.on)", design)
        self.assertIn("max-width: none;", design)
        self.assertIn("max-width: 1320px;", design)
        self.assertIn("#rankings > .rank-card:has(> .rank-empty)", design)

    def test_profile_header_stats_and_theme_label_have_balanced_readable_layouts(self):
        design = (ROOT / "src/design-pass.css").read_text(encoding="utf-8")
        self.assertIn("#ov-profile .pf-head {\n  min-height: 102px;", design)
        self.assertIn("grid-template-rows: minmax(1.4em, auto) minmax(2.5em, auto) minmax(2.2em, auto);", design)
        self.assertIn('font: 800 1.7rem/1.2 "Vazirmatn", var(--f-body, inherit);', design)
        self.assertIn("font-size: .72rem;", design)
        self.assertIn("min-width: 2.6em;", design)
        self.assertIn("border-inline-end: 1px solid var(--ptg-ui-border-strong);", design)
        self.assertIn("width: clamp(120px, 38vw, 150px) !important;", design)

    def test_strict_design_correction_uses_equal_game_cards_and_full_width_theme_scenes(self):
        build = (ROOT / "scripts/build.py").read_text(encoding="utf-8")
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        self.assertIn("design_correction_css", build)
        self.assertIn("repeat(3, minmax(0, 1fr))", design)
        self.assertIn("width: min(1760px, 100%);", design)
        self.assertIn("flex: 0 0 auto;\n  padding: 12px clamp(20px, 4vw, 76px);", design)
        self.assertIn("grid-template-columns: 42px minmax(0, 1fr) 90px 84px;", design)
        self.assertIn(".lobby-side-cards { display: contents; }", design)
        self.assertIn(".ptg-footer-inner", design)
        self.assertIn("#ov-login .access-footer", design)
        self.assertIn("grid-template-columns: minmax(260px, .95fr) minmax(0, 1.05fr);", design)
        self.assertIn("#rankings .rank-empty-robot", design)
        self.assertIn('font: 800 clamp(1.55rem, 2vw, 1.9rem)/1.18', design)
        self.assertIn("display: inline-flex;\n  align-items: center;\n  flex-wrap: nowrap;\n  gap: 10px;", design)
        self.assertIn(".pf-stat-note { font-size: .72rem; }", design)
        self.assertIn("grid-template-rows: minmax(0, 1fr);", design)
        self.assertIn('.access-form:has(#pane-signup[style*="display: grid"])', design)
        self.assertIn("justify-content: flex-start;", design)
        self.assertIn("overflow-y: auto;\n    overscroll-behavior: contain;", design)
        self.assertIn("max-height: calc(100dvh - 142px);", design)

    def test_live_symmetry_correction_composes_profile_stats_and_fills_single_record_rows(self):
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        profile_markup = ONLINE[ONLINE.index('const el = shell(`', ONLINE.index("async function openProfile()")):ONLINE.index('`);\n    el.querySelector("#pf-theme-picker")', ONLINE.index("async function openProfile()"))]
        profile_pass = design.split("/* Profile-only live corrections:", 1)[1]
        self.assertIn('<div class="pf-identity">', profile_markup)
        self.assertIn('<div class="pf-stats" id="pf-stats"></div>', profile_markup)
        self.assertIn('<details class="pf-edit pf-appearance-settings" id="pf-appearance-settings">', profile_markup)
        self.assertIn("const profileStatNumber = (value) => faNumber(value);", ONLINE)
        self.assertNotIn("pf-stat-zero", ONLINE)
        self.assertNotIn(".pf-stat-zero", design)
        self.assertIn('font-family: "Vazirmatn", var(--f-body, inherit);', profile_pass)
        self.assertIn("font-weight: 800;", profile_pass)
        self.assertIn('font-feature-settings: "tnum" 1;', profile_pass)
        self.assertNotIn('class="pf-zero-value"', ONLINE)
        self.assertNotIn(".pf-zero-value {", design)
        self.assertIn('grid-template-areas: "scene identity avatar" "stats stats stats";', profile_pass)
        self.assertIn("display: contents;", profile_pass)
        self.assertIn("border: 0;", profile_pass)
        self.assertIn("width: clamp(116px, 7vw, 124px);", profile_pass)
        self.assertIn("width: clamp(76px, 4.5vw, 82px);", profile_pass)
        self.assertIn("grid-template-columns: minmax(0, 1.15fr) minmax(300px, .85fr);", profile_pass)
        self.assertIn("justify-content: stretch;", profile_pass)
        self.assertIn("width: 100%;\n  justify-self: stretch;", profile_pass)
        self.assertIn("flex: 1 1 auto;", profile_pass)
        self.assertIn("grid-template-columns: minmax(0, .72fr) minmax(0, 1.28fr);", profile_pass)
        self.assertIn("text-wrap: balance;", profile_pass)
        self.assertIn("min-height: 188px;", profile_pass)
        self.assertIn("#pf-practice-record-list > :nth-child(odd):last-child:not(.pf-empty-state)", profile_pass)
        self.assertIn("grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);", profile_pass)
        self.assertIn("grid-column: 1 / -1;\n  justify-self: stretch;", profile_pass)
        self.assertIn("display: flex;\n  flex-flow: row nowrap;", profile_pass)
        self.assertIn("width: min(100%, 1120px);", profile_pass)
        self.assertIn("justify-content: center;", profile_pass)
        self.assertIn("grid-template-columns: repeat(var(--pf-avatar-columns-desktop, 7), 60px);", profile_pass)
        self.assertIn("grid-template-columns: repeat(var(--pf-avatar-columns-mobile, 3), 60px);", profile_pass)
        self.assertIn("width: fit-content;", profile_pass)
        self.assertIn("width: 60px;\n  height: 60px;", design)
        self.assertIn("width: 52px;\n  height: 52px;", design)
        self.assertIn("min-height: 156px;", design)
        self.assertIn(".pf-upload-preview > img", design)
        self.assertIn("min-height: min(500px, 54vh);", design)
        self.assertIn("grid-template-rows: minmax(190px, 36%) minmax(0, 1fr);", design)

    def test_mobile_lobby_robot_is_sized_to_fit_its_illustration_scene(self):
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        self.assertIn("width: min(100%, 124px);", design)
        self.assertIn("height: 132px;\n    min-height: 132px;", design)

    def test_final_symmetry_pass_fills_lobby_profile_and_leaderboard_rows(self):
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        lobby = ONLINE[ONLINE.index("function buildLobby()"):ONLINE.index("async function startTodayRound()")]
        self.assertIn('<ul class="learning-highlights"', lobby)
        self.assertIn("<li>تمرین مستقل</li><li>امتیاز جدا</li><li>رکورد شخصی</li>", lobby)
        self.assertIn('class="practice-categories" role="group" aria-label="دسته‌های بازی آزاد"', lobby)
        self.assertIn("کدنویسی و الگوریتم", lobby)
        self.assertIn("محاسبات و منطق", lobby)
        self.assertIn('class="practice-action" type="button">انتخاب بازی</button>\n          </div>', lobby)
        self.assertIn('<div class="learning-path-preview" aria-hidden="true">', lobby)
        self.assertIn('role="status">بخش آموزشی به‌زودی</span>\n          </div>', lobby)
        self.assertNotIn("بدون زمان مسابقه", lobby)
        self.assertIn("grid-template-columns: repeat(3, minmax(0, 1fr));", design)
        self.assertIn("width: min(1480px, 100%);", design)
        self.assertIn("width: 100%;\n  max-width: none;\n  margin-inline: 0;", design)
        self.assertIn("grid-template-rows: minmax(190px, 36%) minmax(0, 1fr);", design)
        self.assertIn(".practice-preview .practice-action {\n  box-sizing: border-box;\n  width: min(100%, 300px);\n  min-height: 52px;", design)
        self.assertIn("grid-row: 2;\n    box-sizing: border-box;\n    align-items: stretch;\n    justify-content: space-around;", design)
        self.assertIn(".learning-path-preview { margin-top: 7px; }", design)
        self.assertIn(":nth-child(odd):last-child", design)
        self.assertIn("min-height: min(410px, 46vh);", design)
        self.assertIn("width: min(70%, 170px);", design)
        self.assertIn("max-height: none;\n  aspect-ratio: 1 / 1;\n  border-radius: 50%;", design)
        self.assertIn("width: min(70%, 116px);", design)
        self.assertIn("#scr-setup.lobby-active:has(> .member-page#rankings)::before", design)

    def test_final_visual_regressions_keep_cards_footer_profile_and_empty_leaderboard_balanced(self):
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        final_pass = design.split("/* Final visual QA refinements:", 1)[1]
        footer_factory = ONLINE[ONLINE.index("window.PTGCreateSiteFooter ="):ONLINE.index("const PRACTICE_TOKEN_KEY")]
        self.assertIn('class="ptg-footer-learning"', footer_factory)
        self.assertIn("<b>آموزش</b><small>درس‌ها و تمرین‌ها</small>", footer_factory)
        self.assertIn(".learning-preview {\n  grid-template-rows: minmax(190px, 36%) minmax(0, 1fr);\n  align-items: stretch;", final_pass)
        self.assertIn(".learning-copy {\n  box-sizing: border-box;\n  min-height: 0;\n  justify-content: space-between;", final_pass)
        self.assertIn("width: 68px;\n  height: 68px;\n  flex-basis: 68px;", final_pass)
        self.assertIn("width: 50px;\n    height: 50px;\n    flex-basis: 50px;", final_pass)
        self.assertIn("grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);", final_pass)
        self.assertIn(".ptg-footer-learning-copy", final_pass)
        self.assertIn("#ov-login .ptg-footer-emblem {\n  display: grid;", final_pass)
        self.assertIn(".rank-empty-scene::before { width: min(70%, 140px); }", final_pass)
        self.assertIn("width: min(1180px, 100%);", final_pass)
        self.assertIn("width: min(100%, 820px);", final_pass)
        self.assertIn("width: min(760px, 100%);", final_pass)
        self.assertIn("#pf-appearance-settings > .pf-theme-settings { margin-inline: auto; }", final_pass)
        self.assertIn("#pf-badges {\n  box-sizing: border-box;\n  width: 100%;", final_pass)
        self.assertIn("grid-template-columns: minmax(116px, .38fr) minmax(0, 1fr);", final_pass)
        self.assertIn("width: min(1120px, 100%);", final_pass)
        self.assertIn("min-height: min(300px, 36vh);", final_pass)
        self.assertIn("grid-template-columns: minmax(0, 1fr);\n    width: 100%;\n    max-width: none;", final_pass)

    def test_profile_dirty_state_tracks_fields_avatar_theme_and_successful_save(self):
        capture_start = ONLINE.index("const captureProfileState = () => {")
        capture_end = ONLINE.index("const profileFormIsValid = () => {", capture_start)
        capture = ONLINE[capture_start:capture_end]
        self.assertIn("const captureProfileState = () => {", capture)
        for field in ("first_name:", "last_name:", "student_id:", "phone:", "education_level:", "major:", "bio:", "avatar:"):
            with self.subTest(field=field):
                self.assertIn(field, capture)
        self.assertIn("theme: window.PTGTheme?.current?.() || chosenTheme", capture)
        self.assertIn('window.addEventListener("ptg:profile-theme-state"', ONLINE)
        self.assertIn("originalProfileState.theme = state.theme", ONLINE)
        self.assertGreaterEqual(ONLINE.count("originalProfileState = captureProfileState();"), 2)
        self.assertIn("originalProfileState = captureProfileState();\n        msg.textContent = \"تغییرات پروفایل ذخیره شد.\"", ONLINE)
        self.assertIn('msg.dataset.state = "saved"', ONLINE)
        self.assertIn('delete saveMessage.dataset.state', ONLINE)

    def test_player_game_hud_overrides_legacy_neon_important_rules(self):
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        self.assertIn("body #scr-game .hud", appearance)
        self.assertIn("background: var(--ptg-ui-surface) !important", appearance)
        self.assertIn("body #scr-game .hud .pill", appearance)
        self.assertIn("body #scr-game .counter .scr", appearance)
        self.assertIn("body #scr-game .hud::before", appearance)
        self.assertIn("body #scr-game .outstrip", appearance)
        self.assertIn("body #scr-game :is(.btn, .gback, .rnd)", appearance)

    def test_ready_and_result_actions_override_legacy_game_palette_important_rules(self):
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        self.assertIn('body[data-ptg-theme] #ov-ready #btn-go', QUIZ_CSS)
        self.assertIn('html[data-ptg-appearance] body #ov-ready #btn-go', appearance)
        self.assertIn('background: var(--ptg-ui-accent) !important', appearance)
        self.assertIn('body #ov-win .row .btn.ghost', appearance)

    def test_free_play_dialog_uses_shared_appearance_tokens(self):
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        self.assertIn("body #ptg-free-play-dialog", appearance)
        self.assertIn("background: var(--ptg-ui-surface)", appearance)
        self.assertIn("background: var(--ptg-ui-surface-2)", design)
        self.assertIn("color: var(--ptg-ui-on-accent)", design)
        self.assertNotIn("#ptg-free-play-dialog select", appearance)
        self.assertNotIn("#ptg-free-play-dialog select", FREE_PLAY_CSS)
        self.assertIn("--ptg-ui-overlay", appearance)
        self.assertIn("background: var(--ptg-ui-overlay)", appearance)

    def test_shared_lobby_controls_override_legacy_neon_important_rules(self):
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        self.assertIn("background: #10203a !important", POSTER_CSS)
        self.assertIn("background: var(--ptg-ui-surface) !important", appearance)
        self.assertIn("color: var(--ptg-ui-ink) !important", appearance)
        self.assertIn("outline: 2px solid var(--ptg-ui-focus) !important", appearance)

    def test_game_results_and_shield_counter_use_vector_icons(self):
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        self.assertIn('function setOutcomeIcon', QUIZ_CLIENT)
        self.assertIn('setOutcomeIcon("result-emblem-win", copy.icon)', QUIZ_CLIENT)
        self.assertIn('const title = `${copy.title} · ${gameName}`', QUIZ_CLIENT)
        self.assertNotIn(chr(0x1F3C6), QUIZ_CLIENT)
        self.assertIn('arrowBack:', ONLINE)
        self.assertIn('classList.toggle("ptg-shield-count", !!icon)', QUIZ_CLIENT)
        self.assertIn('.ptg-shield-count svg', appearance)

    def test_learning_coming_soon_card_has_no_dead_link_or_button(self):
        marker = '<section class="learning-preview learning-coming-soon"'
        start = ONLINE.index(marker)
        end = ONLINE.index("</section>", start) + len("</section>")
        parser = _Elements()
        parser.feed(ONLINE[start:end])
        tags = [tag for tag, _attrs in parser.elements]
        text = ONLINE[start:end]
        self.assertIn('id="learning-coming-title">یادگیری</h2>', text)
        self.assertIn('<span class="learning-soon" role="status">بخش آموزشی به‌زودی</span>', text)
        self.assertNotIn("a", tags)
        self.assertNotIn("button", tags)

    def test_lobby_uses_theme_aware_vector_emblems_and_compact_mobile_cards(self):
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        self.assertIn("const lobbyEmblemSvg = (name, variant = \"badge\") =>", ONLINE)
        self.assertIn("const LOBBY_EMBLEM_PLATES = {", ONLINE)
        for plate in ('contest: {', '"free-play": {', 'learning: {', 'leaderboard: {', 'badge: {', 'empty: {'):
            self.assertIn(plate, ONLINE)
        self.assertIn('<linearGradient id="${id}-shell"', ONLINE)
        self.assertIn('class="ptg-emblem-inner-line"', ONLINE)
        self.assertIn('class="ptg-emblem-ornament"', ONLINE)
        self.assertIn("const PTG_ARTWORK = Object.freeze({", ONLINE)
        for art in ('contest: `', 'freePlay: `', 'learning: `', 'leaderboard: `', 'badge: `', 'record: `', 'emptyBoard: `', 'emptyBadges: `', 'emptyRecords: `'):
            self.assertIn(art, ONLINE)
        self.assertIn('ptgArtworkSvg("contest")', ONLINE)
        self.assertIn('robotSvg("ptg-robot-free-play", { pose: "gamepad", prop: "gamepad", section: "free-play" })', ONLINE)
        self.assertIn('robotSvg("ptg-robot-learning", { pose: "think", prop: "book", section: "learning" })', ONLINE)
        self.assertIn('ptgArtworkSvg("learning")', ONLINE)
        self.assertIn('ptgArtworkSvg("leaderboard")', ONLINE)
        self.assertIn('ptgArtworkSvg("emptyBoard")', ONLINE)
        self.assertIn('ptg-image-artwork ptg-profile-game-artwork', ONLINE)
        self.assertIn('window.PTGArtworkMarkup?.(mode,', ONLINE)
        self.assertNotIn('GAME_BADGE_ICONS', ONLINE)
        self.assertIn('robotSvg("ptg-robot-empty ptg-robot-empty-records"', ONLINE)
        self.assertIn('robotSvg("ptg-robot-empty ptg-robot-empty-badges"', ONLINE)
        self.assertIn("window.PTGLobbyEmblemSvg = lobbyEmblemSvg;", ONLINE)
        self.assertNotIn("window.PTGLobbyEmblemSvg(", ONLINE)
        self.assertIn("--ptg-ui-accent-soft", appearance)
        design = (ROOT / "src/design-pass.css").read_text(encoding="utf-8")
        self.assertIn(".ptg-artwork .pta-node", design)
        self.assertIn("#scr-setup.lobby-active .lobby-side-cards", design)
        self.assertIn("--pf-avatar-columns-mobile", design)
        self.assertIn("grid-template-columns: repeat(var(--pf-avatar-columns-mobile, 3)", design)
        self.assertIn("flex: 1 0 auto;", design)
        self.assertIn("position: fixed;", appearance)
        self.assertIn("animation: none !important;", appearance)
        self.assertIn("mask-image: url(\"data:image/svg+xml", appearance)
        self.assertIn(".lobby-main::before", appearance)
        self.assertIn("grid-template-columns: minmax(0, 1fr)", appearance)
        self.assertIn("width: min(100%, 142px)", appearance)
        self.assertIn("@media (max-width: 420px)", appearance)
        self.assertIn(".pf-theme-picker-slot .ptg-theme-picker > .ptg-theme-label", appearance)
        self.assertIn("overflow-wrap: anywhere", appearance)
        self.assertNotIn(chr(0x1F3C6), ONLINE)

    def test_lobby_card_hover_and_focus_are_layout_invariant(self):
        marker = "/* Lobby cards: feedback is paint-only, with layout space reserved at rest. */"
        self.assertIn(marker, DESIGN_CORRECTION_CSS)
        self.assertIn(marker, PUBLIC_HTML)
        interaction_css = DESIGN_CORRECTION_CSS.split(marker, 1)[1]
        self.assertIn("@media (hover: hover) and (pointer: fine)", interaction_css)
        self.assertIn(":has(:focus-visible)", interaction_css)
        self.assertIn("transition: box-shadow 190ms ease, border-color 190ms ease, background-color 190ms ease !important;", interaction_css)
        self.assertIn("0 15px 34px", interaction_css)
        self.assertIn("border-color:", interaction_css)
        self.assertIn("background-color:", interaction_css)
        self.assertNotIn("border-width:", interaction_css)
        self.assertNotIn("padding:", interaction_css)
        self.assertNotIn("translateY(", interaction_css)
        self.assertIn('robot.closest("#today-card, .learning-preview")', MASCOT)
        self.assertIn('hoverTarget.matches(":hover")', MASCOT)
        self.assertNotIn("translateY(-2px)", FREE_PLAY_CSS)
        self.assertNotIn("transition:transform", FREE_PLAY_CSS)
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        practice_hover = appearance[appearance.index(".practice-preview .practice-action:hover"):appearance.index(".learning-coming-soon .learning-soon", appearance.index(".practice-preview .practice-action:hover"))]
        self.assertNotIn("transform:", practice_hover)

    def test_profile_logout_requires_custom_confirmation_before_clearing_session(self):
        start = ONLINE.index('el.querySelector("#pf-logout").onclick')
        end = ONLINE.index("const d = await fetchProfile();", start)
        handler = ONLINE[start:end]
        self.assertIn("window.PTGDialog?.confirm", handler)
        self.assertLess(handler.index("if (!accepted) return"), handler.index("window.PTG_API.clearPlayer()"))
        self.assertIn('title: "تأیید خروج"', handler)

    def test_practice_choice_modes_resume_and_keep_their_scores_separate(self):
        self.assertIn("function isPracticeChoiceMode(mode)", QUIZ_CLIENT)
        self.assertIn("if (isPracticeChoiceMode(Q.game.mode)) return renderChoices()", QUIZ_CLIENT)
        self.assertIn("restoreUiState(payload.ui_state || {})", QUIZ_CLIENT)
        self.assertIn('freePlayResume()', ONLINE)
        self.assertIn('PRACTICE_TOKEN_KEY = "ptg.practiceToken"', ONLINE)
        self.assertIn('id="ptg-free-play-lang-wrap" class="ptg-free-play-chip-field" disabled hidden', ONLINE)
        self.assertIn('id="ptg-free-play-level-wrap" class="ptg-free-play-chip-field" disabled', ONLINE)
        self.assertIn('const languageOptions = catalog.languages.map(language => ({', ONLINE)
        self.assertIn('freePlayStart({ mode, lang, level })', ONLINE)
        self.assertIn('languageWrap.hidden = !usesLanguage;', ONLINE)
        self.assertIn('Q.practice ? "—" : "×1"', QUIZ_CLIENT)
        self.assertIn('const returnTarget = Q.practice ? "btn-open-free-play" : "btn-play-now"', QUIZ_CLIENT)
        self.assertIn("بازگشت به خانه", QUIZ_CLIENT)
        self.assertIn("امتیاز تمرین", ONLINE)
        self.assertIn("امتیاز، رتبه یا جدول مسابقه جمع نمی‌شوند", ONLINE)
        self.assertIn("در جدول مسابقه ثبت نمی‌شود", QUIZ_CLIENT)

    def test_multiple_choice_feedback_shows_practice_penalty_and_remaining_contest_shields(self):
        submit = QUIZ_CLIENT[QUIZ_CLIENT.index("async function submitChoice(id)"):QUIZ_CLIENT.index("async function presentFinishedResult(")]
        self.assertIn("result.mistake_penalty", submit)
        self.assertIn("جریمهٔ تمرین: −${fa(practicePenalty)} امتیاز", submit)
        self.assertIn("امتیاز فعلی: ${fa(Q.serverScore)}", submit)
        self.assertIn("یک شیلد کم شد و ${fa(Q.shields)} شیلد باقی ماند", submit)
        self.assertIn("شیلدی باقی نمانده است و این دور باخت می‌شود", submit)
        self.assertIn("_FREE_PLAY_MULTIPLE_CHOICE_MODES", SERVER)
        self.assertIn("_FREE_PLAY_CHOICE_PENALTY_PER_MISTAKE = 25", SERVER)
        self.assertIn('"mistake_penalty": mistake_penalty', SERVER)
        self.assertIn("penalty = min(_FREE_PLAY_CHOICE_MAX_WRONG_CHOICES * penalty_per_mistake", SERVER)
        self.assertIn("else:\n        penalty = min(25 * level, mistake_count * 5)", SERVER)

    def test_public_site_settings_and_contest_board_use_fresh_server_data(self):
        self.assertIn('const site = await api("/api/site", null, "GET").catch(() => null);', ONLINE)
        self.assertIn("applySiteSettings(site);", ONLINE)
        self.assertIn("signupTab.hidden = site.registration_open === false", ONLINE)
        self.assertIn('async function leaderboard()', ONLINE)
        self.assertIn('async function refreshBoard()', ONLINE)
        self.assertIn("const rows = await leaderboard();", ONLINE)
        self.assertIn("board.onclick = refreshBoard;", ONLINE)
        self.assertIn('cache: "no-store"', ONLINE)

    def test_leaderboard_podium_rows_and_header_brand_stay_presentation_only_and_theme_aware(self):
        board = ONLINE[ONLINE.index("async function refreshBoard()"):ONLINE.index("/* ---------------- فرم خصوصیِ بازخورد")]
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        self.assertIn('const rows = await leaderboard();', board)
        self.assertIn("rows.slice(0, 3).forEach", board)
        self.assertIn('podium.dataset.count = String(Math.min(rows.length, 3));', board)
        self.assertIn("rows.slice(3).forEach", board)
        self.assertIn('entry.dataset.rank = String(rankValue);', board)
        self.assertIn("faNumber(offset + 4)", board)
        self.assertIn("rank.className = \"rank-podium-rank rank-number\"", board)
        self.assertIn("scoreValue.className = \"rank-podium-score\"", board)
        self.assertIn("gamesValue.className = \"rank-podium-games-value\"", board)
        self.assertNotIn("rows.sort(", board)
        self.assertIn("width: min(980px, 100%) !important;", design)
        self.assertIn("min-height: 238px;", design)
        self.assertIn(".rank-podium[data-count=\"2\"]", design)
        self.assertIn("font-variant-numeric: lining-nums tabular-nums;", design)
        self.assertIn("color: var(--ptg-ui-accent-strong);", design)
        self.assertIn("@media (min-width: 761px)", design)
        self.assertIn("@media (min-width: 761px) and (max-width: 1050px)", design)
        self.assertIn("grid-template-columns: repeat(3, minmax(0, 1fr));", design)
        self.assertIn("transform: translate(-50%, -50%);", design)
        self.assertIn(".lobby-brand:focus-visible", design)
        self.assertIn("var(--ptg-ui-focus)", design)
        self.assertIn("animation: ptg-header-mascot-float 5.8s ease-in-out infinite !important;", design)
        self.assertIn("@media (prefers-reduced-motion: reduce)", design)

    def test_standalone_organizer_has_its_own_confirmation_and_prompt_fallback(self):
        self.assertIn("function standaloneAdminDialog(kind, message, value = '', options = {})", ADMIN_JS)
        self.assertIn("standaloneAdminDialog('confirm', message, '', options)", ADMIN_JS)
        self.assertIn("standaloneAdminDialog('prompt', message, value, options)", ADMIN_JS)
        self.assertIn("dialog.showModal()", ADMIN_JS)
        admin_css = (ROOT / "src/admin.css").read_text(encoding="utf-8")
        self.assertIn(".admin-confirm-dialog::backdrop", admin_css)
        self.assertIn(".admin-confirm-input[hidden]{display:none}", admin_css)

    def test_destructive_admin_confirmations_identify_the_affected_record(self):
        self.assertIn("REWARD_PLAYER_NAME = String(playerName || 'بازیکن')", ADMIN_JS)
        self.assertIn("جایزهٔ «${rewardTitle}» از پروفایل «${REWARD_PLAYER_NAME}»", ADMIN_JS)
        self.assertIn("جایزهٔ «${reward.title}» برای «${reward.player_name || 'بازیکن'}»", ADMIN_JS)
        self.assertIn("پیام بازخوردِ «${feedbackButton.dataset.feedbackName || 'ناشناس'}»", ADMIN_JS)
        self.assertIn("نتیجهٔ #${fmt(scoreId)} برای «${resultButton.dataset.resultName || 'بازیکن'}»", ADMIN_JS)
        self.assertIn("حساب «${playerName}» (#${fmt(pid)})", ADMIN_JS)
        self.assertIn("title: 'حذف حساب بازیکن'", ADMIN_JS)

    def test_each_result_edit_starts_with_a_fresh_audit_reason(self):
        self.assertIn("$('#result-edit-reason').value = '';", ADMIN_JS)
        self.assertIn("inlineSaveStatus('result-edit-status', 'idle', 'برای هر اصلاح، دلیل تازه‌ای ثبت کن.');", ADMIN_JS)

    def test_sortlive_direction_tree_connectors_and_responsive_rules_are_present(self):
        self.assertIn('bars.dir = "ltr"', QUIZ_CLIENT)
        self.assertIn("آرایه را از چپ به راست صعودی مرتب کن", QUIZ_CLIENT)
        self.assertIn('createElementNS("http://www.w3.org/2000/svg", "line")', QUIZ_CLIENT)
        self.assertIn('"q-node q-tree-node"', QUIZ_CLIENT)
        self.assertIn("html body #ptg-quiz .q-tree-node:hover", POSTER_CSS)
        self.assertIn("html body #ptg-quiz .q-tree-node:active", POSTER_CSS)
        self.assertIn("border-radius:50%", QUIZ_CSS)
        self.assertRegex(FREE_PLAY_CSS, r"@media\s*\(max-width:\s*520px\)")
        self.assertRegex(POSTER_CSS, r"@media\s*\(max-width:\s*700px\)")
        self.assertIn("pf-practice-record-list{grid-template-columns:1fr", POSTER_CSS)

    def test_finish_result_is_recoverable_after_reload_and_lost_response(self):
        self.assertIn('PENDING_FINISH_KEY = "ptg.finishPending"', ONLINE)
        self.assertIn('writePendingFinish({ kind: "contest"', ONLINE)
        self.assertIn('writePendingFinish({ kind: "practice"', ONLINE)
        self.assertIn("async function recoverPendingFinish()", ONLINE)
        self.assertIn("function acknowledgeFinish()", ONLINE)
        self.assertIn("/api/round-result?round_id=", ONLINE)
        self.assertIn("preserveRecoverableGame: true", ONLINE)
        self.assertIn("needsAccountSwitch", ONLINE)
        self.assertIn("recoverPendingFinish()", ONLINE[ONLINE.index("async function boot2()"):])
        self.assertIn("resumeFinishedResult", QUIZ_CLIENT)
        self.assertIn("showPendingFinishRecovery", QUIZ_CLIENT)
        self.assertIn("await window.PTG_API.acknowledgeFinish?.()", QUIZ_CLIENT)
        self.assertIn("result?.recoverable", QUIZ_CLIENT)

    def test_free_play_catalog_has_explicit_retry_and_request_race_guard(self):
        self.assertIn("async function loadFreePlayCatalog(dialog)", ONLINE)
        self.assertIn('id="ptg-free-play-retry"', ONLINE)
        self.assertIn('dialog.querySelector("#ptg-free-play-retry").onclick', ONLINE)
        self.assertIn("requestId !== dialog._ptgCatalogRequestId", ONLINE)
        self.assertIn("attempt < 2", ONLINE)
        self.assertIn("#ptg-free-play-retry[hidden]{display:none!important}", FREE_PLAY_CSS)

    def test_free_play_language_and_level_use_wrapping_theme_aware_keyboard_chips(self):
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        dialog = ONLINE[ONLINE.index("function freePlayDialog() {"):ONLINE.index("async function loadFreePlayCatalog(dialog)")]
        self.assertNotIn("<select", dialog.lower())
        self.assertNotIn("data-ptg-choice", dialog)
        self.assertIn('id="ptg-free-play-lang-wrap" class="ptg-free-play-chip-field" disabled hidden', dialog)
        self.assertIn('id="ptg-free-play-level-wrap" class="ptg-free-play-chip-field" disabled', dialog)
        self.assertIn('role="radiogroup"', dialog)
        self.assertIn('radio.type = "radio";', ONLINE)
        self.assertIn('radio.name = group.id;', ONLINE)
        self.assertIn('radio.checked = option.value === selectedValue;', ONLINE)
        self.assertIn('radio.id = `${group.id}-option-${index + 1}`;', ONLINE)
        self.assertIn('const languageOptions = catalog.languages.map(language => ({', ONLINE)
        self.assertIn('const previousLanguage = langGroup.querySelector(\'input[type="radio"]:checked\')?.value || "";', ONLINE)
        self.assertIn('const previousLevel = levelGroup.querySelector(\'input[type="radio"]:checked\')?.value || "";', ONLINE)
        self.assertIn('const selectedLanguage = languageOptions.some(option => option.value === previousLanguage)', ONLINE)
        self.assertIn('const selectedLevel = levelOptions.some(option => option.value === previousLevel)', ONLINE)
        self.assertIn('const nextGroup = languageWrap.hidden ? levelGroup : languageGroup;', ONLINE)
        self.assertIn('nextGroup.querySelector(\'input[type="radio"]:checked\')', ONLINE)
        self.assertIn('const levelOptions = catalog.levels.map(level => ({', ONLINE)
        self.assertIn('value: String(level.value),', ONLINE)
        self.assertIn('name: String(level.name || level.value),', ONLINE)
        self.assertIn("flex-wrap: wrap;", design)
        self.assertIn("align-content: start;", design)
        self.assertIn("align-items: flex-start;", design)
        self.assertIn("min-height: 44px;", design)
        self.assertIn('input[type="radio"]:checked + span', design)
        self.assertIn('input[type="radio"]:focus-visible + span', design)
        self.assertIn("background: var(--ptg-ui-accent-strong);", design)
        self.assertIn("color: var(--ptg-ui-on-accent);", design)
        self.assertIn("background: var(--ptg-ui-surface-2);", design)

    def test_free_play_picker_keeps_all_games_scrollable_accessible_and_in_viewport(self):
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        self.assertIn('id="ptg-free-play-mode-trigger"', ONLINE)
        self.assertIn('role="listbox" tabindex="0"', ONLINE)
        self.assertIn('aria-haspopup="listbox" aria-expanded="false"', ONLINE)
        self.assertIn('id="ptg-free-play-scroll-hint"', ONLINE)
        self.assertIn('id="ptg-free-play-scroll-track"', ONLINE)
        self.assertIn('aria-posinset', ONLINE)
        self.assertIn('aria-setsize', ONLINE)
        self.assertIn('event.key === "PageDown" || event.key === "PageUp"', ONLINE)
        self.assertIn('scrollIntoView({ block: "nearest" })', ONLINE)
        self.assertIn('modeList.replaceChildren(...listGroups.values())', ONLINE)
        self.assertNotIn('modeSelect.replaceChildren(...nativeGroups.values())', ONLINE)
        self.assertIn('const modeStillAvailable = catalog.games.some(game => String(game.mode) === previousMode);', ONLINE)
        self.assertIn('modeSelect.value = modeStillAvailable ? previousMode : String(catalog.games[0]?.mode || "");', ONLINE)
        self.assertIn('modeTrigger.disabled = !catalog.games.length', ONLINE)
        self.assertIn('closeGamePicker(true);', ONLINE)
        self.assertIn('if (!dialog.querySelector(".ptg-free-play-picker").contains(event.target)) closeGamePicker();', ONLINE)
        self.assertIn('max-height: min(90dvh, 820px);', design)
        self.assertIn('max-height: min(25dvh, 202px);', design)
        self.assertIn('.ptg-free-play-scroll-track > span', design)
        self.assertIn('.ptg-free-play-picker-list {', design)
        self.assertIn('overflow-y: auto;', design)
        self.assertIn('const atEnd = modeList.scrollTop > 2 && maxScroll - modeList.scrollTop <= 10;', ONLINE)
        picker_open = ONLINE[ONLINE.index("const openGamePicker = () => {"):ONLINE.index("const selectGame = (row) =>", ONLINE.index("const openGamePicker = () => {"))]
        self.assertIn("modeList.scrollTop = 0;", picker_open)
        self.assertIn("setActiveChoice(selectedIndex >= 0 ? selectedIndex : 0);", picker_open)
        self.assertIn('else if (event.key === "End") setActiveChoice(optionRows().length - 1);', ONLINE)

    def test_tree_clicks_lock_until_the_server_grades_each_step(self):
        start = QUIZ_CLIENT.index("async function chooseTreeNode(id)")
        end = QUIZ_CLIENT.index("/* ---------- بازی ۶: شبیه‌سازی پشته ---------- */", start)
        handler = QUIZ_CLIENT[start:end]
        self.assertIn("if (Q.busy || !Q.running) return;", handler)
        self.assertLess(handler.index("const pendingCheck = report(response);"), handler.index("renderMode();"))
        self.assertLess(handler.index("renderMode();"), handler.index("const result = await pendingCheck;"))

    def test_wrong_simulation_answers_keep_verified_state_and_practice_can_retry(self):
        graph = QUIZ_CLIENT[QUIZ_CLIENT.index("async function chooseGraphNode(id)"):QUIZ_CLIENT.index("/* ---------- بازی ۵: پیمایش درخت ---------- */")]
        self.assertIn("const previousPath = path.slice();", graph)
        self.assertIn("Q.graph.path = previousPath;", graph)
        self.assertIn("مسیر درست تا اینجا حفظ شد", graph)

        stack = QUIZ_CLIENT[QUIZ_CLIENT.index("async function chooseStackValue(value)"):QUIZ_CLIENT.index("/* ---------- بازی ۷: جایگزینی صفحه‌ها ---------- */")]
        self.assertIn("const previous = { opAt: Q.stack.opAt, values: Q.stack.values.slice(), output: Q.stack.output.slice() };", stack)
        self.assertIn("Q.stack = previous;", stack)
        self.assertIn("عملیات درست قبلی حفظ شد", stack)

        paging = QUIZ_CLIENT[QUIZ_CLIENT.index("async function choosePageVictim(victim)"):QUIZ_CLIENT.index("async function continuePaging(")]
        self.assertIn("const previous = { at: Q.page.at, frames: Q.page.frames.slice(), fifo: Q.page.fifo.slice(), victims: Q.page.victims.slice() };", paging)
        self.assertIn("Q.page = previous;", paging)
        self.assertIn("انتخاب‌های درست قبلی حفظ شدند", paging)

        konigsberg = QUIZ_CLIENT[QUIZ_CLIENT.index("async function submitKonigsberg()"):QUIZ_CLIENT.index("/* ---------- بازی ۱۳: زمان‌بندی وزن‌دار ---------- */")]
        self.assertIn("return wrongAction(response, null,", konigsberg)
        self.assertNotIn('finishRound(response, true, "mistake")', konigsberg)
        self.assertIn("گره‌های با درجهٔ فرد یا امکان وجود مسیر اویلری درست تشخیص داده نشده است", konigsberg)

        wrong_action = QUIZ_CLIENT[QUIZ_CLIENT.index("async function wrongAction(response"):QUIZ_CLIENT.index("async function submitChoice(")]
        practice = wrong_action[wrong_action.index("if (Q.practice) {"):wrong_action.index("if (Q.serverExhausted")]
        self.assertIn("await persistUiState();", practice)
        self.assertIn("renderMode(); updateHud();", practice)
        self.assertNotIn("finishRound(", practice)

    def test_entry_and_admin_assets_have_cache_protection(self):
        self.assertIn("_ADMIN_CSS_URL = \"/admin.css?v=\" + hashlib.sha256", ADMIN_API)
        self.assertIn("_ADMIN_JS_URL = \"/admin.js?v=\" + hashlib.sha256", ADMIN_API)
        self.assertIn('self.send_header("Cache-Control", "public, max-age=120" if cacheable else "no-store")', SERVER)
        badge_css_version = hashlib.sha256(PROFILE_BADGE_CSS.encode("utf-8")).hexdigest()[:12]
        self.assertIn(f'href="/profile-badges.css?v={badge_css_version}"', PUBLIC_HTML)
        self.assertEqual((ROOT / "public/profile-badges.css").read_text(encoding="utf-8"), PROFILE_BADGE_CSS)
        self.assertIn('profile_badge_css_version = hashlib.sha256(profile_badge_css.encode("utf-8")).hexdigest()[:12]', BUILD)
        self.assertIn('href="/profile-badges.css?v={profile_badge_css_version}"', BUILD)
        self.assertIn('if p == "/profile-badges.css":', SERVER)
        self.assertIn('return self._send(200, css.read_bytes(), "text/css; charset=utf-8")', SERVER)
        self.assertIn('id="ptg-boot-screen"', BUILD)
        self.assertIn("html = html.replace(\"<body>\", '<body class=\"auth-pending\">' + boot_screen, 1)", BUILD)
        self.assertIn('document.body?.classList.remove("auth-pending")', ONLINE)

    def test_stage_game_selection_is_dynamic_ordered_and_warns_for_result_affecting_changes(self):
        self.assertNotIn("FIXED_GAMES", ADMIN_JS)
        self.assertIn("function selectedStageGames()", ADMIN_JS)
        self.assertIn("[GAME_ORDER[index], GAME_ORDER[other]]", ADMIN_JS)
        self.assertIn('data-game-move="up"', ADMIN_JS)
        self.assertIn("'games', 'time', 'shields', 'bonus', 'lang', 'level', 'auto', 'start_at', 'end_at'", ADMIN_JS)
        self.assertIn("stageResultsWouldBeAffected(savedForm, formBody)", ADMIN_JS)
        self.assertIn("Number(STAGE_PROGRESS.results) > 0", ADMIN_JS)
        self.assertIn("تغییر بازی‌ها یا ترتیب آن‌ها، زمان، تعداد شیلد، پاداش زمانی، زبان، سطح دشواری یا بازهٔ زمان‌بندی", ADMIN_JS)
        self.assertIn("ممکن است نتایج این مرحله را ناعادلانه یا ناسازگار کند", ADMIN_JS)
        self.assertIn("if (!accepted) {\n      updateStageSaveStatus();\n      return;", ADMIN_JS)
        self.assertIn("confirm_progress_change", ADMIN_JS)
        self.assertIn("const selectedRows = GAME_ORDER.map((mode) => rowsByMode.get(mode)).filter(Boolean);", ADMIN_JS)
        self.assertIn("picker.appendChild(fragment);", ADMIN_JS)
        self.assertIn("#${fmt(index + 1)}", ADMIN_JS)
        self.assertIn("state.save_active_stage(", ADMIN_API)
        save_stage = STATE[STATE.index("def save_active_stage("):STATE.index("# ---------------- ادمین", STATE.index("def save_active_stage("))]
        self.assertIn('if progress["results"] and not confirm_progress_change:', save_stage)
        self.assertIn("این مرحله {progress['results']} نتیجهٔ ثبت‌شده دارد", save_stage)
        self.assertNotIn('if progress["results"] or progress["rounds"]:', save_stage)
        self.assertIn('id="stage-editor" hidden', ADMIN_API)
        for field in ("lang", "level", "time", "shields", "bonus"):
            self.assertIn(f'id="f-{field}"', ADMIN_API)
            self.assertIn(f"{field}: ", ADMIN_JS[ADMIN_JS.index("function stageFormBody()"):ADMIN_JS.index("function settingsFormBody()")])
        self.assertIn('id="btn-open"', ADMIN_API)
        self.assertIn('id="btn-close"', ADMIN_API)
        self.assertIn("$('#btn-open').onclick = () => stageAction('open');", ADMIN_JS)
        self.assertIn("stageAction('close')", ADMIN_JS)
        self.assertIn('if "open" in b:', ADMIN_API)
        self.assertIn('"lang": v["lang"], "level": v["level"], "time": v["time"]', ADMIN_API)
        self.assertIn('"shields": v["shields"], "bonus": v["bonus"]', ADMIN_API)
        self.assertIn("@media(max-width:520px){.game-checks{grid-template-columns:1fr 1fr;", ADMIN_CSS)
        self.assertIn("#ptg-admin-root #panel .game-checks{grid-template-columns:1fr}", ADMIN_CSS)

    def test_finished_games_render_final_board_and_lobby_clears_stale_round_ui(self):
        finished = QUIZ_CLIENT[QUIZ_CLIENT.index("async function presentFinishedResult("):QUIZ_CLIENT.index("async function resumeFinishedResult(")]
        self.assertIn("Q.serverScore = Math.max(0, finalScore);", finished)
        self.assertIn("Q.serverFixed = Math.max(0, finalFixed);", finished)
        self.assertLess(finished.index("renderMode();"), finished.index("updateHud();"))
        self.assertIn("Q.root.inert = true;", finished)
        self.assertIn('const direction = isCodeAnswer ? "ltr" : /[\\u0590-\\u08FF]/.test(firstStrong) ? "rtl" : "ltr";', QUIZ_CLIENT)
        self.assertIn('const isCodeAnswer = Q.game?.mode === "sort";', QUIZ_CLIENT)
        self.assertIn("winOutput.style.direction = direction;", QUIZ_CLIENT)
        self.assertIn('loseOutput.dir = "ltr";', QUIZ_CLIENT)
        self.assertIn('#ov-win #win-output[dir="rtl"]{direction:rtl!important;unicode-bidi:plaintext!important;text-align:right!important}', POSTER_CSS)
        self.assertIn("function clearRoundDisplay()", QUIZ_CLIENT)
        self.assertIn("ROUND_STATE_KEYS.forEach((key) => { delete Q[key]; });", QUIZ_CLIENT)
        self.assertIn("clearRoundSurfaces();", QUIZ_CLIENT)
        self.assertIn("clearReturnedRoundDisplay();", ONLINE)
        self.assertIn("if (Number.isFinite(finalScore)) S.score = Math.max(0, finalScore);", ONLINE)
        self.assertIn("if (Number.isFinite(finalFixed)) S.fixed = Math.max(0, finalFixed);", ONLINE)

    def test_sort_answer_code_is_explicitly_ltr_and_readable_in_result_dialogs(self):
        self.assertIn('id="win-code-wrap" dir="ltr"', BASE_HTML)
        self.assertIn('id="win-code" dir="ltr"', BASE_HTML)
        self.assertIn('id="lose-code" dir="ltr"', BASE_HTML)
        self.assertIn('winOutput.dataset.code = String(isCodeAnswer);', QUIZ_CLIENT)
        self.assertIn('loseOutput.dataset.code = String(isCodeAnswer);', QUIZ_CLIENT)
        for selector in (
            '#ov-win #win-output[data-code="true"]',
            '#ov-lose #lose-output[data-code="true"]',
            "#ov-win #win-code-wrap",
            "#ov-win #win-code",
            "#ov-lose #lose-code",
        ):
            self.assertIn(selector, POSTER_CSS)
        self.assertIn("direction:ltr!important;text-align:left!important;unicode-bidi:isolate!important", POSTER_CSS)
        self.assertIn('font-family:"Vazir Code","VC Local",ui-monospace', POSTER_CSS)
        self.assertIn("font-size:clamp(12px,1vw,15px)!important", POSTER_CSS)
        self.assertIn("white-space:pre-wrap!important;overflow-wrap:anywhere!important", POSTER_CSS)

    def test_player_ready_screen_and_in_game_header_share_round_shield_applicability(self):
        for element in ("ready-time", "ready-shields"):
            self.assertIn(f'id="{element}"', BASE_HTML)
        self.assertNotIn('id="ready-bonus"', BASE_HTML)
        self.assertIn("ready-limits ready-mode-hint", BASE_HTML)
        self.assertIn('id="hud-shields">—', BASE_HTML)
        self.assertIn("function shieldsApplyToRound(payload)", QUIZ_CLIENT)
        self.assertIn("return payload?.shields_applicable === true", QUIZ_CLIENT)
        self.assertIn("Q.shieldsApplicable = shieldsApplyToRound(payload)", QUIZ_CLIENT)
        self.assertIn('setText("ready-time", payload.practice', QUIZ_CLIENT)
        self.assertIn('setText("ready-shields", payload.practice', QUIZ_CLIENT)
        self.assertIn('shieldsApplicable ? `${fa(visibleShields)} سپر` : "در این بازی کاربرد ندارد"', QUIZ_CLIENT)
        self.assertIn('else if (Q.shieldsApplicable)', QUIZ_CLIENT)
        self.assertIn('window.PTGIcon?.("shield")', QUIZ_CLIENT)
        self.assertIn('shieldsValue.classList.toggle("ptg-shield-count", !!icon)', QUIZ_CLIENT)
        self.assertIn('started.shields_applicable === "boolean"', QUIZ_CLIENT)
        self.assertIn('payload.practice ? "ندارد"', QUIZ_CLIENT)
        self.assertIn("const resumedSeconds = payload.resumed ? payload.progress?.remaining : null", QUIZ_CLIENT)

    def test_contest_result_explains_base_time_and_shield_score_components(self):
        for result_id in ("win-score-breakdown", "lose-score-breakdown"):
            self.assertIn(f'id="{result_id}" aria-label="ریز امتیاز مسابقه" hidden', BASE_HTML)
        for part in ("base", "time", "shield", "total", "note"):
            self.assertGreaterEqual(BASE_HTML.count(f'data-score-part="{part}"'), 2)
        self.assertIn("def score_breakdown(", (ROOT / "src/antifraud.py").read_text(encoding="utf-8"))
        self.assertIn("score_breakdown = antifraud.score_breakdown(", SERVER)
        self.assertIn('"score_breakdown": score_breakdown', SERVER)
        self.assertIn("function renderScoreBreakdown(result)", QUIZ_CLIENT)
        self.assertIn("renderScoreBreakdown(result);", QUIZ_CLIENT)
        self.assertIn("breakdown.shields_exhausted", QUIZ_CLIENT)
        self.assertIn("شیلد/خطا", QUIZ_CLIENT)
        self.assertIn("#ov-win .score-breakdown-list", POSTER_CSS)
        self.assertIn("#ov-lose .score-breakdown-list", POSTER_CSS)
        self.assertIn("#ov-win .score-breakdown,#ov-lose .score-breakdown", POSTER_CSS)

    def test_ready_dialog_hides_questions_until_start_and_uses_practice_copy(self):
        ready_screen = QUIZ_CLIENT[QUIZ_CLIENT.index("function setReadyScreen(payload) {"):QUIZ_CLIENT.index("function focusReadyStart() {")]
        self.assertIn('setText("ready-title", payload.practice ? "برای شروع بازی تمرینی آماده‌ای؟"', ready_screen)
        self.assertNotIn("game.prompt", ready_screen)
        self.assertNotIn("game.data", ready_screen)
        self.assertIn("READY_RULES[game.mode]", ready_screen)
        self.assertIn('setText("ready-start-hint", payload.practice', ready_screen)
        self.assertIn('outputBlock.hidden = true;', ready_screen)
        self.assertIn('readyOutput.textContent = "";', ready_screen)
        self.assertIn('go.innerHTML = `${payload.practice ? "شروع بازی تمرینی"', ready_screen)

        ready_markup = BASE_HTML[BASE_HTML.index('<div class="overlay" id="ov-ready"'):BASE_HTML.index('<div class="overlay" id="ov-win"')]
        self.assertIn('id="ready-output-block" hidden', ready_markup)
        self.assertIn('id="ready-start-hint"', ready_markup)
        self.assertNotIn("زبان:", ready_markup)
        self.assertNotIn("واحدها:", ready_markup)
        self.assertNotIn("پاداش پیشرفت:", ready_markup)

        self.assertIn('game.pop("data", None)', SERVER)
        self.assertIn('game.pop("prompt", None)', SERVER)
        self.assertIn('if key not in {"data", "prompt", "title"}', SERVER)
        legacy_start = ONLINE[ONLINE.index('const legacyGoButton = document.getElementById("btn-go");'):
                              ONLINE.index('// بازیکن نباید درست‌بودن پاسخ را از دادهٔ محلی حدس بزند')]
        self.assertLess(legacy_start.index("legacyGoHandler.call"), legacy_start.index("applyModeLayout()"))
        self.assertIn('element.hidden = false; element.style.removeProperty("display");', legacy_start)
        legacy_ready = ONLINE[ONLINE.index('window.newRound = async function (keepSameVolunteer) {'):
                             ONLINE.index('show("scr-game");', ONLINE.index('window.newRound = async function (keepSameVolunteer) {'))]
        self.assertNotIn("renderBoard()", legacy_ready)
        self.assertNotIn("renderPredict()", legacy_ready)
        self.assertNotIn("applyModeLayout()", legacy_ready)
        self.assertIn('outBlock.hidden = true;', legacy_ready)
        self.assertIn('$("ready-time").textContent = isPractice ? "بدون محدودیت"', legacy_ready)
        self.assertIn('$("ready-shields").textContent = isPractice ? "ندارد"', legacy_ready)
        self.assertIn('$("ready-output").textContent = ""', legacy_ready)
        self.assertIn('element.hidden = true; element.style.setProperty("display", "none", "important")', legacy_ready)
        self.assertIn('$("out-strip-txt").textContent = ""', legacy_ready)

        self.assertIn('const canShowQuestion = !!payload.started && !!Q.game.data', QUIZ_CLIENT)
        self.assertIn('Q.root.hidden = !canShowQuestion;', QUIZ_CLIENT)
        self.assertIn('Q.root.style.display = canShowQuestion ? "" : "none";', QUIZ_CLIENT)
        self.assertIn('element.style.setProperty("display", "none", "important")', QUIZ_CLIENT)
        start_ready = QUIZ_CLIENT[QUIZ_CLIENT.index("async function startFromReady() {"):QUIZ_CLIENT.index("async function report(response)")]
        self.assertIn('Q.root.hidden = false; Q.root.style.display = "";', start_ready)
        self.assertLess(start_ready.index('Q.root.hidden = false;'), start_ready.index("renderMode();"))

    def test_participant_reset_is_disabled_during_open_stage_in_ui_and_database(self):
        self.assertIn('id="btn-purge-participants" class="btn danger sm" title=', ADMIN_API)
        self.assertIn("PURGE_CONTEST_OPEN", ADMIN_JS)
        self.assertIn("refreshPurgeAvailability()", ADMIN_JS)
        self.assertIn("renderPurgeAvailabilityNotice()", ADMIN_JS)
        self.assertIn("confirmation: purgeInput.value", ADMIN_JS)
        self.assertIn("if _active_is_open(cfg):", STATE)
        self.assertIn('if deleted is None:', ADMIN_API)
        self.assertIn("return h._fail(\"برای پاک‌سازی، ابتدا مسابقهٔ فعال را ببند\", 409)", ADMIN_API)

    def test_results_label_real_ids_and_distinguish_remaining_time_from_duration(self):
        self.assertIn("<th>شناسه</th>", ADMIN_API)
        self.assertIn("<th>زمان باقی‌مانده</th><th>مدت بازی</th>", ADMIN_API)
        self.assertIn('data-label="شناسه">${fmt(r.id)}', ADMIN_JS)
        self.assertIn("data-label=\"مدت بازی\"", ADMIN_JS)
        self.assertIn("s.time_left, s.duration_ms", STATE)
        self.assertIn("بهترین امتیاز یک بازی", ONLINE)
        self.assertNotIn("بهترین امتیاز مسابقه", ONLINE)

    def test_admin_duration_and_dashboard_zero_formatting_stay_finite_and_legible(self):
        self.assertIn("const formatDuration = (value) => {", ADMIN_JS)
        self.assertIn("Number.isFinite(milliseconds)", ADMIN_JS)
        self.assertIn("(milliseconds / 1000).toLocaleString('fa-IR', { maximumFractionDigits: 1 })", ADMIN_JS)
        self.assertIn("formatDuration(r.duration_ms)", ADMIN_JS)
        self.assertNotIn("num((Number(r.duration_ms) / 1000).toLocaleString", ADMIN_JS)
        self.assertIn("return Number.isFinite(value) ? value.toLocaleString('fa-IR') : '—';", ADMIN_JS)
        self.assertIn("const statFmt = (n) => esc(fmt(n)).replace(/۰/g", ADMIN_JS)
        self.assertIn(".stat b .stat-zero", ADMIN_CSS)
        self.assertIn("transform:scaleY(2.25)", ADMIN_CSS)

    def test_mobile_390_layout_contracts_for_sort_game_and_admin(self):
        compact_sort = QUIZ_CSS[QUIZ_CSS.index("@media(max-width:600px) and (min-height:700px)"):]
        self.assertIn(".boardwrap.q-sort-active", compact_sort)
        self.assertIn(".q-list{flex:1;min-height:0;grid-auto-rows:minmax(44px,auto)", compact_sort)
        self.assertIn("overflow-y:auto;overscroll-behavior:contain;scrollbar-width:none", compact_sort)
        self.assertIn(".q-item{min-height:44px;height:44px", compact_sort)
        self.assertIn(".q-tools{display:none!important}", compact_sort)
        self.assertIn(".q-sort-actions .q-button{min-height:44px", compact_sort)
        self.assertIn("q-sort-active", QUIZ_CLIENT)
        self.assertIn("#ptg-admin-root #panel .game-checks{grid-template-columns:1fr}", ADMIN_CSS)
        self.assertIn(".audit-item .d{grid-column:1/-1}", ADMIN_CSS)
        self.assertIn("overflow-wrap:anywhere", ADMIN_CSS)
        self.assertIn("#player-purge-submit:disabled", ADMIN_CSS)
        self.assertIn("#ptg-admin-root #panel .save-status[hidden]{display:none!important}", ADMIN_CSS)

    def test_dashboard_audit_wrap_zero_and_admin_cancel_buttons_remain_legible(self):
        self.assertIn("grid-template-columns:max-content max-content minmax(0,1fr)", ADMIN_CSS)
        self.assertIn("white-space:normal;overflow-wrap:anywhere", ADMIN_CSS)
        self.assertIn("#ptg-admin-root #panel .stat b", ADMIN_CSS)
        self.assertIn(".admin-confirm-dialog .btn.ghost", ADMIN_CSS)
        self.assertIn("background:var(--surface)!important", ADMIN_CSS)
        self.assertIn("--admin-accent:var(--ptg-ui-accent)", ADMIN_CSS)

    def test_readme_contains_only_the_centered_banner(self):
        self.assertEqual(README, '<p align="center">\n  <img src="readme-banner.png" alt="Play The Game - چالش هفتگی علوم کامپیوتر" width="100%">\n</p>')

    def test_login_card_uses_server_stage_state_for_public_status_text(self):
        self.assertIn('paintAccessContest(site.contest)', ONLINE)
        for field in ("stage", "title", "games", "state", "finished", "start_at"):
            self.assertIn(f'contest?.{field}', ONLINE)
        self.assertIn('if (state === "open")', ONLINE)
        self.assertIn('state === "soon"', ONLINE)
        self.assertIn('state === "closed" && contest?.finished === true', ONLINE)
        self.assertIn("باز است؛ وارد شو و بازی کن", ONLINE)
        self.assertIn("به پایان رسیده است", ONLINE)
        self.assertIn('"contest": {', SERVER)
        self.assertIn('"games": stage["games_names"]', SERVER)
        self.assertIn('"state": stage["state"]', SERVER)
        self.assertIn('"finished": stage["finished"]', SERVER)
        self.assertIn('"start_at": stage["start_at"]', SERVER)
        self.assertIn("test_public_site_exposes_only_login_safe_contest_details", (ROOT / "tests/test_quiz_games.py").read_text(encoding="utf-8"))

    def test_profile_pass_four_zero_states_and_avatar_renderer_are_consistent(self):
        self.assertIn("const AVATAR_PRESETS = Object.freeze([", ONLINE)
        self.assertIn('if (value.startsWith("data:image/")) {', ONLINE)
        self.assertIn('image.className = "ptg-avatar-photo"', ONLINE)
        self.assertIn('art.className = "ptg-avatar-art is-photo"', ONLINE)
        self.assertIn('const presetId = resolveAvatarPresetId(value) || "pink-robot";', ONLINE)
        self.assertIn('image.className = "ptg-avatar-preset-image"', ONLINE)
        self.assertIn('image.alt = `آواتار ${preset.label}`;', ONLINE)
        self.assertIn('"avatar": str(row["avatar"] or "")', STATE)
        self.assertIn('button.className = initials ? "pf-av-opt pf-avatar-initials" : "pf-av-opt";', ONLINE)
        self.assertIn('renderAvatar(button, { avatar: value, first_name: d.first_name, name: d.name }, { lazy: !initials });', ONLINE)
        self.assertIn('button.setAttribute("aria-pressed", "false")', ONLINE)
        self.assertIn('image.loading = lazy ? "lazy" : "eager";', ONLINE)
        self.assertIn("LEGACY_AVATAR_PRESET_ALIASES[savedId] || \"pink-robot\"", ONLINE)
        self.assertIn('data-empty="${contestPlays === 0}"', ONLINE)
        self.assertIn('class="pf-stat-note"', ONLINE)
        self.assertIn('const playedRecords = Object.entries(practiceNames)', ONLINE)
        self.assertIn('.filter(([mode]) => Number(practiceRecords[mode]?.plays || 0) > 0)', ONLINE)
        self.assertIn('class="pf-empty-state pf-empty-badges"', ONLINE)
        self.assertIn('class="pf-empty-copy"', ONLINE)
        self.assertIn('class="rank-empty-kicker"', ONLINE)
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        self.assertIn(".ptg-avatar-art", appearance)
        self.assertIn(".pf-av-opt[aria-pressed=\"true\"]", appearance)
        self.assertIn("outline: 2px solid var(--ptg-ui-focus)", appearance)
        self.assertIn(".pf-av-opt:focus-visible", appearance)
        self.assertIn(".pf-stat-note", appearance)
        self.assertIn("grid-column: 1 / -1", appearance)
        self.assertIn(".pf-empty-copy", appearance)
        self.assertIn("margin-block-start: auto", appearance)
        dialogs = (ROOT / "src/dialogs.css").read_text(encoding="utf-8")
        self.assertIn('class="ptg-action-mascot"', ONLINE)
        self.assertIn(".ptg-action-mascot", appearance)
        self.assertIn("${robotSvg(\"ptg-robot-dialog\")}", ONLINE)
        self.assertIn(".ptg-action-layout", dialogs)
        self.assertIn('class="ptg-free-play-mascot"', ONLINE)
        self.assertIn(".ptg-free-play-head", appearance)

    def test_profile_finishing_pass_balances_empty_states_and_sizes_artwork_tiles(self):
        design = (ROOT / "src/design-correction.css").read_text(encoding="utf-8")
        marker = "/* Profile-only finishing pass:"
        self.assertIn(marker, design)
        profile_pass = design.split(marker, 1)[1].split("/* Shared pink mascot:", 1)[0]
        self.assertIn('font-family: var(--f-body, "Vazirmatn", Tahoma, sans-serif);', profile_pass)
        self.assertIn('font-weight: 900;', profile_pass)
        self.assertIn('font-variation-settings: "wght" 900;', profile_pass)
        self.assertIn("-webkit-text-stroke: .18px currentColor;", profile_pass)
        self.assertIn("grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);", profile_pass)
        self.assertIn("grid-column: 1 / -1;", profile_pass)
        self.assertIn("width: min(100%, 900px);", profile_pass)
        self.assertIn("grid-template-columns: repeat(var(--pf-avatar-columns-desktop, 7), 54px);", profile_pass)
        self.assertIn("grid-template-columns: repeat(var(--pf-avatar-columns-mobile, 3), 54px);", profile_pass)
        self.assertIn("width: 54px;\n  height: 54px;", profile_pass)
        self.assertIn("width: 50px;\n  height: 50px;", profile_pass)
        self.assertIn("width: 94% !important;", profile_pass)
        self.assertNotIn("#ov-login", profile_pass)
        self.assertNotIn("#ov-register", profile_pass)
        self.assertNotIn(".lobby-nav", profile_pass)

    def test_numbered_avatar_registry_has_ordered_unique_persian_webp_assets(self):
        expected = [
            "pink-robot", "mint-robot", "purple-cat", "owl", "fox", "panda",
            "frog-wizard", "penguin-astronaut", "bunny-laptop", "dragon", "axolotl", "koala",
            "navy-robot", "dinosaur", "tiger", "shark", "hacker-cat", "bear-basketball",
            "wolf", "red-panda-skater", "octopus", "astronaut", "knight", "racer",
            "unicorn", "hamster", "turtle", "deer", "whale", "chick", "fairy", "crab",
            "polar-bear", "flamingo", "sloth", "puppy",
        ]
        start = ONLINE.index("const AVATAR_PRESETS = Object.freeze([")
        end = ONLINE.index("\n  ]);", start)
        presets = re.findall(r'\["([a-z0-9-]+)", "([^"]+)"\]', ONLINE[start:end])
        self.assertEqual([avatar_id for avatar_id, _ in presets], expected)
        self.assertEqual(len({avatar_id for avatar_id, _ in presets}), 36)
        for avatar_id, label in presets:
            with self.subTest(avatar=avatar_id):
                self.assertTrue(any(0x0600 <= ord(character) <= 0x06FF for character in label))
        asset_dir = ROOT / "assets" / "avatars"
        self.assertEqual({path.stem for path in asset_dir.glob("*.webp")}, set(expected))
        digests = set()
        total_bytes = 0
        for avatar_id in expected:
            path = asset_dir / f"{avatar_id}.webp"
            data = path.read_bytes()
            self.assertEqual(data[:4], b"RIFF")
            self.assertEqual(data[8:12], b"WEBP")
            self.assertEqual(data[12:16], b"VP8X")
            width = int.from_bytes(data[24:27], "little") + 1
            height = int.from_bytes(data[27:30], "little") + 1
            self.assertEqual((width, height), (256, 256))
            self.assertLess(len(data), 40 * 1024)
            digest = hashlib.sha256(data).hexdigest()
            self.assertNotIn(digest, digests, "each numbered avatar tile must be a distinct image")
            digests.add(digest)
            total_bytes += len(data)
        self.assertLess(total_bytes, 700_000)
        self.assertIn('button.setAttribute("aria-label", initials ? "استفاده از حروف اول نام" : `آواتار ${label}`);', ONLINE)
        self.assertIn("image.alt = `آواتار ${preset.label}`;", ONLINE)
        self.assertIn("image.loading = lazy ? \"lazy\" : \"eager\";", ONLINE)
        self.assertIn(".ptg-avatar-art.is-preset", (ROOT / "src/appearance.css").read_text(encoding="utf-8"))
        self.assertIn("object-fit: cover;", (ROOT / "src/appearance.css").read_text(encoding="utf-8"))
        self.assertIn("grid-template-columns: repeat(var(--pf-avatar-columns-mobile, 3), 60px);", DESIGN_CORRECTION_CSS)
        self.assertIn("scroll-behavior: smooth;", DESIGN_CORRECTION_CSS)
        self.assertIn("padding-block-end: 20px;", DESIGN_CORRECTION_CSS)
        self.assertIn("/assets/avatars/${id}.webp", ONLINE)
        self.assertIn('p.startswith("/assets/avatars/")', SERVER)

    def test_gallery_avatar_upload_is_image_only_cropped_compressed_and_previewed(self):
        uploader = ONLINE[ONLINE.index("const AVATAR_UPLOAD_MAX_FILE_BYTES"):ONLINE.index("function shell(html)")]
        for contract in (
            '"image/png"', '"image/jpeg"', '"image/webp"',
            "file.size > AVATAR_UPLOAD_MAX_FILE_BYTES",
            "AVATAR_UPLOAD_SIGNATURES[mime](header)",
            "width * height > 30_000_000",
            "context.drawImage(source, sx, sy, side, side, 0, 0, size, size)",
            "AVATAR_UPLOAD_MAX_STORED_BYTES",
            "blobToDataUrl(blob)",
        ):
            with self.subTest(contract=contract):
                self.assertIn(contract, uploader)
        self.assertIn('id="pf-avatar-preview-image"', ONLINE)
        self.assertIn('accept="image/png,image/jpeg,image/webp"', ONLINE)
        self.assertIn("avatarFileInput.addEventListener(\"change\"", ONLINE)
        self.assertIn("chosen = await compressAvatarFile(file)", ONLINE)
        self.assertIn("updateAvatarEditor();", ONLINE)
        self.assertIn("d.avatar = chosen;", ONLINE)
        self.assertIn('id="pf-avatar-remove"', ONLINE)
        self.assertIn("avatarRemoveButton.onclick", ONLINE)
        self.assertIn("controls.forEach(([control]) => { control.disabled = true; });", ONLINE)
        self.assertIn('msg.dataset.state = "saved"', ONLINE)
        self.assertIn('delete saveMessage.dataset.state', ONLINE)
        appearance = (ROOT / "src/appearance.css").read_text(encoding="utf-8")
        self.assertIn(".ptg-avatar-photo", appearance)
        self.assertIn("object-fit: cover", appearance)
        self.assertIn(".pf-upload-preview", appearance)
        self.assertIn(".pf-upload-remove", appearance)
        self.assertIn(".pf-upload-preview > img", (ROOT / "src/design-correction.css").read_text(encoding="utf-8"))
        stat_note = appearance[appearance.index(".pf-stat-note {"):appearance.index(".pf-stat-note:empty")]
        self.assertIn("color: var(--ptg-ui-ink);", stat_note)

    def test_profile_validators_and_legacy_avatar_map_are_wired(self):
        self.assertIn('id="pf-pw-validation"', ONLINE)
        self.assertIn('el.querySelector("#pf-pw-validation")', ONLINE)
        self.assertIn("const profileFormIsValid = ()", ONLINE)
        self.assertIn("const passwordFormIsValid = ()", ONLINE)
        self.assertIn("LEGACY_AVATAR_ICONS.get(value)", ONLINE)
        self.assertIn("LEGACY_AVATAR_PRESET_ALIASES[savedId] || \"pink-robot\"", ONLINE)
        self.assertNotIn("LEGACY_AVATAR_ICONS[d.avatar]", ONLINE)
        self.assertIn("passwordValidation.textContent = message", ONLINE)
        self.assertIn('setAttribute("aria-busy", "false")', ONLINE)
        self.assertIn("window.PTGRobotSvg = robotSvg", ONLINE)
        self.assertIn("const robotSvg = window.PTGRobotSvg", ONLINE)

    def test_anticheat_empty_state_uses_the_text_only_review_message(self):
        self.assertIn("<b>هیچ نتیجهٔ پرچمداری در انتظار بازبینی نیست.</b>", ADMIN_JS)
        self.assertNotIn(chr(0x1F389), ADMIN_JS)

    def test_game_and_admin_ui_use_vector_icons_without_literal_emoji(self):
        pictograph = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]")
        source_roots = [ROOT / name for name in ("base", "src", "scripts", "tests", "public")]
        sources = sorted(
            path for source_root in source_roots for path in source_root.rglob("*")
            if path.is_file() and path.suffix in {".html", ".css", ".js", ".py"}
        )
        for source in sources:
            with self.subTest(source=source.relative_to(ROOT)):
                self.assertIsNone(pictograph.search(source.read_text(encoding="utf-8")))
        self.assertIn("function gameIcon(name", BASE_HTML)
        self.assertIn("const PTG_ARTWORK_REGISTRY = Object.freeze({", BASE_HTML)
        self.assertIn("window.PTGArtworkRegistry = PTG_ARTWORK_REGISTRY", BASE_HTML)
        self.assertIn("ptgArtworkMarkup(key", BASE_HTML)
        self.assertNotIn("${gameIcon(M.icon)}", BASE_HTML)
        self.assertNotIn("READY_ICON_NAMES", QUIZ_CLIENT)
        self.assertIn("window.PTGArtworkRegistry?.[mode]", QUIZ_CLIENT)
        self.assertIn('REWARD_ICON_IDS =', ADMIN_API)
        self.assertIn("diamond: '<path", ADMIN_JS)
        self.assertIn("cake: '<path", ADMIN_JS)
        self.assertIn('diamond: \'<path', ONLINE)
        self.assertIn('cake: \'<path', ONLINE)

    def test_game_and_badge_artwork_registry_matches_optimized_assets(self):
        game_ids = set(quiz_games.MODE_KINDS) | set(practice_games.GAMES)
        badge_ids = {
            "speed", "accuracy", "flawless", "streak", "champion", "first-win",
            "logic-master", "perfect-score",
        }
        block_start = BASE_HTML.index("const PTG_ARTWORK_REGISTRY = Object.freeze({")
        block_end = BASE_HTML.index("\n});", block_start)
        registry = {}
        for line in BASE_HTML[block_start:block_end].splitlines()[1:]:
            key, separator, metadata = line.strip().partition(": {")
            if not separator:
                continue
            key = key.strip().strip("'")
            src = metadata.split("src: '", 1)[1].split("'", 1)[0]
            alt = metadata.split("alt: '", 1)[1].split("'", 1)[0]
            width = int(metadata.split("width: ", 1)[1].split(",", 1)[0])
            height = int(metadata.split("height: ", 1)[1].split("}", 1)[0])
            registry[key] = (src, alt, width, height)
        self.assertEqual(set(registry), game_ids | badge_ids)
        asset_dir = ROOT / "assets" / "game-artwork"
        self.assertEqual({path.stem for path in asset_dir.glob("*.webp")}, set(registry))
        digests = set()
        for asset_id, (src, alt, width, height) in registry.items():
            with self.subTest(artwork=asset_id):
                self.assertEqual(src, f"/assets/game-artwork/{asset_id}.webp")
                self.assertTrue(any(0x0600 <= ord(character) <= 0x06FF for character in alt))
                self.assertEqual(width, 256)
                path = asset_dir / f"{asset_id}.webp"
                data = path.read_bytes()
                self.assertLessEqual(len(data), 256 * 1024)
                self.assertEqual(data[:4], b"RIFF")
                self.assertEqual(data[8:12], b"WEBP")
                self.assertEqual(data[12:16], b"VP8 ")
                self.assertEqual(data[23:26], bytes([0x9D, 0x01, 0x2A]))
                actual_width = int.from_bytes(data[26:28], "little") & 0x3FFF
                actual_height = int.from_bytes(data[28:30], "little") & 0x3FFF
                self.assertEqual((actual_width, actual_height), (width, height))
                self.assertLessEqual(actual_width, 256)
                digest = hashlib.sha256(data).hexdigest()
                self.assertNotIn(digest, digests, "each registered game/badge tile must be distinct")
                digests.add(digest)

    def test_stage_scheduling_exposes_tehran_windows_and_end_times_in_public_and_admin_ui(self):
        self.assertIn('id="f-start" type="datetime-local"', ADMIN_API)
        self.assertIn('id="f-window-unit"', ADMIN_API)
        self.assertIn('<option value="hours" selected>ساعت</option>', ADMIN_API)
        self.assertIn('<option value="days">روز</option>', ADMIN_API)
        self.assertIn('id="f-schedule-preview"', ADMIN_API)
        self.assertIn("MAX_STAGE_WINDOW_SECONDS = 30 * 24 * 60 * 60", STATE)
        self.assertIn("MAX_STAGE_WINDOW_SECONDS / 3600", ADMIN_JS)
        self.assertIn("window_value", ADMIN_API)
        self.assertIn("window_unit", ADMIN_API)
        self.assertIn("window_min", ADMIN_API, "legacy minute submissions must remain supported")
        self.assertIn("end_at", ADMIN_JS[ADMIN_JS.index("function stageBodyFromServer"):ADMIN_JS.index("function applyStageScheduleForm")])
        self.assertIn("زمان پایان باید پس از زمان شروع باشد", ADMIN_API)
        self.assertIn("بیشتر از ۳۰ روز", ADMIN_API)
        self.assertIn("زمان شروع نمی‌تواند در گذشته باشد", ADMIN_API)
        self.assertIn("scheduleDateTime(st.start_at)", ADMIN_JS)
        self.assertIn("scheduleDateTime(st.end_at)", ADMIN_JS)
        self.assertIn("'auto', 'start_at', 'end_at'", ADMIN_JS)
        self.assertIn("بازهٔ زمان‌بندی و ساعت شروع و پایان", ADMIN_JS)
        self.assertIn("now < end_at", STATE)
        self.assertIn('"end_at": stage["end_at"]', SERVER)
        self.assertIn("stageScheduleLabel(endAt)", ONLINE)
        self.assertIn("stageScheduleLabel(startAt)", ONLINE)
        self.assertIn("stageScheduleLabel(endAt)", ONLINE[ONLINE.index("function paintActiveCard()"):])
        self.assertIn("window.setInterval(() => {", ONLINE[ONLINE.index("async function boot2()") : ONLINE.index("async function boot2()") + 700])

    def test_profile_badge_pills_are_centered_compact_and_keep_persian_metrics_readable(self):
        start = ONLINE.index("const medalNames = { 1: ")
        end = ONLINE.index("const earnedRewards = Array.isArray(d.rewards)", start)
        badge_markup = ONLINE[start:end]
        self.assertIn("minimumFractionDigits: 1, maximumFractionDigits: 1", badge_markup)
        self.assertIn('.replace(/[.\\/⁄∕／]/g, "٫")', badge_markup)
        self.assertIn('class="pf-medal-copy" dir="rtl" lang="fa"', badge_markup)
        self.assertIn('<bdi class="pf-medal-value" dir="rtl" lang="fa">', badge_markup)
        self.assertIn("${seconds} ثانیه</bdi>", badge_markup)
        self.assertNotIn("${seconds} ث</span>", badge_markup)
        self.assertIn("const normalizedMistakes = String(row.fewest_mistakes ?? 0)", badge_markup)
        self.assertIn('.replace(/[۰-۹]/g, digit => String(digit.charCodeAt(0) - 0x06f0))', badge_markup)
        self.assertIn('.replace(/[٠-٩]/g, digit => String(digit.charCodeAt(0) - 0x0660))', badge_markup)
        self.assertIn("const parsedMistakes = Number(normalizedMistakes);", badge_markup)
        self.assertIn("Number.isSafeInteger(parsedMistakes) && parsedMistakes >= 0", badge_markup)
        self.assertIn('const mistakeLabel = mistakeCount === 0 ? "بدون خطا"', badge_markup)
        self.assertIn('mistakeCount === null ? "—"', badge_markup)
        self.assertIn('if (row.flawless) medals.push', badge_markup)
        self.assertIn("${mistakeLabel}</bdi>", badge_markup)
        self.assertNotIn("${faNumber(row.fewest_mistakes)} خطا</bdi>", badge_markup)
        self.assertIn('class="pf-badge-head" dir="rtl"', badge_markup)
        self.assertIn('class="pf-badge-copy"', badge_markup)
        self.assertIn('"ptg-image-artwork ptg-profile-game-artwork"', badge_markup)

        badge_css = PROFILE_BADGE_CSS
        self.assertIn("grid-template-columns: repeat(auto-fit, minmax(min(100%, 420px), 1fr));", badge_css)
        self.assertIn("@media (max-width: 520px)", badge_css)
        self.assertIn("grid-template-columns: minmax(0, 1fr);", badge_css)
        medals_rule = badge_css.split(".pf-medals {", 1)[1].split("}\nhtml[data-ptg-appearance] body #ov-profile #pf-badges .pf-medal {", 1)[0]
        self.assertIn("display: flex !important;", medals_rule)
        self.assertIn("flex-flow: row wrap !important;", medals_rule)
        self.assertIn("justify-content: center !important;", medals_rule)
        self.assertIn("gap: 8px !important;", medals_rule)
        medal_rule = badge_css.split(".pf-medal {", 1)[1].split("}\nhtml[data-ptg-appearance] body #ov-profile #pf-badges .pf-medal-copy", 1)[0]
        self.assertIn("width: fit-content !important;", medal_rule)
        self.assertIn("flex: 0 0 auto !important;", medal_rule)
        self.assertIn("align-self: center !important;", medal_rule)
        self.assertNotRegex(medal_rule, r"(?m)^\s*width:\s*100%")
        self.assertNotIn("flex: 1", medal_rule)
        self.assertNotIn("align-self: stretch", medal_rule)
        self.assertIn("height: 42px !important;", medal_rule)
        self.assertIn("min-height: 42px !important;", medal_rule)
        self.assertIn("width: 30px !important;", badge_css)
        self.assertIn("height: 30px !important;", badge_css)
        self.assertIn("overflow: visible !important;", badge_css)
        self.assertIn("color: var(--ptg-ui-ink);", badge_css)
        self.assertIn("background: var(--ptg-ui-bg-soft);", badge_css)
        self.assertNotIn("width: 24px !important;", badge_css)
        self.assertNotIn("height: 40px;", badge_css)

    def test_profile_reward_cards_render_private_delivery_details_safely(self):
        start = ONLINE.index("const earnedRewards = Array.isArray(d.rewards)")
        end = ONLINE.index("// فرم ویرایش", start)
        reward_render = ONLINE[start:end]
        self.assertIn("const REWARD_TYPE_NAMES = Object.freeze({", ONLINE)
        self.assertIn('const rewardType = REWARD_TYPE_NAMES[reward.reward_type] || REWARD_TYPE_NAMES.other;', reward_render)
        self.assertIn('reward.delivery_status === "delivered"', reward_render)
        self.assertIn('نوع جایزه:', reward_render)
        self.assertIn('وضعیت تحویل:', reward_render)
        self.assertIn('پیام برگزارکننده:', reward_render)
        self.assertIn('پیامی برای این جایزه ثبت نشده است.', reward_render)
        self.assertIn('target="_blank" rel="noopener noreferrer"', reward_render)
        self.assertIn('مشاهده / دریافت جایزه', reward_render)
        self.assertIn('<code class="pf-reward-code" dir="ltr">${esc(secureValue)}</code>', reward_render)
        self.assertIn('data-pf-reward-copy="${esc(secureValue)}"', reward_render)
        self.assertIn('navigator.clipboard.writeText(button.dataset.pfRewardCopy || "")', reward_render)
        self.assertIn('const url = new URL(String(value || "").trim());', ONLINE)
        self.assertIn('url.protocol === "http:" || url.protocol === "https:"', ONLINE)
        self.assertIn(".pf-reward-actions{display:flex;align-items:center;flex-wrap:wrap;", POSTER_CSS)
        self.assertIn(".pf-reward-code{display:block;min-width:0;max-width:100%;", POSTER_CSS)

    def test_registered_artwork_is_used_for_game_identity_and_achievement_surfaces(self):
        for source, contract in (
            (BASE_HTML, "ptgArtworkMarkup(S.mode"),
            (ONLINE, "ptg-free-play-game-artwork"),
            (ONLINE, "ptg-profile-game-artwork"),
            (ONLINE, "ptg-lobby-game-artwork"),
            (ONLINE, "ptg-category-game-artwork"),
            (QUIZ_CLIENT, "q-game-artwork"),
            (QUIZ_CLIENT, "PTGArtworkRegistry?.[mode]"),
        ):
            with self.subTest(contract=contract):
                self.assertIn(contract, source)
        for badge_id in ("speed", "accuracy", "flawless", "streak", "champion", "first-win", "logic-master", "perfect-score"):
            self.assertIn(f"{badge_id}", BASE_HTML)
        self.assertIn("window.PTGBadgeAchievementArtwork = BADGE_ACHIEVEMENT_ARTWORK", ONLINE)
        for achievement in ("speed", "accuracy", "flawless"):
            self.assertIn(f'achievementArtwork("{achievement}"', ONLINE)
        self.assertIn('p.startswith("/assets/game-artwork/")', SERVER)
        self.assertIn("loading = 'lazy'", BASE_HTML)
        self.assertIn("decoding = 'async'", BASE_HTML)
        self.assertIn("object-fit: cover", ARTWORK_CSS)
        self.assertIn("object-position: center", ARTWORK_CSS)
        self.assertIn("border-radius: inherit", ARTWORK_CSS)
        self.assertIn("var(--ptg-ui-border)", ARTWORK_CSS)


if __name__ == "__main__":
    unittest.main()
