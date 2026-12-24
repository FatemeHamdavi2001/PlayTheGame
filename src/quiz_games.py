"""Server-owned content and grading for the 15 distinct competition games.

The browser receives only a sanitized ``game`` description. Answers and scoring
metadata remain in the server-side rounds table and are evaluated here.
"""
from __future__ import annotations

import ast
import itertools
import random
import re
from typing import Any

from src import puzzles

MODE_NAMES = puzzles.MODE_NAMES
MODE_KINDS = {
    "sort": "reorder",
    "predict": "choice",
    "flash": "memory",
    "graph": "path",
    "tree": "traversal",
    "stack": "stack",
    "paging": "paging",
    "huffman": "decode",
    "dfa": "automaton",
    "sortlive": "sort-live",
    "knapsack": "knapsack",
    "konigsberg": "euler",
    "schedule": "schedule",
    "math": "math-choice",
    "trivia": "trivia-choice",
}

# These modes spend a shield when an interaction reports an objectively wrong
# answer; the server applies the same limit independently. The reorder modes
# (sort/sortlive) intentionally allow retries without consuming shields.
SHIELDED_MODES = frozenset({
    "predict", "flash", "graph", "tree", "stack", "paging", "huffman",
    "dfa", "konigsberg", "math", "trivia",
})

LEVEL_NAMES = {1: "آسان", 2: "متوسط", 3: "سخت"}
LANG_NAMES = {"js": "JavaScript", "py": "Python", "cpp": "C++", "java": "Java"}


def _rng(rng=None):
    return rng or random.SystemRandom()


def _lines(code: str) -> list[str]:
    return [line.rstrip() for line in str(code).splitlines() if line.strip()]


def _unique_ids(prefix: str, count: int, rng) -> list[str]:
    """Generate distinct opaque IDs even if the random source collides."""
    ids: list[str] = []
    while len(ids) < count:
        candidate = f"{prefix}{rng.randrange(10**9):09d}"
        if candidate not in ids:
            ids.append(candidate)
    return ids


def _choice_payload(options: list[str], answer: str, rng) -> tuple[list[dict], str]:
    """Create shuffled public choices whose ids do not encode the answer."""
    values = list(dict.fromkeys(str(x) for x in options))
    if str(answer) not in values:
        values.insert(0, str(answer))
    rng.shuffle(values)
    ids = _unique_ids("o", len(values), rng)
    choices = [{"id": ids[i], "text": value} for i, value in enumerate(values)]
    correct_id = ids[values.index(str(answer))]
    return choices, correct_id


_CHALLENGE_BANK = {
    "math": {
        1: [
            ("چند بیت در یک بایت استاندارد جا می‌شود؟", "8", ["4", "8", "16", "32"]),
            ("عدد ده‌دهی ۱۳ در مبنای دودویی کدام است؟", "1101", ["1011", "1101", "1110", "1001"]),
            ("حاصل ۳ به توان ۲ چیست؟", "9", ["6", "8", "9", "12"]),
        ],
        2: [
            ("چند زیرمجموعهٔ دوعضوی از ۶ عضو می‌توان ساخت؟", "15", ["12", "15", "18", "36"]),
            ("جمع اعداد ۱ تا ۱۰ چند می‌شود؟", "55", ["45", "50", "55", "60"]),
            ("۲۰ درصدِ ۲۵۰ چقدر است؟", "50", ["25", "40", "50", "75"]),
        ],
        3: [
            ("با فرض T(1)=Θ(1)، طبق قضیهٔ مستر T(n)=2T(n/2)+n چه مرتبه‌ای دارد؟", "Θ(n log n)", ["Θ(log n)", "Θ(n)", "Θ(n log n)", "Θ(n²)"]),
            ("حاصل ۲ به توان ۱۰ چیست؟", "1024", ["512", "1000", "1024", "2048"]),
            ("در یک درخت دودویی کامل با ۳۱ گره، چند برگ وجود دارد؟", "16", ["8", "15", "16", "31"]),
        ],
    },
    "trivia": {
        1: [
            ("کدام سرویس نام دامنه را به نشانی IP پیدا می‌کند؟", "DNS", ["DNS", "HTML", "GPU", "USB"]),
            ("کدام سیاره به حلقه‌های درخشانش معروف است؟", "زحل", ["مریخ", "زهره", "زحل", "عطارد"]),
            ("کاوشگر Perseverance روی کدام سیاره فرود آمد؟", "مریخ", ["مریخ", "مشتری", "زحل", "نپتون"]),
        ],
        2: [
            ("کدام سیاره بزرگ‌ترین سیارهٔ منظومهٔ شمسی است؟", "مشتری", ["زمین", "زحل", "مشتری", "نپتون"]),
            ("کدام قطعه معمولاً هزاران عملیات مشابه را هم‌زمان انجام می‌دهد؟", "GPU", ["GPU", "صفحه‌کلید", "SSD", "روتر"]),
            ("کدام الگوریتم در گرافِ بدون وزن کوتاه‌ترین مسیر را پیدا می‌کند؟", "BFS", ["BFS", "DFS", "Quick sort", "Binary search"]),
        ],
        3: [
            ("پیچیدگی پیمایش BFS در گراف با فهرست مجاورت چیست؟", "O(V + E)", ["O(V + E)", "O(V² + E)", "O(log V)", "O(E²)"]),
            ("الگوریتم اقلیدس مستقیماً برای یافتن چه چیزی به‌کار می‌رود؟", "ب.م.م دو عدد", ["کمترین مضرب مشترک سه عدد", "ب.م.م دو عدد", "عدد اول بعدی", "ریشهٔ دوم"]),
            ("در نظریهٔ CAP، کدام سه ویژگی کنار هم بررسی می‌شوند؟", "سازگاری، دسترس‌پذیری و تحمل پارتیشن", ["سرعت، حافظه و پهنای‌باند", "سازگاری، دسترس‌پذیری و تحمل پارتیشن", "رمزنگاری، فشرده‌سازی و مسیریابی", "گره، یال و وزن"]),
        ],
    },
}


