"""
PQ1 — پروتکل ضدتقلب PLAY THE GAME (سمت سرور)

ایده: اعتماد صفر به کلاینت.
────────────────────────────────────────────────────────────
۱) شروع دور:  POST /api/begin-round
   کلاینت فقط می‌گوید «می‌خواهم بازی کنم» و تنظیمات (mode/lang/level/time/shield/bonus).
   سرور:
     • پازل را از بانکِ فقط-سمت-سرور انتخاب می‌کند (کلاینت هرگز خط‌های درست را نمی‌بیند)
     • ترتیب را می‌شکند و نسخهٔ به‌هم‌ریخته را برمی‌گرداند
     • شناسه‌ی دور + توکن امضاشده (که puzzle_key و زمان شروعِ مجاز در آن قفل است) می‌دهد
     • زمانِ «پنجرهٔ مجاز بازی» = مدت تنظیم‌شده + جایزه‌های احتمالی + بافر
   کلاینت توکن را می‌گیرد و به کاربر چیزی از خط‌های اصلی نشان نمی‌دهد
   (نه در state، نه در DOM) — فقط همان ترتیب به‌هم‌ریخته.

۲) حین بازی:  کلاینت ترتیب کلیک‌ها را در حافظه نگه می‌دارد (seq).
   سورس بازی هرچند قابل دست‌کاری است، «خط‌های درست» هرگز در مرورگر نیست،
   پس ساختنِ «ترتیب درست» بدون حل‌کردن پازل ممکن نیست.

۳) پایان دور:  POST /api/finish-round
   کلاینت: { round_token, seq[], shieldsUsed, clientScore }
قاعده ی سرور:
     • توکن را بررسی می‌کند (امضا + انقضا + وضعیت دور)
     • seq را با ترتیب درستِ خودش مقایسه می‌کند
     • تعداد خطا = جاهایی که seq از مسیر درست خارج شده
     • اگر seq یک جایگشت کاملِ درست باشد → برد (و خطاهای قبلی با شیلد بخشیده)
     • برد = ۱۰۰۰ + ۲۵×واحدهای کل + ۱۰×ثانیه‌های باقی‌مانده؛ غیرِبرد = ۲۰×واحدهای درست.
     • خطاهای پوشش‌داده‌شده با سپر کسر مستقیم ندارند؛ تمام‌شدن سپرها برد و جایزهٔ زمان را می‌بندد.
     • اگر مدت گزارش‌شده از پنجرهٔ مجاز بیشتر باشد → پرچم + رد
     • اگر «خط‌های درست» جایی از کلاینت آمده باشد، بی‌فایده است: با آن مقایسه نمی‌شود
"""
from __future__ import annotations

import hashlib
import json
import random
import time
from dataclasses import dataclass

# بانک پازل — سرور دارد؛ کلاینت خط‌های درست را نمی‌بیند.
# code = ترتیب درست. سرور همین را نگه می‌دارد و نسخه‌ی به‌هم‌ریخته را می‌فرستد.
BANK = {
    ("js", "1"): [
        {"title": "جمع یک آرایه",
         "code": 'const nums = [4, 8, 15, 16, 23, 42];\nlet sum = 0;\nfor (const n of nums) {\n  sum += n;\n}\nconsole.log("Sum:", sum);',
         "output": "Sum: 108"},
        {"title": "زوج یا فرد",
         "code": 'const n = 17;\nif (n % 2 === 0) {\n  console.log("even");\n} else {\n  console.log("odd");\n}',
         "output": "odd"},
        {"title": "مربع اعداد ۱ تا ۵",
         "code": 'const squares = [];\nfor (let i = 1; i <= 5; i++) {\n  squares.push(i * i);\n}\nconsole.log(squares.join(" "));',
         "output": "1 4 9 16 25"},
    ],
    ("js", "2"): [
        {"title": "فاکتوریل",
         "code": 'const n = 6;\nlet result = 1;\nfor (let i = 2; i <= n; i++) {\n  result *= i;\n}\nconst digits = String(result).length;\nconsole.log(n + "! = " + result);\nconsole.log("Digits:", digits);',
         "output": "6! = 720\nDigits: 3"},
        {"title": "FizzBuzz",
         "code": 'for (let i = 1; i <= 15; i++) {\n  if (i % 15 === 0) {\n    console.log("FizzBuzz");\n  } else if (i % 3 === 0) {\n    console.log("Fizz");\n  } else if (i % 5 === 0) {\n    console.log("Buzz");\n  } else {\n    console.log(i);\n  }\n}',
         "output": "1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz\n11\nFizz\n13\n14\nFizzBuzz"},
    ],
    ("js", "3"): [
        {"title": "پالیندروم",
         "code": 'function isPalindrome(t) {\n  let l = 0, r = t.length - 1;\n  while (l < r) {\n    if (t[l] !== t[r]) return false;\n    l++; r--;\n  }\n  return true;\n}\nconsole.log(isPalindrome("level"));\nconsole.log(isPalindrome("coding"));',
         "output": "true\nfalse"},
    ],
    ("py", "1"): [
        {"title": "جمع یک آرایه",
         "code": 'nums = [4, 8, 15, 16, 23, 42]\ns = sum(nums)\nprint("Sum:", s)',
         "output": "Sum: 108"},
        {"title": "سلام و طول نام",
         "code": 'name = "Aria"\ngreeting = "Hello, " + name\nprint(greeting)\nprint("Length:", len(name))',
         "output": "Hello, Aria\nLength: 4"},
    ],
    ("py", "2"): [
        {"title": "عدد اول",
         "code": 'n = 29\nis_prime = n > 1\ni = 2\nwhile i * i <= n:\n    if n % i == 0:\n        is_prime = False\n        break\n    i += 1\nprint(n, "prime" if is_prime else "not prime")',
         "output": "29 prime"},
    ],
    ("cpp", "1"): [
        {"title": "جمع یک آرایه",
         "code": '#include <iostream>\n#include <vector>\nint main() {\n  std::vector<int> nums = {4, 8, 15, 16, 23, 42};\n  int sum = 0;\n  for (int n : nums) sum += n;\n  std::cout << "Sum: " << sum << std::endl;\n  return 0;\n}',
         "output": "Sum: 108"},
    ],
    ("java", "1"): [
        {"title": "جمع یک آرایه",
         "code": 'public class Main {\n  public static void main(String[] args) {\n    int[] nums = {4, 8, 15, 16, 23, 42};\n    int sum = 0;\n    for (int n : nums) sum += n;\n    System.out.println("Sum: " + sum);\n  }\n}',
         "output": "Sum: 108"},
    ],
}

