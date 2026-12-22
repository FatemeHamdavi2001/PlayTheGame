"""
ساخت فایل نهایی بازی: base + online.js → public/play-the-game.html

طرز کار:
  • base بازی (نسخهٔ بازسازی‌شده‌ی PLAY THE GAME) از ../ptg-online/play-the-game.html می‌آید
  • online.js انتهای فایل تزریق می‌شود
  • چند قلاب اتصال به سرور جایگزین توابع محلی می‌شوند (patch points)
  • خروجی: public/play-the-game.html  (نسخهٔ آنلاینِ تنها)

اجرا:  python3 scripts/build.py
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
PUBLIC = ROOT / "public"
BASE_CANDIDATES = [
    ROOT / "base" / "play-the-game.html",          # منبع یکتا (داخل پروژه)
    ROOT.parent / "ptg-online" / "play-the-game.html",  # فقط برای توسعهٔ محلی
]

def find_base() -> Path:
    for p in BASE_CANDIDATES:
        if p.exists():
            return p
    raise SystemExit("base بازی پیدا نشد. public/base/play-the-game.html بگذار.")

def patch(html: str) -> str:
    """قلاب‌های ONLINE — هر کدام دقیقاً یک نقطه‌ی مشخص در موتور بازی."""
    online = (SRC / "online.js").read_text(encoding="utf-8")
    quiz_client = (SRC / "quiz_client.js").read_text(encoding="utf-8")
    quiz_css = (SRC / "quiz.css").read_text(encoding="utf-8")
    galaxy_css = (SRC / "galaxy.css").read_text(encoding="utf-8")
    poster_css = (SRC / "poster.css").read_text(encoding="utf-8")
    free_play_css = (SRC / "free_play.css").read_text(encoding="utf-8")
    dialogs_css = (SRC / "dialogs.css").read_text(encoding="utf-8")
    appearance_css = (SRC / "appearance.css").read_text(encoding="utf-8")
    theme_css = (SRC / "theme.css").read_text(encoding="utf-8")
    design_pass_css = (SRC / "design-pass.css").read_text(encoding="utf-8")
    design_correction_css = (SRC / "design-correction.css").read_text(encoding="utf-8")
    galaxy_js = (SRC / "galaxy.js").read_text(encoding="utf-8")

    # 2) جایگزینی تابع‌های محلی با نسخهٔ سروری
    #    - newRound  → begin-round سرور
    #    - pick      → /api/click
    #    - win/endRound → /api/finish-round
    #    (بقیهٔ منطق UI دست‌نخورده می‌ماند)
    injected = f"""
<style id="ptg-galaxy-style">
/* ================= PTG GALAXY STYLE ================= */
{galaxy_css}
</style>
<style id="ptg-poster-style">
/* ================= PTG POSTER STYLE ================= */
{poster_css}
</style>
<style id="ptg-quiz-style">
/* ================= PTG QUIZ ENGINE ================= */
{quiz_css}
</style>
<style id="ptg-free-play-style">
/* ================= PTG FREE PLAY ================= */
{free_play_css}
</style>
<style id="ptg-dialogs-style">
/* ================= PTG ACTION DIALOGS ================= */
{dialogs_css}
</style>
<style id="ptg-appearance-style">
/* ================= PTG APPEARANCE AND SHARED UI ================= */
{appearance_css}
/* ================= PTG EIGHT-THEME TOKENS ================= */
{theme_css}
/* ================= PTG PLAYER DESIGN PASS ================= */
{design_pass_css}
/* ================= PTG COMPOSITION CORRECTION PASS ================= */
{design_correction_css}
</style>
<script>
/* ================= PTG GALAXY ================= */
{galaxy_js}
</script>
<script>
/* ================= PTG QUIZ ENGINE ================= */
{quiz_client}
</script>
<script>
/* ================= PTG ONLINE PATCH ================= */
{online}
</script>
"""
    # موتور با `const S` کار می‌کند و از بیرون دیده نمی‌شود؛
    #    لایهٔ آنلاین باید به آن دسترسی داشته باشد.
    bridge = """
<script>
/* ================= PTG BRIDGE ================= */
document.addEventListener("DOMContentLoaded", () => {
  if (typeof S !== "undefined") window.S = S;
});
</script>
"""
    boot_screen = '''
<div id="ptg-boot-screen" class="ptg-boot-screen" role="status" aria-live="polite" aria-label="در حال آماده‌سازی بازی">
  <div class="ptg-boot-card">
    <svg class="ptg-boot-robot" viewBox="0 0 120 120" aria-hidden="true" focusable="false">
      <path d="M60 18V9" fill="none" stroke="var(--ptg-robot-outline,#73458c)" stroke-width="4" stroke-linecap="round"/>
      <circle cx="60" cy="7" r="5" fill="var(--ptg-robot-accent,#c46a9c)"/>
      <rect x="22" y="25" width="76" height="68" rx="24" fill="var(--ptg-robot-shell,#fff)" stroke="var(--ptg-robot-outline,#73458c)" stroke-width="4"/>
      <rect x="33" y="37" width="54" height="34" rx="13" fill="var(--ptg-robot-screen,#f3e8f7)" stroke="var(--ptg-robot-outline,#73458c)" stroke-width="2"/>
      <circle cx="48" cy="52" r="3.5" fill="var(--ptg-robot-face,#3d2441)"/><circle cx="72" cy="52" r="3.5" fill="var(--ptg-robot-face,#3d2441)"/>
      <path d="M50 62q10 8 20 0" fill="none" stroke="var(--ptg-robot-face,#3d2441)" stroke-width="3" stroke-linecap="round"/>
      <path d="M43 94v10m34-10v10m-42 1h18m18 0h18" fill="none" stroke="var(--ptg-robot-outline,#73458c)" stroke-width="4" stroke-linecap="round"/>
    </svg>
    <strong>در حال آماده‌سازی PLAY THE GAME</strong>
    <span>چند لحظه تا نمایش صفحهٔ بازی</span>
  </div>
</div>'''
    html = html.replace("<body>", '<body class="auth-pending">' + boot_screen, 1)
    html = html.replace("</body>", bridge + injected + "\n</body>", 1)
    return html

def main():
    base = find_base()
    html = base.read_text(encoding="utf-8")
    out = patch(html)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    (PUBLIC / "play-the-game.html").write_text(out, encoding="utf-8")
    print(f"build ok → {PUBLIC/'play-the-game.html'} ({len(out.encode())//1024}KB)")

if __name__ == "__main__":
    main()