def _challenge_spec(mode: str, level: int, rng) -> tuple[str, str, list[str]]:
    """Pick a short math or science/CS trivia challenge for the chosen tier."""
    return rng.choice(_CHALLENGE_BANK[mode][level])


def _code_distractors(output: str) -> list[str]:
    """Build three distinct, plausible outputs without explanatory clues."""
    text = str(output)
    variants = []
    match = re.search(r"-?\d+", text)
    if match:
        number = int(match.group(0))
        for delta in (1, -1, 2, -2, 3, -3):
            variants.append(text[:match.start()] + str(number + delta) + text[match.end():])
    variants.extend([text + "\n0", text + "\n1", text + "\n2", "[]", "None", "undefined"])
    out = []
    for candidate in variants:
        if candidate != text and candidate not in out:
            out.append(candidate)
        if len(out) == 3:
            break
    suffix = 1
    while len(out) < 3:
        candidate = f"{text}\n{suffix}"
        if candidate != text and candidate not in out:
            out.append(candidate)
        suffix += 1
    return out


def _graph_spec(level: int) -> dict:
    specs = {
        1: {
            "nodes": ["A", "B", "C", "D"],
            "edges": [["A", "B", 1], ["B", "D", 2], ["A", "C", 2],
                      ["C", "D", 6], ["B", "C", 5], ["A", "D", 7]],
            "start": "A", "goal": "D",
        },
        2: {
            "nodes": ["A", "B", "C", "D", "E", "F"],
            "edges": [["A", "B", 1], ["A", "C", 4], ["B", "C", 2],
                      ["B", "D", 5], ["C", "D", 2], ["C", "E", 6],
                      ["D", "E", 1], ["D", "F", 7], ["E", "F", 2]],
            "start": "A", "goal": "F",
        },
        3: {
            "nodes": ["A", "B", "C", "D", "E", "F"],
            "edges": [["A", "B", 2], ["A", "C", 5], ["B", "C", 1],
                      ["B", "D", 4], ["C", "D", 2], ["C", "E", 6],
                      ["D", "E", 1], ["D", "F", 5], ["E", "F", 2],
                      ["B", "E", 7]],
            "start": "A", "goal": "F",
        },
    }
    return specs[level]


def _shortest_paths(nodes: list[str], edges: list[list[Any]], start: str, goal: str):
    graph = {n: [] for n in nodes}
    for a, b, weight in edges:
        graph[a].append((b, int(weight)))
        graph[b].append((a, int(weight)))
    best = [10**9]
    paths: list[list[str]] = []

    def walk(node: str, seen: set[str], path: list[str], cost: int):
        if cost > best[0]:
            return
        if node == goal:
            if cost < best[0]:
                best[0] = cost
                paths.clear()
            if cost == best[0]:
                paths.append(path[:])
            return
        for neighbor, weight in graph[node]:
            if neighbor not in seen:
                walk(neighbor, seen | {neighbor}, path + [neighbor], cost + weight)

    walk(start, {start}, [start], 0)
    return best[0], paths, graph