# سطح → تنظیمات مجاز (کلاینت نمی‌تواند بیشتر از این‌ها ببرد)
LEVEL_RULES = {
    1: {"max_level": 3, "max_shields": 3, "max_time": 120, "base_seconds": 40},
    2: {"max_level": 3, "max_shields": 3, "max_time": 120, "base_seconds": 30},
    3: {"max_level": 3, "max_shields": 3, "max_time": 120, "base_seconds": 22},
}
BONUS_PER_LINE = 2          # طبق نسخه‌ی فعلی بازی
SCORE_WIN_BONUS = 1000
SCORE_WIN_PER_UNIT = 25
SCORE_PARTIAL_PER_UNIT = 20
SCORE_PER_SECOND = 10
MAX_ROUND_DURATION_S = 60  # زمان کل یک دور، حتی با جایزهٔ پیشرفت، از یک دقیقه بیشتر نمی‌شود.
MAX_DURATION_GRACE_S = 5    # بافر کوتاه برای تأخیر شبکه؛ زمان بازی از سرور محاسبه می‌شود


def round_duration_seconds(seconds: int, bonus: int, bonus_awarded: int) -> int:
    """The server-owned round deadline, including earned time but capped at one minute."""
    base = max(0, int(seconds))
    earned = max(0, int(bonus)) * max(0, int(bonus_awarded))
    return min(MAX_ROUND_DURATION_S, base + earned)


from src.puzzles import MODE_NAMES  # noqa: E402

MODES = {"sort", "predict", "flash", "graph", "tree", "stack", "paging",
         "huffman", "dfa", "sortlive", "knapsack", "konigsberg", "schedule", "math", "trivia"}


@dataclass
class Round:
    puzzle: dict
    order: list[int]          # ترتیب درست: order[pos] = index خط
    shuffled: list[int]       # ترتیب نمایش: shuffled[pos] = index خط
    # (نقشهٔ برعکس: show_of[line_index] = جای نمایش) با shuffled_codes محاسبه می‌شود
    lines: list[str]
    seconds: int
    shields: int
    bonus: int
    started_at: float


def pick_puzzle(lang: str, level: int, mode: str, rng: random.Random | None = None) -> dict:
    """پازلِ همان بازیِ خواسته‌شده — از بانک ۱۵ بازی."""
    from src import puzzles
    return puzzles.get(mode, lang, int(level), rng)


def _permutation(n: int, rng: random.Random) -> list[int]:
    order = list(range(n))
    rng.shuffle(order)
    return order


_FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def _latin_digits(text: str) -> str:
    return str(text).translate(_FA_DIGITS)


