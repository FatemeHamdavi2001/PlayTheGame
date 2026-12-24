"""Unranked arithmetic and numerical-logic practice games.

These modes are intentionally separate from ``quiz_games.MODE_KINDS`` so the
contest game catalog and its selected games cannot be changed by free play.
"""
from __future__ import annotations

from fractions import Fraction
import math
import random
from typing import Any

LEVEL_NAMES = {1: "آسان", 2: "متوسط", 3: "سخت"}

GAMES: dict[str, dict[str, str]] = {
    "practice_calc": {
        "name": "محاسبهٔ سریع",
        "description": "جمع، تفریق، ضرب یا تقسیم دقیق را ذهنی و سریع حساب کن.",
    },
    "practice_sequence": {
        "name": "دنبالهٔ عددی",
        "description": "قاعدهٔ رشد دنباله را پیدا کن و عدد بعدی را بساز.",
    },
    "practice_fractions": {
        "name": "مقایسهٔ کسرها",
        "description": "با مقایسهٔ صورت و مخرج، کسر بزرگ‌تر را تشخیص بده.",
    },
    "practice_powers": {
        "name": "توان و ریشه",
        "description": "توان‌ها و ریشه‌های دقیق را در سه سطح تمرین کن.",
    },
    "practice_equation": {
        "name": "معادلهٔ ساده",
        "description": "مقدار مجهول را از یک معادلهٔ خطی پیدا کن.",
    },
    "practice_percent": {
        "name": "درصد",
        "description": "درصدهای رایج و محاسبهٔ درصد از یک مقدار را حل کن.",
    },
    "practice_units": {
        "name": "تبدیل واحد",
        "description": "واحدهای طول، جرم، گنجایش و زمان را تبدیل کن.",
    },
    "practice_probability": {
        "name": "احتمال",
        "description": "احتمال یک رخداد ساده را به صورت کسر به‌دست بیاور.",
    },
    "practice_number_logic": {
        "name": "منطق عددی",
        "description": "با سرنخ‌های عددی و قواعد بخش‌پذیری پاسخ را استنتاج کن.",
    },
}

CATEGORY = "محاسبات و منطق"


def _rng(rng: Any = None):
    return rng or random.SystemRandom()


def _format(value: int | float) -> str:
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value)


def _choice_ids(count: int, rng) -> list[str]:
    ids: list[str] = []
    while len(ids) < count:
        candidate = f"m{rng.randrange(10**9):09d}"
        if candidate not in ids:
            ids.append(candidate)
    return ids


def _distinct_options(answer: int | float, candidates: list[int | float], rng) -> list[dict[str, str]]:
    correct = _format(answer)
    values: list[str] = []
    for candidate in [answer, *candidates]:
        text = _format(candidate)
        if text not in values:
            values.append(text)
    delta = 1
    while len(values) < 4:
        text = _format(answer + delta)
        if text not in values:
            values.append(text)
        delta += 1
    values = values[:4]
    rng.shuffle(values)
    ids = _choice_ids(len(values), rng)
    return [{"id": ids[i], "text": text} for i, text in enumerate(values)]


def _text_options(answer: str, values: list[str], rng) -> list[dict[str, str]]:
    unique = list(dict.fromkeys([answer, *values]))
    fillers = ["هیچ‌کدام", "هر دو برابرند", "قابل تعیین نیست", "پاسخ دیگری است"]
    for filler in fillers:
        if len(unique) >= 4:
            break
        if filler not in unique:
            unique.append(filler)
    unique = unique[:4]
    rng.shuffle(unique)
    ids = _choice_ids(len(unique), rng)
    return [{"id": ids[i], "text": value} for i, value in enumerate(unique)]


def _probability_options(answer: str, candidates: list[Any], rng) -> list[dict[str, str]]:
    """Show four reduced, mathematically distinct probability choices."""
    correct = Fraction(str(answer))
    seen: set[Fraction] = set()
    labels: list[str] = []
    alternatives: list[Any] = [answer, *candidates]
    alternatives.extend(
        Fraction(numerator, denominator)
        for denominator in range(2, 10)
        for numerator in range(1, denominator)
    )
    for raw in alternatives:
        try:
            value = Fraction(str(raw))
        except (ValueError, ZeroDivisionError):
            continue
        if not 0 < value < 1 or value in seen:
            continue
        seen.add(value)
        labels.append(f"{value.numerator}/{value.denominator}")
        if len(labels) == 4:
            break
    correct_text = f"{correct.numerator}/{correct.denominator}"
    return _text_options(correct_text, labels, rng)