def _tree(level: int, rng) -> tuple[list[dict], str, list[str]]:
    size = {1: 7, 2: 9, 3: 11}[level]
    values = sorted(rng.sample(range(10, 99), size))
    nodes: list[dict] = []

    internal = []

    def build(lo: int, hi: int, parent=None, depth=0):
        if lo >= hi:
            return None
        mid = (lo + hi) // 2
        node = {"id": f"n{values[mid]}", "value": values[mid], "left": None, "right": None,
                "parent": parent, "depth": depth}
        internal.append(node)
        node["left"] = build(lo, mid, node["id"], depth + 1)
        node["right"] = build(mid + 1, hi, node["id"], depth + 1)
        return node

    root = build(0, len(values))
    orders: dict[str, list[str]] = {"inorder": [], "preorder": [], "postorder": []}

    def walk(node):
        if not node:
            return
        orders["preorder"].append(node["id"])
        walk(node["left"])
        orders["inorder"].append(node["id"])
        walk(node["right"])
        orders["postorder"].append(node["id"])

    walk(root)
    traversal = {1: "inorder", 2: "preorder", 3: "postorder"}[level]
    public_nodes = [{"id": node["id"], "value": node["value"],
                     "left": node["left"]["id"] if node["left"] else None,
                     "right": node["right"]["id"] if node["right"] else None,
                     "parent": node["parent"], "depth": node["depth"]}
                    for node in internal]
    return public_nodes, traversal, orders[traversal]


def _stack_game(level: int, rng) -> tuple[list[dict], list[int]]:
    sizes = {1: 5, 2: 8, 3: 11}[level]
    ops, stack, output = [], [], []
    next_value = 0
    for i in range(sizes):
        # Keep every round solvable and produce at least three visible outputs.
        can_pop = bool(stack)
        should_pop = can_pop and (i % 3 == 2 or i == sizes - 1)
        if should_pop:
            value = stack.pop()
            ops.append({"op": "pop", "label": "POP · برداشتن از بالای پشته"})
            output.append(value)
        else:
            next_value += rng.randint(2, 9)
            stack.append(next_value)
            ops.append({"op": "push", "value": next_value, "label": f"PUSH · {next_value} را وارد پشته کن"})
    while stack:
        value = stack.pop()
        ops.append({"op": "pop", "label": "POP · برداشتن از بالای پشته"})
        output.append(value)
    return ops, output


def _paging_answer(refs: list[int], capacity: int, policy: str) -> list[int]:
    frames: list[int] = []  # LRU order: least recently used first
    fifo: list[int] = []
    victims: list[int] = []
    for index, page in enumerate(refs):
        if page in frames:
            if policy == "LRU":
                frames.remove(page)
                frames.append(page)
            continue
        if len(frames) < capacity:
            frames.append(page)
            fifo.append(page)
            continue
        if policy == "FIFO":
            victim = fifo.pop(0)
            frames.remove(victim)
        elif policy == "LRU":
            victim = frames.pop(0)
        else:  # OPT
            def next_use(candidate):
                try:
                    return refs.index(candidate, index + 1)
                except ValueError:
                    return 10**6
            victim = max(frames, key=next_use)
            frames.remove(victim)
            if victim in fifo:
                fifo.remove(victim)
        victims.append(victim)
        frames.append(page)
        fifo.append(page)
    return victims


def _knapsack_items(level: int) -> tuple[list[dict], int]:
    data = {
        1: (6, [("a", "چراغ", 2, 6), ("b", "نقشه", 3, 8), ("c", "آب", 1, 3), ("d", "ابزار", 4, 9)]),
        2: (9, [("a", "چراغ", 3, 8), ("b", "نقشه", 4, 10), ("c", "آب", 2, 5),
                ("d", "غذا", 5, 12), ("e", "ابزار", 6, 14)]),
        3: (12, [("a", "چراغ", 4, 10), ("b", "نقشه", 3, 8), ("c", "آب", 5, 12),
                 ("d", "غذا", 6, 15), ("e", "ابزار", 7, 17), ("f", "طناب", 2, 5)]),
    }
    capacity, raw = data[level]
    items = [{"id": i, "name": name, "weight": w, "value": v} for i, name, w, v in raw]
    optimum = 0
    for mask in range(1 << len(items)):
        weight = value = 0
        for i, item in enumerate(items):
            if mask & (1 << i):
                weight += item["weight"]
                value += item["value"]
        if weight <= capacity:
            optimum = max(optimum, value)
    return items, optimum


def _euler_graph(level: int) -> dict:
    # Each graph is connected; levels 2 and 3 intentionally have four odd vertices.
    specs = {
        1: (["A", "B", "C", "D"], [["A", "B"], ["B", "C"], ["C", "D"]]),
        2: (["A", "B", "C", "D"], [["A", "B"], ["B", "C"], ["C", "D"], ["D", "A"], ["A", "C"], ["B", "D"]]),
        3: (["A", "B", "C", "D", "E"], [["A", "B"], ["A", "C"], ["A", "D"], ["B", "C"], ["B", "E"], ["C", "D"], ["D", "E"]]),
    }
    nodes, edges = specs[level]
    degrees = {node: 0 for node in nodes}
    for a, b in edges:
        degrees[a] += 1
        degrees[b] += 1
    odd = sorted(node for node, degree in degrees.items() if degree % 2)
    possible = len(odd) in (0, 2)
    return {"nodes": nodes, "edges": edges, "degrees": degrees, "odd": odd, "possible": possible}