def make_round(lang: str, level: int, mode: str, time_req: int, shields_req: int, bonus_req: int) -> tuple[Round, str]:
    """پازل را می‌سازد و کلید یکتای آن را برمی‌گرداند (همان در round_token قفل می‌شود)."""
    if lang not in {"js", "py", "cpp", "java"}:
        raise ValueError("زبان نامعتبر")
    if mode not in MODES:
        raise ValueError("حالت نامعتبر")
    rules = LEVEL_RULES.get(level, LEVEL_RULES[2])
    seconds = max(10, min(int(time_req or rules["base_seconds"]), rules["max_time"]))
    shields = max(0, min(int(shields_req), rules["max_shields"]))
    bonus = max(0, min(int(bonus_req), 6))

    # Never derive game randomness from wall-clock time or puzzle metadata.
    # This legacy builder is kept for compatibility even though new rounds use
    # quiz_games.build; both selection and presentation order use OS entropy.
    rng = random.SystemRandom()
    puzzle = pick_puzzle(lang, level, mode, rng)
    lines = [_latin_digits(l) for l in puzzle["code"].split("\n") if l.strip()]
    order = list(range(len(lines)))
    shuffled = order[:]
    while len(lines) > 1 and shuffled == order:
        rng.shuffle(shuffled)

    key = hashlib.sha256(
        json.dumps({"t": puzzle["title"], "c": puzzle["code"], "l": lang, "lv": level}, ensure_ascii=False).encode()
    ).hexdigest()

    rd = Round(puzzle=puzzle, order=order, shuffled=shuffled, lines=lines,
               seconds=seconds, shields=shields, bonus=bonus, started_at=time.time())
    return rd, key


def score_lines(rd: Round, seq: list[int]) -> tuple[int, int, bool]:
    """
    seq = ترتیبی که کاربر کلیک کرد (به‌صورت index-در-shuffled یا خطِ اصلی؟)
    کلاینت index اصلیِ خط را می‌فرستد (همان که در payload پازل دیده).
    برمی‌گرداند: (تعداد خطِ درست پشت‌سرهم از ابتدا, تعداد خطای رخ‌داده, برد؟)
    """
    if not isinstance(seq, list) or not all(isinstance(x, int) for x in seq):
        raise ValueError("seq نامعتبر")
    correct = list(range(len(rd.lines)))
    if len(seq) == len(correct) and seq == correct:
        return len(correct), 0, True
    # اولین جایی که مسیر از ترتیب درست جدا شده = خطا؛ بقیه نمایشی‌اند
    fixed = 0
    for i, v in enumerate(seq):
        if i < len(correct) and v == correct[i]:
            fixed += 1
        else:
            break
    return fixed, (1 if seq else 0), False


def score_breakdown(fixed: int, win: bool, seconds_left: int, total_units: int, *,
                    mistakes: int = 0, shields: int = 0,
                    shields_applicable: bool = False) -> dict[str, int | bool]:
    """Return the server score as explainable components; covered errors are not direct deductions."""
    win = bool(win)
    fixed_units = max(0, int(fixed))
    units = int(total_units)
    remaining = max(0, int(seconds_left))
    mistake_count = max(0, int(mistakes))
    shield_limit = max(0, int(shields))
    base = (SCORE_WIN_BONUS + units * SCORE_WIN_PER_UNIT if win
            else fixed_units * SCORE_PARTIAL_PER_UNIT)
    time_bonus = remaining * SCORE_PER_SECOND if win else 0
    shield_exhausted = bool(shields_applicable and mistake_count > shield_limit)
    return {
        "base_score": base,
        "time_bonus": time_bonus,
        "shield_effect": 0,
        "total": base + time_bonus,
        "win_base": SCORE_WIN_BONUS,
        "win_per_unit": SCORE_WIN_PER_UNIT,
        "partial_per_unit": SCORE_PARTIAL_PER_UNIT,
        "points_per_second": SCORE_PER_SECOND,
        "correct_units": fixed_units,
        "total_units": units,
        "seconds_left": remaining,
        "mistakes": mistake_count,
        "shields": shield_limit,
        "shields_applicable": bool(shields_applicable),
        "shields_exhausted": shield_exhausted,
        "win": win,
    }


def final_score(fixed: int, win: bool, seconds_left: int, total_lines: int) -> int:
    """Server-owned score. Client-provided score is never trusted."""
    return int(score_breakdown(fixed, win, seconds_left, total_lines)["total"])


def allowed_window(rd: Round) -> int:
    """پنجرهٔ مجاز از زمان شروع: زمان بازی + همهٔ جایزه‌ها + بافر."""
    return int(rd.seconds + rd.bonus * len(rd.lines) + MAX_DURATION_GRACE_S)


def shuffled_codes(rd: Round) -> list[str]:
    """خط‌های پازل به ترتيب نمایش (همان چیزی که کلاینت می‌بیند)."""
    return [rd.lines[i] for i in rd.shuffled]


def show_index_of(rd: Round) -> list[int]:
    """برای هر خطِ اصلی، جای آن در لیستِ نمایش. (برای امتیازدهی کلیک‌ها)"""
    pos = [0] * len(rd.lines)
    for show_i, orig_i in enumerate(rd.shuffled):
        pos[orig_i] = show_i
    return pos
