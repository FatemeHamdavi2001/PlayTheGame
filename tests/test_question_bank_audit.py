"""Regression coverage for every served contest and free-play question bank."""
from __future__ import annotations

import ast
from fractions import Fraction
import math
import random
import re
import unittest

from src import practice_games, puzzles, quiz_games


class _FixedRng:
    """Choose a requested static bank item and make generated IDs reproducible."""

    def __init__(self, selected=None, draws=None):
        self.selected = selected
        self.draws = iter(draws if draws is not None else range(10_000))

    def choice(self, values):
        return self.selected if self.selected in values else values[0]

    @staticmethod
    def shuffle(values):
        # Stable order is useful here; production shuffling has separate tests.
        return None

    def randrange(self, stop):
        return next(self.draws) % stop


class QuestionBankAuditTest(unittest.TestCase):
    languages = tuple(quiz_games.LANG_NAMES)
    levels = (1, 2, 3)
    choice_modes = {"predict", "flash", "math", "trivia"}

    def _correct_response(self, mode, private):
        if mode in self.choice_modes:
            return {"choice": private["choice"]}
        if mode == "sort":
            return {"order": list(private["order"])}
        if mode == "graph":
            return {"path": list(private["paths"][0])}
        if mode == "tree":
            return {"order": list(private["order"])}
        if mode == "stack":
            return {"sequence": list(private["sequence"])}
        if mode == "paging":
            return {"victims": list(private["victims"])}
        if mode == "huffman":
            return {"text": private["text"]}
        if mode == "dfa":
            return {"states": list(private["states"]), "accepted": private["accepted"]}
        if mode == "sortlive":
            return {"values": list(private["sorted"])}
        if mode == "knapsack":
            items = private["items"]
            for mask in range(1 << len(items)):
                selected = [item for i, item in enumerate(items) if mask & (1 << i)]
                weight = sum(item["weight"] for item in selected)
                value = sum(item["value"] for item in selected)
                if weight <= private["capacity"] and value == private["optimal_value"]:
                    return {"selected": [item["id"] for item in selected]}
        if mode == "konigsberg":
            return {"odd": list(private["odd"]), "possible": private["possible"]}
        if mode == "schedule":
            jobs = private["jobs"]
            for mask in range(1 << len(jobs)):
                selected = [job for i, job in enumerate(jobs) if mask & (1 << i)]
                ordered = sorted(selected, key=lambda job: (job["start"], job["end"]))
                compatible = all(
                    left["end"] <= right["start"]
                    for left, right in zip(ordered, ordered[1:])
                )
                if compatible and sum(job["value"] for job in selected) == private["optimal_value"]:
                    return {"selected": [job["id"] for job in selected]}
        self.fail(f"No correct-response builder for {mode}")

    def _audit_choices(self, mode, game, private):
        choices = game["data"].get("choices")
        self.assertIsInstance(choices, list)
        self.assertEqual(len(choices), 4)
        self.assertTrue(all(isinstance(item.get("text"), str) and item["text"].strip()
                            for item in choices))
        self.assertEqual(len({item["text"] for item in choices}), 4)
        ids = [item.get("id") for item in choices]
        self.assertTrue(all(isinstance(value, str) and value for value in ids))
        self.assertEqual(len(set(ids)), 4)
        self.assertEqual(sum(value == private.get("choice") for value in ids), 1)
        if mode in {"predict", "flash"}:
            self.assertEqual(
                sum(item["text"] == private["explanation"] for item in choices), 1,
                (mode, game["language"], game["level"], game.get("title")),
            )
        elif mode in {"math", "trivia"}:
            answer = private["explanation"].partition(": ")[2]
            self.assertTrue(answer)
            self.assertEqual(sum(item["text"] == answer for item in choices), 1)

    def _audit_contest_question(self, mode, language, level, game, private):
        identifier = f"{mode}/{language}/L{level}"
        self.assertEqual(game["mode"], mode, identifier)
        self.assertEqual(game["language"], language, identifier)
        self.assertEqual(game["level"], level, identifier)
        self.assertEqual(game["level_name"], quiz_games.LEVEL_NAMES[level], identifier)
        self.assertIsInstance(game.get("prompt"), str)
        self.assertTrue(game["prompt"].strip(), identifier)
        self.assertIsInstance(game.get("title"), str)
        self.assertTrue(game["title"].strip(), identifier)
        self.assertNotIn("answer", game, identifier)
        self.assertNotIn("private", game, identifier)
        self.assertNotIn("correct_order", game, identifier)
        self.assertGreaterEqual(private.get("units", 0), 1, identifier)
        data = game.get("data")
        self.assertIsInstance(data, dict, identifier)
        units = private["units"]

        if mode in self.choice_modes:
            self._audit_choices(mode, game, private)
        elif mode == "sort":
            items = data.get("items", [])
            ids = [item.get("id") for item in items]
            self.assertGreaterEqual(len(items), 2, identifier)
            self.assertEqual(len(set(ids)), len(items), identifier)
            self.assertTrue(all(item.get("text", "").strip() for item in items), identifier)
            self.assertEqual(len(private["order"]), len(items), identifier)
            self.assertEqual(set(private["order"]), set(ids), identifier)
            by_id = {item["id"]: item["text"] for item in items}
            ordered_lines = [by_id[item_id] for item_id in private["order"]]
            self.assertEqual(ordered_lines, quiz_games._lines(private["explanation"]), identifier)
            self.assertEqual(units, len(items), identifier)
        elif mode == "graph":
            nodes = data["nodes"]
            edges = data["edges"]
            self.assertEqual(len(nodes), len(set(nodes)), identifier)
            edge_weights = {}
            for left, right, weight in edges:
                self.assertIn(left, nodes, identifier)
                self.assertIn(right, nodes, identifier)
                self.assertGreater(weight, 0, identifier)
                edge_weights[frozenset((left, right))] = weight
            all_paths = []

            def walk(node, seen, path, cost):
                if node == data["goal"]:
                    all_paths.append((cost, tuple(path)))
                    return
                for left, right, weight in edges:
                    neighbor = right if left == node else left if right == node else None
                    if neighbor is not None and neighbor not in seen:
                        walk(neighbor, seen | {neighbor}, path + [neighbor], cost + weight)

            walk(data["start"], {data["start"]}, [data["start"]], 0)
            optimum = min(cost for cost, _ in all_paths)
            expected_paths = {path for cost, path in all_paths if cost == optimum}
            actual_paths = {tuple(path) for path in private["paths"]}
            self.assertEqual(actual_paths, expected_paths, identifier)
            self.assertEqual(private["optimal_cost"], optimum, identifier)
            path_lengths = {len(path) - 1 for path in actual_paths}
            self.assertEqual(len(path_lengths), 1, identifier)
            self.assertEqual(units, next(iter(path_lengths)), identifier)
        elif mode == "tree":
            nodes = data["nodes"]
            by_id = {node["id"]: node for node in nodes}
            self.assertEqual(len(by_id), len(nodes), identifier)
            self.assertEqual(data["root"], nodes[0]["id"], identifier)
            for node in nodes:
                for child in (node["left"], node["right"]):
                    self.assertTrue(child is None or child in by_id, identifier)
            order = []

            def visit(node_id):
                if node_id is None:
                    return
                node = by_id[node_id]
                if data["traversal"] == "preorder":
                    order.append(node_id)
                visit(node["left"])
                if data["traversal"] == "inorder":
                    order.append(node_id)
                visit(node["right"])
                if data["traversal"] == "postorder":
                    order.append(node_id)

            visit(data["root"])
            self.assertEqual(private["order"], order, identifier)
            self.assertEqual(len(order), len(nodes), identifier)
            self.assertEqual(units, len(nodes), identifier)
        elif mode == "stack":
            values = []
            outputs = []
            for op in data["operations"]:
                if op["op"] == "push":
                    values.append(op["value"])
                else:
                    self.assertEqual(op["op"], "pop", identifier)
                    self.assertTrue(values, identifier)
                    outputs.append(values.pop())
            self.assertFalse(values, identifier)
            self.assertEqual(outputs, private["sequence"], identifier)
            self.assertTrue(set(outputs).issubset(set(data["values"])), identifier)
            self.assertEqual(units, len(outputs), identifier)
        elif mode == "paging":
            refs = data["references"]
            capacity = data["capacity"]
            policy = data["policy"]

            def victim_sequences(index, frames):
                if index >= len(refs):
                    return {()}
                page = refs[index]
                current = list(frames)
                if page in current:
                    if policy == "LRU":
                        current.remove(page)
                        current.append(page)
                    return victim_sequences(index + 1, tuple(current))
                if len(current) < capacity:
                    current.append(page)
                    return victim_sequences(index + 1, tuple(current))
                if policy == "FIFO":
                    candidates = [current[0]]
                elif policy == "LRU":
                    candidates = [current[0]]
                else:
                    def next_use(candidate):
                        try:
                            return refs.index(candidate, index + 1)
                        except ValueError:
                            return math.inf
                    farthest = max(next_use(candidate) for candidate in current)
                    candidates = [candidate for candidate in current
                                  if next_use(candidate) == farthest]
                outcomes = set()
                for victim in candidates:
                    updated = current[:]
                    updated.remove(victim)
                    updated.append(page)
                    outcomes.update(
                        (victim,) + sequence
                        for sequence in victim_sequences(index + 1, tuple(updated))
                    )
                return outcomes

            possible = victim_sequences(0, ())
            self.assertIn(tuple(private["victims"]), possible, identifier)
            if policy == "OPT":
                self.assertEqual(len(possible), 1,
                                 f"OPT has equally correct victim sequences: {identifier}: {possible}")
            self.assertEqual(units, len(private["victims"]), identifier)
            self.assertGreater(units, 0, identifier)
        elif mode == "huffman":
            codes = data["codes"]
            self.assertTrue(codes, identifier)
            self.assertEqual(len(set(codes.values())), len(codes), identifier)
            for letter, code in codes.items():
                self.assertTrue(code and set(code) <= {"0", "1"}, identifier)
                for other_letter, other_code in codes.items():
                    if letter != other_letter:
                        self.assertFalse(other_code.startswith(code), identifier)
            decoded = []
            buffer = ""
            reverse = {code: letter for letter, code in codes.items()}
            for bit in data["bits"]:
                buffer += bit
                if buffer in reverse:
                    decoded.append(reverse[buffer])
                    buffer = ""
            self.assertEqual(buffer, "", identifier)
            self.assertEqual("".join(decoded), private["text"], identifier)
            self.assertEqual("".join(codes[letter] for letter in private["text"]), data["bits"], identifier)
            self.assertEqual(units, len(private["text"]), identifier)
        elif mode == "dfa":
            state = data["start"]
            path = []
            for symbol in data["input"]:
                self.assertIn(symbol, data["transitions"][state], identifier)
                state = data["transitions"][state][symbol]
                path.append(state)
            self.assertEqual(private["states"], path, identifier)
            self.assertEqual(private["accepted"], state in data["accepting"], identifier)
            self.assertEqual(units, len(data["input"]) + 1, identifier)
        elif mode == "sortlive":
            values = data["values"]
            self.assertEqual(private["sorted"], sorted(values), identifier)
            inversions = sum(
                values[left] > values[right]
                for left in range(len(values))
                for right in range(left + 1, len(values))
            )
            self.assertGreater(inversions, 0, identifier)
            self.assertEqual(units, len(values) - 1, identifier)
            self.assertEqual(units, inversions, identifier)
        elif mode == "knapsack":
            items = data["items"]
            self.assertEqual(items, private["items"], identifier)
            self.assertEqual(data["capacity"], private["capacity"], identifier)
            optimum = 0
            for mask in range(1 << len(items)):
                selected = [item for i, item in enumerate(items) if mask & (1 << i)]
                if sum(item["weight"] for item in selected) <= data["capacity"]:
                    optimum = max(optimum, sum(item["value"] for item in selected))
            self.assertEqual(private["optimal_value"], optimum, identifier)
            self.assertEqual(units, optimum, identifier)
        elif mode == "konigsberg":
            nodes = data["nodes"]
            degrees = {node: 0 for node in nodes}
            adjacency = {node: set() for node in nodes}
            for left, right in data["edges"]:
                degrees[left] += 1
                degrees[right] += 1
                adjacency[left].add(right)
                adjacency[right].add(left)
            seen = set()
            pending = [nodes[0]]
            while pending:
                node = pending.pop()
                if node not in seen:
                    seen.add(node)
                    pending.extend(adjacency[node] - seen)
            self.assertEqual(seen, set(nodes), identifier)
            odd = sorted(node for node, degree in degrees.items() if degree % 2)
            self.assertEqual(set(private["odd"]), set(odd), identifier)
            self.assertEqual(private["possible"], len(odd) in (0, 2), identifier)
            self.assertEqual(units, len(nodes) + 1, identifier)
        elif mode == "schedule":
            jobs = data["jobs"]
            self.assertIn("[شروع، پایان)", game["prompt"], identifier)
            self.assertIn("تداخل ندارد", game["prompt"], identifier)
            optimum = 0
            for mask in range(1 << len(jobs)):
                selected = [job for i, job in enumerate(jobs) if mask & (1 << i)]
                ordered = sorted(selected, key=lambda job: (job["start"], job["end"]))
                compatible = all(
                    left["end"] <= right["start"]
                    for left, right in zip(ordered, ordered[1:])
                )
                if compatible:
                    optimum = max(optimum, sum(job["value"] for job in selected))
            self.assertEqual(private["optimal_value"], optimum, identifier)
            self.assertEqual(units, optimum, identifier)
        else:
            self.fail(f"Unhandled contest mode {mode}")

        response = self._correct_response(mode, private)
        result = quiz_games.grade(mode, private, response)
        self.assertTrue(result["full"], (identifier, result))
        self.assertEqual(result["total_units"], units, identifier)

    def test_every_contest_game_language_level_and_generated_variant(self):
        # 15 modes × 4 code-language settings × 3 selected difficulty tiers.
        configurations = 0
        for mode in quiz_games.MODE_KINDS:
            for language in self.languages:
                for level in self.levels:
                    configurations += 1
                    for seed in range(24):
                        with self.subTest(mode=mode, language=language, level=level, seed=seed):
                            game, private = quiz_games.build(
                                mode, language, level, random.Random(seed),
                            )
                            self._audit_contest_question(mode, language, level, game, private)
        self.assertEqual(configurations, 15 * 4 * 3)

    def test_every_code_puzzle_pool_entry_is_complete_and_served_at_its_tier(self):
        expected_outputs = {
            "جمع یک آرایه": "Sum: 108",
            "زوج یا فرد": "odd",
            "مربع اعداد": "1 4 9 16 25",
            "فاکتوریل": "6! = 720\nDigits: 3",
            "FizzBuzz": "1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz\n11\nFizz\n13\n14\nFizzBuzz",
            "فیبوناچی": "0, 1, 1, 2, 3, 5, 8, 13, 21, 34",
            "بزرگ‌ترین عدد": "Max: 74",
            "جمع لیست": "Sum: 108",
            "معکوس رشته": "retupmoc",
            "اعداد اول": "[2, 3, 5, 7, 11, 13, 17, 19]",
            "فیبوناچی بازگشتی": "[0, 1, 1, 2, 3, 5, 8, 13, 21, 34]",
            "حلقهٔ جمع": "Sum: 55",
            "بررسی زوج": "even",
            "بیشینه در آرایه": "Max: 9",
            "چاپ اعداد": "1 2 3 4 5",
            "جمع ارقام": "Digit sum: 29",
            "آرایهٔ معکوس": "[8, 6, 4, 2]",
        }
        seen_titles_by_level = {level: set() for level in self.levels}
        titles_by_language_level = {}
        for language in self.languages:
            for level in self.levels:
                pool = puzzles.BUILDERS["sort"](language, level)
                self.assertTrue(pool, (language, level))
                for item in pool:
                    identifier = f"{language}/L{level}/{item['title']}"
                    self.assertIn(item["title"], expected_outputs, identifier)
                    self.assertEqual(item["output"], expected_outputs[item["title"]], identifier)
                    self.assertTrue(item["code"].strip(), identifier)
                    self.assertGreaterEqual(len(quiz_games._lines(item["code"])), 2, identifier)
                    self.assertNotIn("…", item["code"], identifier)
                    self.assertNotIn("…", item["output"], identifier)
                    self.assertNotIn("...", item["output"], identifier)
                    seen_titles_by_level[level].add(item["title"])
                    titles_by_language_level.setdefault((language, level), set()).add(item["title"])
                    if language == "py":
                        ast.parse(item["code"])
                    elif language == "cpp":
                        self.assertIn("#include", item["code"], identifier)
                        self.assertIn("int main()", item["code"], identifier)
                        self.assertIn("return 0;", item["code"], identifier)
                    elif language == "java":
                        self.assertIn("public class Main", item["code"], identifier)
                        self.assertIn("public static void main", item["code"], identifier)

                    # Exercise each static item through both current contest paths;
                    # flash reuses the same complete, language-specific program bank.
                    for mode in ("sort", "flash"):
                        game, private = quiz_games.build(
                            mode, language, level, _FixedRng(selected=item),
                        )
                        self.assertEqual(game["language"], language, identifier)
                        self.assertEqual(game["level"], level, identifier)
                        if mode == "sort":
                            by_id = {entry["id"]: entry["text"] for entry in game["data"]["items"]}
                            ordered = [by_id[item_id] for item_id in private["order"]]
                            self.assertEqual(ordered, quiz_games._lines(item["code"]), identifier)
                            self.assertEqual(private["explanation"], item["code"], identifier)
                        else:
                            self.assertEqual(game["data"]["preview"], "\n".join(quiz_games._lines(item["code"])), identifier)
                            self.assertEqual(private["explanation"], item["output"], identifier)
                            self._audit_choices(mode, game, private)
        self.assertEqual(set(seen_titles_by_level), set(self.levels))
        for level in self.levels:
            self.assertTrue(seen_titles_by_level[level], level)
        for language in self.languages:
            tiers = [titles_by_language_level[(language, level)] for level in self.levels]
            for left in range(len(tiers)):
                for right in range(left + 1, len(tiers)):
                    self.assertFalse(tiers[left] & tiers[right], (language, left + 1, right + 1))

        expected_predict_outputs = {1: "[2, 4, 6]", 2: "36", 3: "6"}
        signatures = {language: set() for language in self.languages}
        for language in self.languages:
            for level in self.levels:
                pool = puzzles.BUILDERS["predict"](language, level)
                self.assertEqual(len(pool), 1, (language, level))
                item = pool[0]
                identifier = f"predict/{language}/L{level}/{item['title']}"
                self.assertEqual(item["output"], expected_predict_outputs[level], identifier)
                self.assertEqual(len(item["choices"]), 4, identifier)
                self.assertEqual(len(set(item["choices"])), 4, identifier)
                self.assertEqual(item["choices"].count(item["output"]), 1, identifier)
                self.assertTrue(item["code"].strip(), identifier)
                if language == "py":
                    ast.parse(item["code"])
                elif language == "cpp":
                    self.assertIn("#include <iostream>", item["code"], identifier)
                    self.assertIn("int main()", item["code"], identifier)
                    self.assertIn("return 0;", item["code"], identifier)
                elif language == "java":
                    self.assertIn("public class Main", item["code"], identifier)
                    self.assertIn("public static void main", item["code"], identifier)
                game, private = quiz_games.build("predict", language, level, random.Random(27))
                self.assertEqual(game["level"], level, identifier)
                self.assertEqual(game["language"], language, identifier)
                self.assertEqual(game["data"]["code"], "\n".join(quiz_games._lines(item["code"])), identifier)
                self.assertEqual(private["explanation"], item["output"], identifier)
                self._audit_choices("predict", game, private)
                signatures[language].add(game["data"]["code"])
            self.assertEqual(len(signatures[language]), 3, language)

    def test_static_math_and_trivia_bank_answers_are_unique_and_tiered(self):
        expected_answers = {
            "math": {
                "چند بیت در یک بایت استاندارد جا می‌شود؟": "8",
                "عدد ده‌دهی ۱۳ در مبنای دودویی کدام است؟": "1101",
                "حاصل ۳ به توان ۲ چیست؟": "9",
                "چند زیرمجموعهٔ دوعضوی از ۶ عضو می‌توان ساخت؟": "15",
                "جمع اعداد ۱ تا ۱۰ چند می‌شود؟": "55",
                "۲۰ درصدِ ۲۵۰ چقدر است؟": "50",
                "با فرض T(1)=Θ(1)، طبق قضیهٔ مستر T(n)=2T(n/2)+n چه مرتبه‌ای دارد؟": "Θ(n log n)",
                "حاصل ۲ به توان ۱۰ چیست؟": "1024",
                "در یک درخت دودویی کامل با ۳۱ گره، چند برگ وجود دارد؟": "16",
            },
            "trivia": {
                "کدام سرویس نام دامنه را به نشانی IP پیدا می‌کند؟": "DNS",
                "کدام سیاره به حلقه‌های درخشانش معروف است؟": "زحل",
                "کاوشگر Perseverance روی کدام سیاره فرود آمد؟": "مریخ",
                "کدام سیاره بزرگ‌ترین سیارهٔ منظومهٔ شمسی است؟": "مشتری",
                "کدام قطعه معمولاً هزاران عملیات مشابه را هم‌زمان انجام می‌دهد؟": "GPU",
                "کدام الگوریتم در گرافِ بدون وزن کوتاه‌ترین مسیر را پیدا می‌کند؟": "BFS",
                "پیچیدگی پیمایش BFS در گراف با فهرست مجاورت چیست؟": "O(V + E)",
                "الگوریتم اقلیدس مستقیماً برای یافتن چه چیزی به‌کار می‌رود؟": "ب.م.م دو عدد",
                "در نظریهٔ CAP، کدام سه ویژگی کنار هم بررسی می‌شوند؟": "سازگاری، دسترس‌پذیری و تحمل پارتیشن",
            },
        }
        for mode, levels in quiz_games._CHALLENGE_BANK.items():
            seen_prompts = set()
            for level in self.levels:
                questions = levels[level]
                self.assertEqual(len(questions), 3, f"{mode}/L{level}")
                for index, (prompt, answer, options) in enumerate(questions, 1):
                    identifier = f"{mode}/L{level}/Q{index}"
                    self.assertTrue(prompt.strip(), identifier)
                    self.assertTrue(answer.strip(), identifier)
                    self.assertNotIn(prompt, seen_prompts, identifier)
                    seen_prompts.add(prompt)
                    self.assertEqual(len(options), 4, identifier)
                    self.assertEqual(len(set(options)), 4, identifier)
                    self.assertEqual(options.count(answer), 1, identifier)
                    self.assertEqual(expected_answers[mode].get(prompt), answer, identifier)
                    self.assertNotIn("…", prompt, identifier)
                    self.assertNotIn("…", answer, identifier)
                    if mode == "math" and prompt.startswith("عدد ده‌دهی"):
                        self.assertEqual(int(answer, 2), 13, identifier)
                        self.assertEqual(len({int(option, 2) for option in options}), 4, identifier)
                    elif mode == "math" and all(option.isdigit() for option in options):
                        self.assertEqual(len({int(option) for option in options}), 4, identifier)
                    if mode == "math" and "T(n)=" in prompt:
                        self.assertIn("T(1)=Θ(1)", prompt, identifier)

                # The admin-selected tier is the actual bank key used to serve the question.
                for seed in range(24):
                    game, private = quiz_games.build(mode, "js", level, random.Random(seed))
                    self.assertEqual(game["level"], level, f"{mode}/js/L{level}")
                    self.assertIn(game["prompt"], {row[0] for row in questions})
                    self._audit_choices(mode, game, private)

    def _expected_practice_answer(self, mode, level, prompt):
        if mode == "practice_calc":
            match = re.search(r"حاصلِ\s+(\d+)\s+([+−×÷])\s+(\d+)", prompt)
            self.assertIsNotNone(match, prompt)
            left, operator, right = match.groups()
            left, right = int(left), int(right)
            return {"+": Fraction(left + right), "−": Fraction(left - right),
                    "×": Fraction(left * right), "÷": Fraction(left, right)}[operator]
        if mode == "practice_sequence":
            match = re.search(r"دنباله:\s*([\d, ]+),\s*؟", prompt)
            self.assertIsNotNone(match, prompt)
            terms = [int(value) for value in re.findall(r"\d+", match.group(1))]
            self.assertEqual(len(terms), 4, prompt)
            differences = [right - left for left, right in zip(terms, terms[1:])]
            if level == 1:
                self.assertEqual(differences, [differences[0]] * 3, prompt)
                return Fraction(terms[-1] + differences[0])
            if level == 2:
                ratio = Fraction(terms[1], terms[0])
                self.assertEqual([Fraction(terms[i + 1], terms[i]) for i in range(3)], [ratio] * 3, prompt)
                return Fraction(terms[-1]) * ratio
            self.assertEqual(differences[0], differences[2], prompt)
            self.assertNotEqual(differences[0], differences[1], prompt)
            return Fraction(terms[-1] + differences[1])
        if mode == "practice_fractions":
            fractions = re.findall(r"(\d+)/(\d+)", prompt)
            self.assertEqual(len(fractions), 2, prompt)
            return ("کسر اول بزرگ‌تر است" if Fraction(*map(int, fractions[0]))
                    > Fraction(*map(int, fractions[1])) else "کسر دوم بزرگ‌تر است")
        if mode == "practice_powers":
            root = re.search(r"ریشهٔ دومِ\s+(\d+)\s+چند است", prompt)
            if root:
                value = int(root.group(1))
                answer = math.isqrt(value)
                self.assertEqual(answer * answer, value, prompt)
                return Fraction(answer)
            power = re.search(r"حاصلِ\s+(\d+)\s+به توان\s+(\d+)", prompt)
            self.assertIsNotNone(power, prompt)
            base, exponent = map(int, power.groups())
            return Fraction(base**exponent)
        if mode == "practice_equation":
            match = re.search(r"معادلهٔ\s+(\d+)x\s+([+−])\s+(\d+)\s*=\s*(-?\d+)", prompt)
            self.assertIsNotNone(match, prompt)
            coefficient, sign, constant, rhs = match.groups()
            constant = int(constant) * (1 if sign == "+" else -1)
            return Fraction(int(rhs) - constant, int(coefficient))
        if mode == "practice_percent":
            match = re.search(r"(\d+) درصدِ (\d+) چند می‌شود", prompt)
            self.assertIsNotNone(match, prompt)
            percent, whole = map(int, match.groups())
            return Fraction(percent * whole, 100)
        if mode == "practice_units":
            match = re.search(r"(\d+) (\S+) چند (\S+) است", prompt)
            self.assertIsNotNone(match, prompt)
            amount, unit_from, unit_to = match.groups()
            factor = {
                ("کیلومتر", "متر"): 1000,
                ("متر", "سانتی‌متر"): 100,
                ("کیلوگرم", "گرم"): 1000,
                ("لیتر", "میلی‌لیتر"): 1000,
                ("ساعت", "دقیقه"): 60,
                ("دقیقه", "ثانیه"): 60,
            }[(unit_from, unit_to)]
            return Fraction(int(amount) * factor)
        if mode == "practice_probability":
            match = re.search(r"از (\d+) مهره، (\d+) مهرهٔ مطلوب است", prompt)
            self.assertIsNotNone(match, prompt)
            total, favorable = map(int, match.groups())
            return Fraction(favorable, total)
        if mode == "practice_number_logic":
            if level == 1:
                lower = re.search(r"بزرگ‌تر از (\d+) که بر ۳ بخش‌پذیر است", prompt)
                self.assertIsNotNone(lower, prompt)
                bound = int(lower.group(1))
                return Fraction((bound // 3 + 1) * 3)
            if level == 2:
                base = re.search(r"n = (\d+) پاسخ چیست", prompt)
                self.assertIsNotNone(base, prompt)
                value = int(base.group(1))
                return Fraction(value * (value + 1))
            target = re.search(r"n² \+ n = (\d+)", prompt)
            self.assertIsNotNone(target, prompt)
            discriminant = 1 + 4 * int(target.group(1))
            root = math.isqrt(discriminant)
            self.assertEqual(root * root, discriminant, prompt)
            self.assertEqual((root - 1) % 2, 0, prompt)
            return Fraction(root - 1, 2)
        self.fail(f"Unhandled practice game {mode}")

    def test_every_practice_generator_has_complete_unambiguous_answers_and_options(self):
        self.assertEqual(len(practice_games.GAMES), 9)
        for mode in practice_games.GAMES:
            for level in self.levels:
                for seed in range(160):
                    identifier = f"{mode}/math/L{level}/seed{seed}"
                    with self.subTest(identifier=identifier):
                        game, private = practice_games.build(mode, level, random.Random(seed))
                        self.assertEqual(game["mode"], mode, identifier)
                        self.assertEqual(game["language"], "math", identifier)
                        self.assertEqual(game["level"], level, identifier)
                        self.assertEqual(game["level_name"], practice_games.LEVEL_NAMES[level], identifier)
                        self.assertTrue(game["prompt"].strip(), identifier)
                        self.assertTrue(game["title"].strip(), identifier)
                        self.assertNotIn("answer", game, identifier)
                        self.assertNotIn("private", game, identifier)
                        choices = game["data"]["choices"]
                        self.assertEqual(len(choices), 4, identifier)
                        self.assertEqual(len({choice["text"] for choice in choices}), 4, identifier)
                        self.assertEqual(len({choice["id"] for choice in choices}), 4, identifier)
                        correct = [choice for choice in choices if choice["id"] == private["choice"]]
                        self.assertEqual(len(correct), 1, identifier)
                        expected = self._expected_practice_answer(mode, level, game["prompt"])
                        if mode == "practice_fractions":
                            self.assertEqual(private["answer"], expected, identifier)
                            self.assertEqual(correct[0]["text"], expected, identifier)
                            self.assertIn("کدام کسر بزرگ‌تر است؟", game["prompt"], identifier)
                        else:
                            self.assertEqual(Fraction(private["answer"]), expected, identifier)
                            values = [Fraction(choice["text"]) for choice in choices]
                            self.assertEqual(len(set(values)), 4, identifier)
                            self.assertEqual(values.count(expected), 1, identifier)
                            self.assertEqual(Fraction(correct[0]["text"]), expected, identifier)
                        if mode == "practice_sequence":
                            if level == 1:
                                self.assertIn("اختلاف جمله‌های پیاپی ثابت است", game["prompt"], identifier)
                            elif level == 2:
                                self.assertIn("نسبت جمله‌های پیاپی ثابت است", game["prompt"], identifier)
                            else:
                                self.assertIn("یکی‌درمیان تکرار می‌شوند", game["prompt"], identifier)
                        if mode == "practice_probability":
                            self.assertIn("تصادفی و با احتمال برابر", game["prompt"], identifier)
                        self.assertEqual(private["units"], 1, identifier)
                        self.assertTrue(practice_games.grade(
                            mode, private, {"choice": private["choice"]},
                        )["full"], identifier)

    def test_opt_page_replacement_has_only_one_reasonably_correct_victim_sequence(self):
        for language in self.languages:
            game, private = quiz_games.build("paging", language, 3, random.Random(2))
            self.assertEqual(game["data"]["policy"], "OPT")
            self.assertEqual(private["victims"], [1, 2])
            self._audit_contest_question("paging", language, 3, game, private)

    def test_random_choice_id_collisions_cannot_create_multiple_clickable_answers(self):
        rng = _FixedRng(draws=[7, 7, 8, 9, 10])
        choices, correct_id = quiz_games._choice_payload(["A", "B", "C", "D"], "A", rng)
        self.assertEqual(len({choice["id"] for choice in choices}), 4)
        self.assertEqual(sum(choice["id"] == correct_id for choice in choices), 1)
        self.assertEqual(sum(choice["text"] == "A" for choice in choices), 1)


if __name__ == "__main__":
    unittest.main()