def _schedule_jobs(level: int) -> tuple[list[dict], int]:
    jobs = {
        1: [("a", "A", 1, 3, 4), ("b", "B", 2, 5, 8), ("c", "C", 4, 6, 5), ("d", "D", 6, 8, 6)],
        2: [("a", "A", 1, 4, 7), ("b", "B", 3, 5, 5), ("c", "C", 0, 6, 9),
            ("d", "D", 5, 7, 6), ("e", "E", 8, 10, 8), ("f", "F", 7, 9, 4)],
        3: [("a", "A", 1, 4, 8), ("b", "B", 3, 5, 6), ("c", "C", 0, 6, 11),
            ("d", "D", 5, 7, 7), ("e", "E", 6, 9, 9), ("f", "F", 8, 10, 7),
            ("g", "G", 10, 12, 8)],
    }[level]
    items = [{"id": ident, "name": name, "start": start, "end": end, "value": value}
             for ident, name, start, end, value in jobs]
    best = 0
    for mask in range(1 << len(items)):
        selected = [items[i] for i in range(len(items)) if mask & (1 << i)]
        ordered = sorted(selected, key=lambda x: (x["start"], x["end"]))
        if all(a["end"] <= b["start"] for a, b in zip(ordered, ordered[1:])):
            best = max(best, sum(x["value"] for x in selected))
    return items, best