def _numeric_question(mode: str, level: int, rng) -> tuple[str, Any, list[Any], str]:
    if mode == "practice_calc":
        if level == 1:
            a, b = rng.randint(3, 30), rng.randint(2, 20)
            op = rng.choice(["+", "−"])
            answer = a + b if op == "+" else a - b
        elif level == 2:
            op = rng.choice(["+", "−", "×", "÷"])
            a, b = rng.randint(8, 80), rng.randint(2, 24)
            if op == "+": answer = a + b
            elif op == "−": answer = a - b
            elif op == "×": answer = a * b
            else:
                answer = rng.randint(2, 20)
                b = rng.randint(2, 12)
                a = answer * b
        else:
            op = rng.choice(["×", "÷", "+", "−"])
            if op == "×":
                a, b = rng.randint(12, 99), rng.randint(7, 35)
                answer = a * b
            elif op == "÷":
                answer, b = rng.randint(12, 70), rng.randint(3, 18)
                a = answer * b
            else:
                a, b = rng.randint(80, 700), rng.randint(35, 500)
                answer = a + b if op == "+" else a - b
        candidates = [answer - 1, answer + 1, answer + (2 if answer <= 0 else -2)]
        return f"حاصلِ {a} {op} {b} چیست؟", answer, candidates, f"پاسخ درست: {answer}"

    if mode == "practice_sequence":
        if level == 1:
            step = rng.randint(2, 9)
            start = rng.randint(1, 20)
            seq = [start + step * i for i in range(4)]
            answer = start + step * 4
            rule = f"هر بار {step} تا اضافه می‌شود."
            prompt_rule = "در دنبالهٔ حسابیِ زیر اختلاف جمله‌های پیاپی ثابت است."
        elif level == 2:
            start = rng.randint(2, 9)
            ratio = rng.randint(2, 4)
            seq = [start * ratio**i for i in range(4)]
            answer = start * ratio**4
            rule = f"هر عدد {ratio} برابر عدد قبلی است."
            prompt_rule = "در دنبالهٔ هندسیِ زیر نسبت جمله‌های پیاپی ثابت است."
        else:
            step1 = rng.randint(2, 7)
            step2 = rng.choice([value for value in range(3, 10) if value != step1])
            start = rng.randint(1, 12)
            seq = [start]
            for i in range(1, 4):
                seq.append(seq[-1] + (step1 if i % 2 else step2))
            answer = seq[-1] + step2
            rule = f"افزایش‌ها به‌ترتیب {step1} و {step2} هستند و تکرار می‌شوند."
            prompt_rule = "در دنبالهٔ زیر دو مقدار افزایش به‌صورت یکی‌درمیان تکرار می‌شوند."
        candidates = [answer - 1, answer + 1, answer + max(2, seq[-1] - seq[-2])]
        question = f"{prompt_rule} عدد بعدی چیست؟ دنباله: {', '.join(map(str, seq))}, ؟"
        return question, answer, candidates, f"{rule} پاسخ: {answer}"

    if mode == "practice_fractions":
        if level == 1:
            den1, den2 = rng.randint(3, 12), rng.randint(3, 12)
            n1, n2 = rng.randint(1, den1 - 1), rng.randint(1, den2 - 1)
        elif level == 2:
            den1, den2 = rng.randint(5, 24), rng.randint(5, 24)
            n1, n2 = rng.randint(1, den1 - 1), rng.randint(1, den2 - 1)
        else:
            den1, den2 = rng.randint(12, 60), rng.randint(12, 60)
            n1, n2 = rng.randint(2, den1 - 2), rng.randint(2, den2 - 2)
        left, right = n1 / den1, n2 / den2
        if math.isclose(left, right):
            alternatives = [value for value in range(1, den2) if not math.isclose(left, value / den2)]
            n2 = alternatives[0]
            right = n2 / den2
        if left > right:
            answer = "کسر اول بزرگ‌تر است"
        else:
            answer = "کسر دوم بزرگ‌تر است"
        question = f"کدام کسر بزرگ‌تر است؟  {n1}/{den1}  یا  {n2}/{den2}"
        options = _text_options(answer, ["کسر اول بزرگ‌تر است", "کسر دوم بزرگ‌تر است", "دو کسر برابرند", "مقایسه ممکن نیست"], rng)
        return question, answer, options, f"با ضرب‌متقاطع: {n1}×{den2} در برابر {n2}×{den1}. {answer}."

    if mode == "practice_powers":
        if level == 1:
            root = rng.randint(2, 12)
            if rng.choice((True, False)):
                question, answer = f"ریشهٔ دومِ {root * root} چند است؟", root
            else:
                question, answer = f"حاصلِ {root} به توان ۲ چیست؟", root * root
        elif level == 2:
            base = rng.randint(2, 9)
            exponent = rng.randint(2, 4)
            question, answer = f"حاصلِ {base} به توان {exponent} چیست؟", base**exponent
        else:
            root = rng.randint(3, 18)
            if rng.choice((True, False)):
                question, answer = f"ریشهٔ دومِ {root * root} چند است؟", root
            else:
                base = rng.randint(2, 12)
                exponent = rng.choice((3, 4, 5))
                question, answer = f"حاصلِ {base} به توان {exponent} چیست؟", base**exponent
        spread = max(2, abs(int(answer)) // 12)
        return question, answer, [answer - spread, answer + spread, answer + spread * 2], f"پاسخ درست: {answer}"

    if mode == "practice_equation":
        if level == 1:
            a, x, b = rng.randint(2, 7), rng.randint(1, 12), rng.randint(1, 12)
        elif level == 2:
            a, x, b = rng.randint(3, 12), rng.randint(-12, 18), rng.randint(5, 35)
        else:
            a, x, b = rng.randint(5, 24), rng.randint(-25, 35), rng.randint(20, 90)
        c = a * x + b
        sign = "+" if b >= 0 else "−"
        rhs = c
        question = f"در معادلهٔ {a}x {sign} {abs(b)} = {rhs}، مقدار x چند است؟"
        answer = x
        step = (f"{abs(b)} را از دو طرف کم کن" if b >= 0
                else f"{abs(b)} را به دو طرف معادله اضافه کن")
        return question, answer, [x - 2, x - 1, x + 1], (
            f"برای حذف جملهٔ ثابت، {step}؛ سپس بر {a} تقسیم کن تا x = {x} به‌دست بیاید."
        )

    if mode == "practice_percent":
        if level == 1:
            percent = rng.choice([10, 20, 25, 50])
            whole = rng.choice([40, 60, 80, 100, 120, 200])
        elif level == 2:
            percent = rng.choice([15, 30, 35, 40, 60, 75])
            whole = rng.choice([80, 120, 160, 200, 240, 400])
        else:
            percent = rng.randint(12, 88)
            whole = rng.choice([100, 200, 300, 500, 800])
        answer = percent * whole / 100
        candidates = [answer - 5, answer + 5, answer + 10]
        return f"{percent} درصدِ {whole} چند می‌شود؟", answer, candidates, f"{percent}/100 × {whole} = {_format(answer)}."

    if mode == "practice_units":
        conversions = [
            ("کیلومتر", "متر", 1000), ("متر", "سانتی‌متر", 100),
            ("کیلوگرم", "گرم", 1000), ("لیتر", "میلی‌لیتر", 1000),
            ("ساعت", "دقیقه", 60), ("دقیقه", "ثانیه", 60),
        ]
        unit_from, unit_to, factor = rng.choice(conversions)
        if level == 1:
            amount = rng.randint(1, 8)
        elif level == 2:
            amount = rng.randint(2, 25)
        else:
            amount = rng.randint(11, 90)
        answer = amount * factor
        return (f"{amount} {unit_from} چند {unit_to} است؟", answer,
                [answer + factor, answer - factor, answer + factor * 2],
                f"هر {unit_from} برابر {factor} {unit_to} است؛ پاسخ {answer} {unit_to} می‌شود.")

    if mode == "practice_probability":
        if level == 1:
            total, favorable = rng.choice([(4, 1), (4, 2), (6, 2), (6, 3), (8, 4)])
        elif level == 2:
            total = rng.randint(7, 15)
            favorable = rng.randint(1, total - 1)
        else:
            total = rng.randint(12, 30)
            favorable = rng.randint(1, total - 1)
        divisor = math.gcd(total, favorable)
        answer = f"{favorable // divisor}/{total // divisor}"
        question = f"اگر یک مهره را تصادفی و با احتمال برابر انتخاب کنیم، از {total} مهره، {favorable} مهرهٔ مطلوب است. احتمال انتخاب مهرهٔ مطلوب را ساده کن."
        options = _text_options(answer, [f"{favorable}/{total}", f"{total - favorable}/{total}", "1/2", "1/3"], rng)
        return question, answer, options, f"احتمال = حالت‌های مطلوب ÷ همهٔ حالت‌ها = {favorable}/{total} = {answer}."

    if mode == "practice_number_logic":
        if level == 1:
            target = rng.choice([15, 18, 21, 24, 27, 30, 36, 42])
            answer = target
            candidates = [target + 1, target + 2, target + 3]
            question = f"کوچک‌ترین عددِ بزرگ‌تر از {target - 1} که بر ۳ بخش‌پذیر است کدام است؟"
            choices = [target - 1, target, target + 1, target + 3]
            answer = target
        elif level == 2:
            base = rng.randint(2, 12)
            answer = base * (base + 1)
            question = f"اگر قاعده n × (n + 1) باشد، برای n = {base} پاسخ چیست؟"
            candidates = [answer - 1, answer + 1, answer + 2]
        else:
            base = rng.randint(5, 20)
            target = base * base + base
            question = f"اگر n عدد صحیح نامنفی باشد و n² + n = {target}، مقدار n چیست؟"
            answer = base
            candidates = [base - 2, base - 1, base + 1]
        return question, answer, (candidates if level != 1 else [x for x in choices if x != answer]), f"با به‌کارگیری شرط‌ها و قاعدهٔ عددی، پاسخ {answer} است."

    raise ValueError("بازی محاسباتی تعریف نشده است")


def build(mode: str, level: int, rng: Any = None) -> tuple[dict, dict]:
    """Build a safe multiple-choice math challenge plus its private answer."""
    if mode not in GAMES:
        raise ValueError("بازی محاسباتی انتخاب‌شده معتبر نیست")
    if type(level) is not int or level not in LEVEL_NAMES:
        raise ValueError("سطح بازی نامعتبر است")
    rng = _rng(rng)
    question, answer, candidates, explanation = _numeric_question(mode, level, rng)
    if mode == "practice_probability":
        choices = _probability_options(str(answer), list(candidates), rng)
    elif mode == "practice_fractions":
        options = candidates if isinstance(candidates, list) and candidates and isinstance(candidates[0], dict) else None
        choices = options or _text_options(str(answer), [
            "کسر اول بزرگ‌تر است", "کسر دوم بزرگ‌تر است", "دو کسر برابرند", "مقایسه ممکن نیست",
        ], rng)
    else:
        choices = _distinct_options(answer, list(candidates), rng)
    correct = next((item["id"] for item in choices if item["text"] == _format(answer)), None)
    if correct is None:
        correct = next((item["id"] for item in choices if item["text"] == str(answer)), None)
    if correct is None:
        # Textual comparison questions return their own, already shuffled choices.
        correct = next((item["id"] for item in choices if item["text"] == str(answer)), "")
    game = {
        "mode": mode,
        "name": GAMES[mode]["name"],
        "title": GAMES[mode]["name"],
        "kind": "math-practice-choice",
        "level": level,
        "level_name": LEVEL_NAMES[level],
        "language": "math",
        "language_name": "محاسبات",
        "prompt": question,
        "data": {"choices": choices},
    }
    private = {
        "choice": correct,
        "answer": str(answer),
        "explanation": explanation,
        "units": 1,
    }
    return game, private


def grade(mode: str, private: dict, response: Any) -> dict:
    """Return the same grading shape used by the coding practice games."""
    response = response if isinstance(response, dict) else {}
    correct = bool(str(response.get("choice") or "")
                   and str(response.get("choice")) == str(private.get("choice") or ""))
    return {
        "correct_units": 1 if correct else 0,
        "total_units": 1,
        "ratio": 1.0 if correct else 0.0,
        "full": correct,
        "mistake": bool(response.get("choice")) and not correct,
        "explanation": str(private.get("explanation") or "")[:500],
    }
