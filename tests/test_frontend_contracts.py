"""Static UI contracts for flows that need a browser to inspect visually.

These checks verify the generated client wiring and responsive CSS without
claiming to replace manual browser/device visual review.
"""
from html.parser import HTMLParser
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
ONLINE = (ROOT / "src/online.js").read_text(encoding="utf-8")
QUIZ_CLIENT = (ROOT / "src/quiz_client.js").read_text(encoding="utf-8")
DIALOGS_CSS = (ROOT / "src/dialogs.css").read_text(encoding="utf-8")
POSTER_CSS = (ROOT / "src/poster.css").read_text(encoding="utf-8")
QUIZ_CSS = (ROOT / "src/quiz.css").read_text(encoding="utf-8")
FREE_PLAY_CSS = (ROOT / "src/free_play.css").read_text(encoding="utf-8")
ADMIN_JS = (ROOT / "src/admin.js").read_text(encoding="utf-8")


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

    def test_other_major_ui_is_conditional_required_and_sent_to_the_server(self):
        self.assertIn('id="su-other-major-wrap"', ONLINE)
        self.assertIn('id="pf-other-major-wrap"', ONLINE)
        self.assertIn('const showOther = signupMajor?.value === "سایر رشته‌ها"', ONLINE)
        self.assertIn('const showOther = sel.value === "سایر رشته‌ها"', ONLINE)
        self.assertIn("otherMajorInput.required = !!showOther", ONLINE)
        self.assertIn("if (!showOther) otherMajorInput.value = \"\"", ONLINE)
        self.assertIn("other_major: g(\"su-other-major\")", ONLINE)
        self.assertIn('other_major: el.querySelector("#pf-other-major")?.value.trim() || ""', ONLINE)

    def test_learning_coming_soon_card_has_no_dead_link_or_button(self):
        marker = '<section class="learning-preview learning-coming-soon"'
        start = ONLINE.index(marker)
        end = ONLINE.index("</section>", start) + len("</section>")
        parser = _Elements()
        parser.feed(ONLINE[start:end])
        tags = [tag for tag, _attrs in parser.elements]
        text = ONLINE[start:end]
        self.assertIn('id="learning-coming-title">یادگیری</h2>', text)
        self.assertIn('<span class="learning-soon">به‌زودی</span>', text)
        self.assertNotIn("a", tags)
        self.assertNotIn("button", tags)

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
        self.assertIn('document.createElement("optgroup")', ONLINE)
        self.assertIn('languageWrap.hidden = String(mode).startsWith("practice_")', ONLINE)
        self.assertIn('Q.practice ? "—" : "×1"', QUIZ_CLIENT)
        self.assertIn('const returnTarget = Q.practice ? "btn-open-free-play" : "btn-play-now"', QUIZ_CLIENT)
        self.assertIn("بازگشت به خانه", QUIZ_CLIENT)
        self.assertIn("امتیاز تمرین", ONLINE)
        self.assertIn("امتیاز، رتبه یا جدول مسابقه جمع نمی‌شوند", ONLINE)
        self.assertIn("در جدول مسابقه ثبت نمی‌شود", QUIZ_CLIENT)

    def test_public_site_settings_and_contest_board_use_fresh_server_data(self):
        self.assertIn('const site = await api("/api/site", null, "GET").catch(() => null);', ONLINE)
        self.assertIn("applySiteSettings(site);", ONLINE)
        self.assertIn("signupTab.hidden = site.registration_open === false", ONLINE)
        self.assertIn('async function leaderboard()', ONLINE)
        self.assertIn('async function refreshBoard()', ONLINE)
        self.assertIn("const rows = await leaderboard();", ONLINE)
        self.assertIn("board.onclick = refreshBoard;", ONLINE)
        self.assertIn('cache: "no-store"', ONLINE)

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


if __name__ == "__main__":
    unittest.main()