def build(mode: str, lang: str, level: int, rng=None) -> tuple[dict, dict]:
    """Return (public_game, private_answer)."""
    rng = _rng(rng)
    if mode not in MODE_KINDS:
        raise ValueError("بازی نامعتبر است")
    if lang not in LANG_NAMES:
        raise ValueError("زبان نامعتبر است")
    if level not in (1, 2, 3):
        raise ValueError("سطح نامعتبر است")

    base = {
        "mode": mode, "name": MODE_NAMES[mode], "kind": MODE_KINDS[mode],
        "level": level, "level_name": LEVEL_NAMES[level], "language": lang,
        "language_name": LANG_NAMES[lang],
    }

    if mode in ("math", "trivia"):
        prompt, answer, options = _challenge_spec(mode, level, rng)
        choices, correct_id = _choice_payload(options, answer, rng)
        base.update(prompt=prompt, title=MODE_NAMES[mode],
                    data={"choices": choices, "language": lang})
        return base, {"choice": correct_id, "units": 1,
                      "explanation": f"پاسخ درست: {answer}"}

    if mode == "sort":
        item = puzzles.get("sort", lang, level, rng)
        lines = _lines(item["code"])
        if len(lines) < 2:
            raise ValueError("پازل مرتب‌سازی باید دست‌کم دو خط داشته باشد")
        original = list(range(len(lines)))
        rng.shuffle(original)
        ids_by_line = dict(enumerate(_unique_ids("i", len(lines), rng)))
        items = [{"id": ids_by_line[i], "text": lines[i]} for i in original]
        answer_order = [ids_by_line[i] for i in range(len(lines))]
        base.update(prompt="خط‌های برنامه را به ترتیب درست بچین.", title=item["title"],
                    data={"items": items, "language": lang})
        return base, {
            "order": answer_order, "units": len(answer_order), "explanation": item["code"],
            "language": lang,
        }

    if mode in ("predict", "flash"):
        item = puzzles.get("predict" if mode == "predict" else "sort", lang, level, rng)
        code = _lines(item["code"])
        output = item["output"]
        if mode == "predict":
            pred = puzzles.get("predict", lang, level, rng)
            code, output = _lines(pred["code"]), pred["output"]
            options = list(pred.get("choices") or [])
        else:
            options = [output, *_code_distractors(output)]
        options = list(dict.fromkeys(str(x) for x in options))
        if output not in options:
            options.insert(0, output)
        while len(options) < 4:
            options.append(f"خروجی جایگزین {len(options)}")
        options = options[:4]
        choices, correct_id = _choice_payload(options, output, rng)
        if mode == "predict":
            base.update(prompt="این کد چه خروجی‌ای می‌دهد؟", title="حدس خروجی",
                        data={"code": "\n".join(code), "choices": choices, "language": lang})
            return base, {"choice": correct_id, "units": 1, "explanation": output}
        base.update(prompt="کد را چند ثانیه ببین؛ بعد از حافظه خروجی‌اش را انتخاب کن.", title="فینال حافظه‌ای",
                    data={"preview": "\n".join(code), "preview_seconds": {1: 6, 2: 5, 3: 4}[level],
                          "choices": choices, "language": lang})
        return base, {"choice": correct_id, "units": 1, "explanation": output}

    if mode == "graph":
        spec = _graph_spec(level)
        optimum, paths, _ = _shortest_paths(spec["nodes"], spec["edges"], spec["start"], spec["goal"])
        base.update(prompt="کوتاه‌ترین مسیر از شروع تا مقصد را انتخاب کن.", title="مسیر گمشده",
                    data={"nodes": spec["nodes"], "edges": spec["edges"], "start": spec["start"], "goal": spec["goal"]})
        return base, {"paths": paths, "optimal_cost": optimum, "units": max(1, len(paths[0]) - 1),
                      "explanation": f"کم‌هزینه‌ترین مسیر: {' → '.join(paths[0])} (هزینهٔ {optimum})"}

    if mode == "tree":
        nodes, traversal, order = _tree(level, rng)
        names = {"inorder": "میان‌ترتیب (چپ، ریشه، راست)",
                 "preorder": "پیش‌ترتیب (ریشه، چپ، راست)",
                 "postorder": "پس‌ترتیب (چپ، راست، ریشه)"}
        base.update(prompt=f"گره‌ها را به ترتیب پیمایش {names[traversal]} انتخاب کن.",
                    title="پیمایش درخت جست‌وجوی دودویی", data={"nodes": nodes, "root": nodes[0]["id"], "traversal": traversal})
        return base, {"order": order, "units": len(order), "explanation": " → ".join(order)}

    if mode == "stack":
        ops, output = _stack_game(level, rng)
        base.update(prompt="با اجرای عمل‌های پشته، خروجی‌های POP را به‌ترتیب انتخاب کن.",
                    title="پشتهٔ LIFO", data={"operations": ops, "values": sorted(set(output + [max(output or [0]) + 2, 99]))})
        return base, {"sequence": output, "units": len(output), "explanation": "خروجی POP: " + "، ".join(map(str, output))}

    if mode == "paging":
        refs = {
            1: [1, 2, 3, 1, 4, 2, 5],
            2: [1, 2, 3, 2, 4, 1, 5, 2, 1],
            # Keep every OPT replacement decision unique: first evict page 1,
            # then page 2; the remaining suffix pages are all cache hits.
            3: [1, 2, 3, 4, 5, 4, 3, 2, 6, 5, 4, 3],
        }[level]
        capacity = {1: 3, 2: 3, 3: 4}[level]
        policy = {1: "FIFO", 2: "LRU", 3: "OPT"}[level]
        victims = _paging_answer(refs, capacity, policy)
        base.update(prompt="شبیه‌سازی کن؛ هرجا قاب‌ها پر شدند، صفحهٔ قربانی را انتخاب کن.",
                    title="جایگزینی صفحه", data={"references": refs, "capacity": capacity, "policy": policy})
        return base, {"victims": victims, "units": max(1, len(victims)),
                      "explanation": f"صفحه‌های جایگزین‌شده با {policy}: " + "، ".join(map(str, victims))}

    if mode == "huffman":
        variants = {
            1: ({"A": "0", "B": "10", "C": "11"}, "CABBA"),
            2: ({"A": "0", "B": "10", "C": "110", "D": "111"}, "DABCD"),
            3: ({"A": "0", "B": "10", "C": "110", "D": "1110", "E": "1111"}, "DECADE"),
        }
        codes, message = variants[level]
        bits = "".join(codes[ch] for ch in message)
        base.update(prompt="رشتهٔ بیتی را با جدول کد هافمن به متن تبدیل کن.", title="رمزگشایی هافمن",
                    data={"codes": codes, "bits": bits})
        return base, {"text": message, "units": len(message), "explanation": message}

    if mode == "dfa":
        text = {1: "101", 2: "11010", 3: "1011010011"}[level]
        transitions = {"q0": {"0": "q0", "1": "q1"}, "q1": {"0": "q1", "1": "q0"}}
        state = "q0"
        path = []
        for char in text:
            state = transitions[state][char]
            path.append(state)
        base.update(prompt="رشته را در DFA دنبال کن و حالت مقصد هر گام را انتخاب کن.",
                    title="ماشین حالت — زوج بودن تعداد ۱ها",
                    data={"states": ["q0", "q1"], "alphabet": ["0", "1"], "input": text,
                          "start": "q0", "accepting": ["q0"], "transitions": transitions})
        return base, {"states": path, "units": len(path) + 1, "accepted": state == "q0",
                      "explanation": f"مسیر حالت‌ها: q0 → {' → '.join(path)}؛ رشته {'پذیرفته می‌شود' if state == 'q0' else 'رد می‌شود'}"}

    if mode == "sortlive":
        # Each question is tuned so its minimum adjacent-swap count equals n−1,
        # the visible progress denominator used by this mode.
        values = {1: [2, 4, 1, 3], 2: [4, 1, 2, 5, 3], 3: [4, 3, 1, 2, 5, 6]}[level]
        base.update(prompt="با جابه‌جایی همسایه‌ها، آرایه را صعودی مرتب کن.", title="مرتب‌سازی زنده — Bubble sort",
                    data={"values": values, "algorithm": "جابه‌جایی خانه‌های کنار هم"})
        return base, {"sorted": sorted(values), "units": len(values) - 1,
                      "explanation": "ترتیب نهایی: " + "، ".join(map(str, sorted(values)))}

    if mode == "knapsack":
        items, optimum = _knapsack_items(level)
        base.update(prompt="آیتم‌ها را انتخاب کن؛ ارزش را بیشینه کن و از ظرفیت نگذَر.",
                    title="کوله‌پشتی ۰/۱", data={"items": items, "capacity": {1: 6, 2: 9, 3: 12}[level]})
        return base, {"optimal_value": optimum, "items": items, "capacity": {1: 6, 2: 9, 3: 12}[level],
                      "units": max(1, optimum), "explanation": f"بهترین ارزش ممکن: {optimum}"}

    if mode == "konigsberg":
        spec = _euler_graph(level)
        base.update(prompt="گره‌های با درجهٔ فرد را مشخص کن و بگو آیا مسیر اویلری ممکن است؟",
                    title="پل‌های کونیگزبرگ", data={"nodes": spec["nodes"], "edges": spec["edges"]})
        return base, {"odd": spec["odd"], "possible": spec["possible"], "units": len(spec["nodes"]) + 1,
                      "explanation": f"گره‌های فرد: {', '.join(spec['odd']) or 'هیچ‌کدام'}؛ {'مسیر ممکن است' if spec['possible'] else 'مسیر اویلری ممکن نیست'}"}

    if mode == "schedule":
        jobs, optimum = _schedule_jobs(level)
        base.update(prompt="بازهٔ هر کار نیم‌باز [شروع، پایان) است؛ پایان یک کار با شروع کار بعدی تداخل ندارد. کارهای بدون هم‌پوشانی را انتخاب کن تا مجموع ارزش بیشینه شود.",
                    title="زمان‌بندی پردازش‌ها", data={"jobs": jobs})
        return base, {"optimal_value": optimum, "jobs": jobs, "units": max(1, optimum),
                      "explanation": f"بیشترین ارزش زمان‌بندی: {optimum}"}

    raise ValueError("بازی تعریف نشده است")


_C_STYLE_DECLARATION = re.compile(
    r"^(?P<indent>[ \t]*)"
    r"(?P<prefix>(?:(?:const|let|final)\s+)*?)"
    r"(?:(?P<type>(?:(?:unsigned|signed)\s+)*(?:long\s+long|long|short|int|float|double|boolean|bool|char|byte|size_t|String)"
    r"(?:\s*\[\s*\])*)\s+)?"
    r"(?P<name>[A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*(?P<value>.+?)\s*;?\s*$"
)
_C_STYLE_SCALAR_LITERAL = re.compile(
    r"""^\s*(?:
        [+-]?(?:
            0[xX][0-9A-Fa-f]+
            | 0[bB][01]+
            | (?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?
        )(?:[uUlLfFdD]+)?
        | "(?:\\.|[^"\\])*"
        | '(?:\\.|[^'\\])*'
        | true | false | null | nullptr
    )\s*$""",
    re.VERBOSE,
)


def _constant_expression(expression: str) -> bool:
    """Accept only scalar literal initializers; never calls, names, or allocations."""
    return _C_STYLE_SCALAR_LITERAL.fullmatch(expression.strip()) is not None


def _immutable_literal(value: Any) -> bool:
    if type(value) in (type(None), bool, int, float, complex, str, bytes):
        return True
    if type(value) is tuple:
        return all(_immutable_literal(item) for item in value)
    if type(value) is frozenset:
        return all(_immutable_literal(item) for item in value)
    return False


def _simple_literal_binding(line: str, language: str) -> tuple[str, str] | None:
    """Return (target name, indentation) for a side-effect-free simple binding."""
    indent = line[:len(line) - len(line.lstrip(" \t"))]
    source = line.strip()
    if language == "py":
        try:
            statements = ast.parse(source).body
        except (SyntaxError, ValueError, TypeError):
            return None
        if len(statements) != 1 or not isinstance(statements[0], ast.Assign):
            return None
        assignment = statements[0]
        if len(assignment.targets) != 1 or not isinstance(assignment.targets[0], ast.Name):
            return None
        try:
            value = ast.literal_eval(assignment.value)
        except (ValueError, TypeError, MemoryError, RecursionError):
            return None
        if not _immutable_literal(value):
            return None
        name = assignment.targets[0].id
        if name.startswith("__") and name.endswith("__"):
            return None
        return name, indent

    if language not in {"js", "java", "cpp"}:
        return None
    match = _C_STYLE_DECLARATION.fullmatch(line)
    if not match or not _constant_expression(match.group("value")):
        return None
    prefix = match.group("prefix").split()
    type_name = (match.group("type") or "").strip()
    if language == "js":
        if len(prefix) != 1 or prefix[0] not in {"const", "let"} or type_name:
            return None
    elif language == "java":
        if len(prefix) > 1 or any(word != "final" for word in prefix):
            return None
        java_type = type_name.replace("[]", "").strip()
        if java_type not in {"int", "float", "double", "boolean", "char", "byte", "short", "long", "String"}:
            return None
        if "[]" in type_name and match.group("value").strip().rstrip(";").strip() != "null":
            return None
    else:
        if len(prefix) > 1 or any(word != "const" for word in prefix):
            return None
        cpp_type = " ".join(type_name.split())
        if cpp_type not in {
            "int", "float", "double", "bool", "char", "short", "long", "long long", "size_t",
            "signed int", "unsigned int", "signed char", "unsigned char",
            "signed short", "unsigned short", "signed long", "unsigned long",
            "signed long long", "unsigned long long",
        }:
            return None
    name = match.group("name")
    if name.startswith("__") and name.endswith("__"):
        return None
    return name, match.group("indent")


def _sort_language(private: dict, code: str) -> str:
    language = private.get("language")
    if language in LANG_NAMES:
        return language
    # Compatibility for already-issued rounds created before language was kept
    # in the private answer payload. Unknown snippets fail closed as Python.
    if re.search(r"^\s*#include\b|\bstd::|\bint\s+main\s*\(", code, re.MULTILINE):
        return "cpp"
    if re.search(r"\bpublic\s+class\b|\bSystem\.(?:out|in)\b", code):
        return "java"
    if re.search(r"^\s*(?:const|let|var)\s+[A-Za-z_$]", code, re.MULTILINE):
        return "js"
    return "py"


def _independent_sort_reorder(expected: list[str], got: list[str], private: dict) -> bool:
    """Allow only permutations confined to a run of independent literal bindings."""
    if len(got) != len(expected) or len(set(expected)) != len(expected) or set(got) != set(expected):
        return False
    changed = [index for index, (wanted, received) in enumerate(zip(expected, got)) if wanted != received]
    if not changed:
        return False

    code_lines = _lines(private.get("explanation", ""))
    if len(code_lines) != len(expected):
        return False
    first, last = changed[0], changed[-1]
    if set(got[first:last + 1]) != set(expected[first:last + 1]):
        return False

    language = _sort_language(private, "\n".join(code_lines))
    code = str(private.get("explanation") or "")
    if language == "py" and any(
        token in code for token in (
            "locals", "globals", "vars", "eval", "exec", "dir", "__dict__",
            "__annotations__", "currentframe", "_getframe", "f_locals", "co_varnames",
        )
    ):
        return False
    id_to_line = dict(zip(expected, code_lines))
    bindings = [
        _simple_literal_binding(id_to_line[line_id], language)
        for line_id in expected[first:last + 1]
    ]
    if any(binding is None for binding in bindings):
        return False
    names = [binding[0] for binding in bindings]
    indents = [binding[1] for binding in bindings]
    return len(set(names)) == len(names) and len(set(indents)) == 1


def grade(mode: str, private: dict, response: Any) -> dict:
    """Grade a public response against server-only answer data.

    Returns progress units and a safe explanation. Invalid/malformed responses
    always receive zero progress; the caller still controls retries and timing.
    """
    if not isinstance(response, dict):
        response = {}
    total = max(1, int(private.get("units") or 1))
    correct = 0
    full = False

    def seq(value, key):
        got = value.get(key, [])
        return [str(x) for x in got] if isinstance(got, list) else []

    mistake = False
    if mode == "sort":
        expected = [str(x) for x in private.get("order", [])]
        got = seq(response, "order")
        full = (len(got) == len(expected) and got == expected) or _independent_sort_reorder(
            expected, got, private,
        )
        correct = total if full else _prefix(got, expected)
        mistake = correct < len(got)
    elif mode in ("predict", "flash", "math", "trivia"):
        full = str(response.get("choice", "")) == str(private.get("choice", ""))
        correct = total if full else 0
        mistake = bool(response.get("choice")) and not full
    elif mode == "graph":
        got = seq(response, "path")
        paths = private.get("paths", [])
        best_prefix = max((_prefix(got, [str(x) for x in p]) for p in paths), default=0)
        correct = min(total, best_prefix - 1) if best_prefix else 0
        full = any(got == p for p in paths)
        expected_start = str(paths[0][0]) if paths and paths[0] else ""
        mistake = bool(got) and (got[0] != expected_start or correct < max(0, len(got) - 1))
    elif mode == "tree":
        expected = [str(x) for x in private.get("order", [])]
        got = seq(response, "order")
        correct = _prefix(got, expected)
        full = len(got) == len(expected) and got == expected
        mistake = correct < len(got)
    elif mode == "stack":
        expected = [str(x) for x in private.get("sequence", [])]
        got = [str(x) for x in response.get("sequence", [])] if isinstance(response.get("sequence"), list) else []
        correct = _prefix(got, expected)
        full = len(got) == len(expected) and got == expected
        mistake = correct < len(got)
    elif mode == "paging":
        expected = [str(x) for x in private.get("victims", [])]
        got = [str(x) for x in response.get("victims", [])] if isinstance(response.get("victims"), list) else []
        correct = _prefix(got, expected)
        full = len(got) == len(expected) and got == expected
        mistake = correct < len(got)
    elif mode == "huffman":
        expected = str(private.get("text", ""))
        got = str(response.get("text", ""))[:200]
        correct = _prefix(list(got), list(expected))
        full = got == expected
        mistake = correct < len(got)
    elif mode == "dfa":
        expected = [str(x) for x in private.get("states", [])]
        got = seq(response, "states")
        path_score = _prefix(got, expected)
        path_complete = len(got) == len(expected) and got == expected
        accepted = response.get("accepted")
        accept_matches = isinstance(accepted, bool) and accepted == bool(private.get("accepted"))
        # The final accept/reject decision is a unit only after the full input
        # has been traversed; an intermediate state must not earn it early.
        correct = min(total, path_score + (1 if path_complete and accept_matches else 0))
        full = path_complete and accept_matches
        mistake = path_score < len(got) or (path_complete and not accept_matches)
    elif mode == "sortlive":
        expected = [int(x) for x in private.get("sorted", [])]
        raw = response.get("values")
        got = raw if isinstance(raw, list) and all(type(x) is int for x in raw) else []
        if len(got) == len(expected) and sorted(got) == sorted(expected):
            full = got == expected
            correct = total if full else 0
        elif "values" in response:
            mistake = True
    elif mode == "knapsack":
        items = {str(x["id"]): x for x in private.get("items", [])}
        chosen = seq(response, "selected")
        if len(set(chosen)) == len(chosen) and all(x in items for x in chosen):
            weight = sum(int(items[x]["weight"]) for x in chosen)
            value = sum(int(items[x]["value"]) for x in chosen)
            if weight <= int(private.get("capacity", 0)):
                correct = min(total, value)
                full = value == int(private.get("optimal_value", 0))
            else:
                mistake = True
        elif "selected" in response:
            mistake = True
    elif mode == "konigsberg":
        expected = set(str(x) for x in private.get("odd", []))
        got = set(seq(response, "odd"))
        node_count = max(0, total - 1)
        correct = max(0, node_count - len(expected.symmetric_difference(got)))
        possible = response.get("possible")
        possible_matches = isinstance(possible, bool) and possible == bool(private.get("possible"))
        if possible_matches:
            correct += 1
        full = got == expected and possible_matches
        mistake = ("odd" in response or "possible" in response) and not full
    elif mode == "schedule":
        jobs = {str(x["id"]): x for x in private.get("jobs", [])}
        chosen = seq(response, "selected")
        if len(set(chosen)) == len(chosen) and all(x in jobs for x in chosen):
            selected = sorted((jobs[x] for x in chosen), key=lambda x: (x["start"], x["end"]))
            valid = all(int(a["end"]) <= int(b["start"]) for a, b in zip(selected, selected[1:]))
            value = sum(int(x["value"]) for x in selected)
            if valid:
                correct = min(total, value)
                full = value == int(private.get("optimal_value", 0))
            else:
                mistake = True
        elif "selected" in response:
            mistake = True

    correct = max(0, min(total, int(correct)))
    return {
        "correct_units": correct,
        "total_units": total,
        "ratio": correct / total,
        "full": bool(full and correct >= total),
        "mistake": bool(mistake),
        "explanation": str(private.get("explanation", ""))[:500],
    }


def _prefix(got, expected) -> int:
    count = 0
    for a, b in zip(got, expected):
        if a != b:
            break
        count += 1
    return count
