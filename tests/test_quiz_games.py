"""Coverage for all independent quiz mechanics and their HTTP contract."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from threading import Barrier
import base64
import hashlib
import csv
import http.client
import io
import random
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from src import antifraud, practice_games, quiz_games

ROOT = Path(__file__).resolve().parents[1]


def correct_response(mode, answer):
    if mode in ("sort", "tree"):
        return {"order": answer["order"]}
    if mode in ("predict", "flash", "math", "trivia"):
        return {"choice": answer["choice"]}
    if mode == "graph":
        return {"path": answer["paths"][0]}
    if mode == "stack":
        return {"sequence": answer["sequence"]}
    if mode == "paging":
        return {"victims": answer["victims"]}
    if mode == "huffman":
        return {"text": answer["text"]}
    if mode == "dfa":
        return {"states": answer["states"], "accepted": answer["accepted"]}
    if mode == "sortlive":
        return {"values": answer["sorted"]}
    if mode == "knapsack":
        items = answer["items"]
        optimum = answer["optimal_value"]
        for count in range(len(items) + 1):
            for subset in combinations(items, count):
                weight = sum(int(item["weight"]) for item in subset)
                value = sum(int(item["value"]) for item in subset)
                if weight <= int(answer["capacity"]) and value == optimum:
                    return {"selected": [item["id"] for item in subset]}
    if mode == "konigsberg":
        return {"odd": answer["odd"], "possible": answer["possible"]}
    if mode == "schedule":
        jobs = answer["jobs"]
        optimum = answer["optimal_value"]
        for count in range(len(jobs) + 1):
            for subset in combinations(jobs, count):
                ordered = sorted(subset, key=lambda job: (job["start"], job["end"]))
                if (all(a["end"] <= b["start"] for a, b in zip(ordered, ordered[1:]))
                        and sum(int(job["value"]) for job in subset) == optimum):
                    return {"selected": [job["id"] for job in subset]}
    raise AssertionError(f"no answer helper for {mode}")


class QuizBuilderTest(unittest.TestCase):
    @staticmethod
    def _sort_private(code, language="py"):
        lines = [line for line in code.splitlines() if line.strip()]
        return {
            "order": [f"line-{index}" for index in range(len(lines))],
            "units": len(lines), "explanation": code, "language": language,
        }

    def test_sort_accepts_reordered_independent_declarations(self):
        private = self._sort_private("""left = 1
right = 2
print(left + right)""")
        result = quiz_games.grade("sort", private, {"order": ["line-1", "line-0", "line-2"]})
        self.assertTrue(result["full"])
        self.assertFalse(result["mistake"])
        self.assertEqual(result["correct_units"], 3)

    def test_sort_rejects_reordered_dependent_declarations(self):
        private = self._sort_private("""base = 1
next_value = base + 1
print(next_value)""")
        result = quiz_games.grade("sort", private, {"order": ["line-1", "line-0", "line-2"]})
        self.assertFalse(result["full"])
        self.assertTrue(result["mistake"])
        self.assertEqual(result["correct_units"], 0)

    def test_sort_rejects_dependent_declarations_in_every_puzzle_language(self):
        examples = {
            "py": """left = 1
right = left + 2
print(left + right)""",
            "js": """const left = 1;
const right = left + 2;
console.log(left + right);""",
            "java": """int left = 1;
int right = left + 2;
System.out.println(left + right);""",
            "cpp": """int left = 1;
int right = left + 2;
std::cout << left + right;""",
        }
        for language, code in examples.items():
            with self.subTest(language=language):
                private = self._sort_private(code, language)
                reordered = quiz_games.grade("sort", private, {
                    "order": ["line-1", "line-0", "line-2"],
                })
                self.assertFalse(reordered["full"], reordered)
                original = quiz_games.grade("sort", private, {"order": private["order"]})
                self.assertTrue(original["full"], original)

    def test_sort_rejects_reordering_that_creates_use_before_definition(self):
        private = self._sort_private("""value = 1
print(value)
other = 2""")
        result = quiz_games.grade("sort", private, {"order": ["line-0", "line-2", "line-1"]})
        self.assertFalse(result["full"])

    def test_sort_rejects_reordering_control_flow_statements(self):
        private = self._sort_private("""if True:
    print('first')
print('last')""")
        result = quiz_games.grade("sort", private, {"order": ["line-1", "line-0", "line-2"]})
        self.assertFalse(result["full"])

    def test_sort_rejects_reordering_side_effectful_initializers(self):
        private = self._sort_private("""first = open('first.txt')
second = open('second.txt')
print(first, second)""")
        result = quiz_games.grade("sort", private, {"order": ["line-1", "line-0", "line-2"]})
        self.assertFalse(result["full"])

    def test_sort_rejects_changed_output_order(self):
        private = self._sort_private("""print('first')
print('second')""")
        result = quiz_games.grade("sort", private, {"order": ["line-1", "line-0"]})
        self.assertFalse(result["full"])

    def test_sort_accepts_original_order_for_dependent_statements(self):
        private = self._sort_private("""base = 1
next_value = base + 1
print(next_value)""")
        result = quiz_games.grade("sort", private, {"order": private["order"]})
        self.assertTrue(result["full"])
        self.assertFalse(result["mistake"])
        self.assertEqual(result["correct_units"], 3)

    def test_source_reorder_relaxation_does_not_change_tree_traversal_order(self):
        private = {"order": ["root", "left"], "units": 2,
                   "explanation": "root → left"}
        result = quiz_games.grade("tree", private, {"order": ["left", "root"]})
        self.assertFalse(result["full"])

    def test_sort_independent_declaration_check_covers_all_puzzle_languages(self):
        examples = {
            "py": """left = 1
right = 2
print(left + right)""",
            "js": """const left = 1;
const right = 2;
console.log(left + right);""",
            "java": """int left = 1;
int right = 2;
System.out.println(left + right);""",
            "cpp": """int left = 1;
int right = 2;
std::cout << left + right;""",
        }
        for language, code in examples.items():
            with self.subTest(language=language):
                private = self._sort_private(code, language)
                result = quiz_games.grade("sort", private, {
                    "order": ["line-1", "line-0", "line-2"],
                })
                self.assertTrue(result["full"], result)
                self.assertEqual(result["correct_units"], 3)

    def test_round_duration_never_exceeds_one_minute_even_with_progress_bonuses(self):
        self.assertEqual(antifraud.round_duration_seconds(30, 2, 5), 40)
        self.assertEqual(antifraud.round_duration_seconds(60, 6, 1), 60)
        self.assertEqual(antifraud.round_duration_seconds(120, 6, 100), 60)
        self.assertEqual(antifraud.round_duration_seconds(-1, -2, -3), 0)

    def test_every_mode_builds_and_grades_for_every_language_and_level(self):
        total = 0
        for language in quiz_games.LANG_NAMES:
            for level in (1, 2, 3):
                for mode in quiz_games.MODE_KINDS:
                    public, private = quiz_games.build(mode, language, level)
                    result = quiz_games.grade(mode, private, correct_response(mode, private))
                    self.assertTrue(result["full"], (mode, language, level, result))
                    self.assertFalse(result["mistake"], (mode, language, level, result))
                    self.assertEqual(result["correct_units"], result["total_units"])
                    self.assertNotIn("private", public)
                    self.assertNotIn("answer", public)
                    self.assertNotIn("correct_order", public)
                    total += 1
        self.assertEqual(total, 15 * 4 * 3)

    def test_predict_puzzles_match_language_and_have_three_difficulty_tiers(self):
        expected_outputs = {1: "[2, 4, 6]", 2: "36", 3: "6"}
        for language in quiz_games.LANG_NAMES:
            codes = {}
            for level in (1, 2, 3):
                with self.subTest(language=language, level=level):
                    game, private = quiz_games.build("predict", language, level, random.Random(12))
                    self.assertEqual((game["language"], game["level"]), (language, level))
                    self.assertEqual(game["level_name"], quiz_games.LEVEL_NAMES[level])
                    self.assertEqual(game["data"]["language"], language)
                    self.assertEqual(private["explanation"], expected_outputs[level])
                    choices = game["data"]["choices"]
                    self.assertEqual(len(choices), 4)
                    self.assertEqual(len({choice["text"] for choice in choices}), 4)
                    self.assertIn(expected_outputs[level], {choice["text"] for choice in choices})
                    self.assertTrue(quiz_games.grade("predict", private, {"choice": private["choice"]})["full"])
                    codes[level] = game["data"]["code"]
            self.assertEqual(len(set(codes.values())), 3, language)
            self.assertIn("for", codes[3], language)
            self.assertIn("if" if language != "js" else "?", codes[2], language)

    def test_server_score_breakdown_components_sum_to_the_persisted_formula(self):
        winning = antifraud.score_breakdown(
            1, True, 55, 1, mistakes=1, shields=2, shields_applicable=True,
        )
        self.assertEqual(
            (winning["base_score"], winning["time_bonus"], winning["shield_effect"], winning["total"]),
            (1025, 550, 0, 1575),
        )
        self.assertFalse(winning["shields_exhausted"])
        self.assertEqual(antifraud.final_score(1, True, 55, 1), winning["total"])

        partial = antifraud.score_breakdown(
            2, False, 55, 4, mistakes=3, shields=2, shields_applicable=True,
        )
        self.assertEqual(
            (partial["base_score"], partial["time_bonus"], partial["shield_effect"], partial["total"]),
            (40, 0, 0, 40),
        )
        self.assertTrue(partial["shields_exhausted"])
        self.assertEqual(antifraud.final_score(2, False, 55, 4), partial["total"])

    def test_each_mode_has_a_distinct_interaction_kind(self):
        self.assertEqual(len(quiz_games.MODE_KINDS), 15)
        self.assertEqual(len(set(quiz_games.MODE_KINDS.values())), 15)
        self.assertEqual(set(quiz_games.MODE_KINDS), set(quiz_games.MODE_NAMES))

    def test_progress_is_not_full_for_wrong_answer(self):
        for mode in quiz_games.MODE_KINDS:
            public, private = quiz_games.build(mode, "js", 2)
            response = correct_response(mode, private)
            if mode in ("predict", "flash", "math", "trivia"):
                response["choice"] = "not-a-choice"
            elif mode in ("sort", "tree"):
                response["order"] = list(reversed(response["order"]))
            elif mode == "graph":
                response["path"] = [public["data"]["start"], "not-a-node"]
            elif mode == "stack":
                response["sequence"] = ["not-a-number"]
            elif mode == "paging":
                response["victims"] = ["not-a-page"]
            elif mode == "huffman":
                response["text"] = "wrong"
            elif mode == "dfa":
                response["states"] = ["invalid-state"]
            elif mode == "sortlive":
                response["values"] = list(reversed(response["values"]))
            elif mode == "knapsack":
                response["selected"] = ["invalid-item"]
            elif mode == "konigsberg":
                response["odd"] = ["not-a-node"]
                response["possible"] = not response["possible"]
            elif mode == "schedule":
                response["selected"] = ["invalid-job"]
            self.assertFalse(quiz_games.grade(mode, private, response)["full"], mode)

    def test_partial_dfa_path_cannot_earn_the_final_acceptance_unit(self):
        _, private = quiz_games.build("dfa", "js", 2)
        partial = private["states"][:-1]
        result = quiz_games.grade("dfa", private, {
            "states": partial, "accepted": private["accepted"],
        })
        self.assertEqual(result["correct_units"], len(partial))
        self.assertFalse(result["full"])
        malformed = quiz_games.grade("dfa", private, {
            "states": private["states"], "accepted": str(private["accepted"]).lower(),
        })
        self.assertFalse(malformed["full"])

    def test_sort_live_and_euler_answers_require_native_booleans_and_integers(self):
        _, sorting = quiz_games.build("sortlive", "js", 2)
        float_values = {"values": [float(value) for value in sorting["sorted"]]}
        self.assertFalse(quiz_games.grade("sortlive", sorting, float_values)["full"])
        _, euler = quiz_games.build("konigsberg", "js", 2)
        malformed = {"odd": euler["odd"], "possible": str(euler["possible"]).lower()}
        self.assertFalse(quiz_games.grade("konigsberg", euler, malformed)["full"])

    def test_sortlive_unsorted_arrays_receive_no_progress(self):
        for level in (1, 2, 3):
            _, private = quiz_games.build("sortlive", "js", level)
            sorted_values = list(private["sorted"])
            almost_sorted = sorted_values[:]
            almost_sorted[-1], almost_sorted[-2] = almost_sorted[-2], almost_sorted[-1]
            result = quiz_games.grade("sortlive", private, {"values": almost_sorted})
            self.assertFalse(result["full"], level)
            self.assertEqual(result["correct_units"], 0, level)
            random_values = list(reversed(sorted_values))
            random_result = quiz_games.grade("sortlive", private, {"values": random_values})
            self.assertFalse(random_result["full"], level)
            self.assertEqual(random_result["correct_units"], 0, level)
            complete = quiz_games.grade("sortlive", private, {"values": sorted_values})
            self.assertTrue(complete["full"], level)
            self.assertEqual(complete["correct_units"], complete["total_units"])

    def test_memory_final_has_four_unique_choices_without_hint_text(self):
        for language in quiz_games.LANG_NAMES:
            for level in (1, 2, 3):
                game, private = quiz_games.build("flash", language, level)
                choices = game["data"]["choices"]
                self.assertEqual(len(choices), 4)
                self.assertEqual(len({choice["text"] for choice in choices}), 4)
                self.assertIn(private["choice"], {choice["id"] for choice in choices})
                self.assertFalse(any("خطای یک واحدی" in choice["text"] for choice in choices))
                self.assertFalse(any("خروجی متفاوت" in choice["text"] for choice in choices))

    def test_nine_practice_math_games_have_distinct_options_and_answer_grading(self):
        self.assertEqual(len(practice_games.GAMES), 9)
        for mode in practice_games.GAMES:
            for level in (1, 2, 3):
                with self.subTest(mode=mode, level=level):
                    game, private = practice_games.build(mode, level)
                    choices = game["data"]["choices"]
                    self.assertEqual(game["level"], level)
                    self.assertEqual(len(choices), 4)
                    self.assertEqual(len({choice["text"] for choice in choices}), 4)
                    self.assertNotIn("answer", game)
                    self.assertNotIn("private", game)
                    self.assertTrue(practice_games.grade(mode, private, {"choice": private["choice"]})["full"])
                    wrong = next(choice for choice in choices if choice["id"] != private["choice"])
                    self.assertFalse(practice_games.grade(mode, private, {"choice": wrong["id"]})["full"])

    def test_probability_choices_are_reduced_and_mathematically_distinct(self):
        saw_half_answer = False
        for level in (1, 2, 3):
            for seed in range(40):
                with self.subTest(level=level, seed=seed):
                    game, private = practice_games.build(
                        "practice_probability", level, random.Random(seed),
                    )
                    choices = game["data"]["choices"]
                    fractions = [Fraction(choice["text"]) for choice in choices]
                    self.assertEqual(len(choices), 4)
                    self.assertEqual(len(set(fractions)), 4)
                    self.assertTrue(all(0 < value < 1 for value in fractions))
                    self.assertTrue(all(
                        choice["text"] == f"{value.numerator}/{value.denominator}"
                        for choice, value in zip(choices, fractions)
                    ))
                    correct = next(choice for choice in choices if choice["id"] == private["choice"])
                    self.assertEqual(Fraction(correct["text"]), Fraction(private["answer"]))
                    self.assertIn("ساده کن", game["prompt"])
                    saw_half_answer = saw_half_answer or Fraction(private["answer"]) == Fraction(1, 2)
        self.assertTrue(saw_half_answer)


class QuizApiTest(unittest.TestCase):
    def setUp(self):
        self.data = tempfile.TemporaryDirectory()
        self.addCleanup(self.data.cleanup)
        self.admin_password = secrets.token_urlsafe(20)
        env = dict(os.environ, DATA_DIR=self.data.name, ADMIN_PASSWORD=self.admin_password,
                   SECRET_KEY=secrets.token_hex(32), PTG_TEST_PLAYER_CAP="240")
        if self._testMethodName == "test_post_rate_limit_uses_player_token_from_json_body":
            env["PTG_TEST_PLAYER_CAP"] = "1"
        self.app = subprocess.Popen(
            [sys.executable, "-u", "-c", "import os; from src.server import ThreadingHTTPServer, H, RATE; RATE['per_player_min']=int(os.environ.get('PTG_TEST_PLAYER_CAP','240')); s=ThreadingHTTPServer(('127.0.0.1',0),H); print('listen:',s.server_port,flush=True); s.serve_forever()"],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=env,
        )
        self.addCleanup(self.app.stdout.close)
        self.addCleanup(self.app.wait, 5)
        self.addCleanup(self.app.terminate)
        for line in self.app.stdout:
            if line.startswith("listen:"):
                self.base = "http://127.0.0.1:" + line.split()[1] + "/api/"
                break
        else:
            self.fail("server failed to start")
        self.player_password = secrets.token_urlsafe(15) + "aA1"
        account = {
            "username": "quizplayer", "first_name": "آزمایش", "last_name": "بازی",
            "student_id": "40123456", "phone": "09120000001",
            "education_level": "کارشناسی", "major": "علوم کامپیوتر", "password": self.player_password,
        }
        self.player = self.api("register", account)["player_token"]
        self.admin = self.api("login", {"username": "admin", "password": self.admin_password})["token"]

    def request(self, path, body=None, token=None, status=200, method="POST"):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        data = json.dumps(body).encode() if body is not None else None
        req = Request(self.base + path, data, headers, method=method)
        try:
            response = urlopen(req, timeout=8)
        except HTTPError as error:
            response = error
        with response:
            self.assertEqual(response.status, status, path)
            return response.read(), response.headers.get("Content-Type", "")

    def api(self, path, body=None, token=None, status=200, method="POST"):
        raw, _ = self.request(path, body, token, status, method)
        return json.loads(raw)

    def test_profile_theme_is_saved_for_account_and_validated(self):
        before = self.api("profile", token=self.player, method="GET")
        self.assertEqual(before["theme"], "brand")

        updated = self.api("profile", {"player_token": self.player, "theme": "ocean"})
        self.assertEqual(updated["theme"], "ocean")
        self.assertEqual(self.api("profile", token=self.player, method="GET")["theme"], "ocean")

        modern_themes = (
            "candy-robot", "mint-playground", "lavender-dream", "sky-quest",
            "peach-soda", "forest-buddy", "midnight-mascot", "royal-game",
            "galaxy-violet", "night-emerald", "charcoal-rose",
        )
        for theme in modern_themes:
            with self.subTest(theme=theme):
                saved = self.api("profile", {"player_token": self.player, "theme": theme})
                self.assertEqual(saved["theme"], theme)
                self.assertEqual(self.api("profile", token=self.player, method="GET")["theme"], theme)

        # Legacy identifiers remain readable and valid for existing accounts.
        self.api("profile", {"player_token": self.player, "theme": "ocean"})
        webp = b"RIFF" + (16).to_bytes(4, "little") + b"WEBPVP8 PTG0"
        avatar = "data:image/webp;base64," + base64.b64encode(webp).decode("ascii")
        photo = self.api("profile", {"player_token": self.player, "avatar": avatar})
        self.assertEqual(photo["avatar"], avatar)
        self.api("profile", {
            "player_token": self.player, "avatar": "data:image/svg+xml;base64,PHN2Zz48c2NyaXB0Lz48L3N2Zz4=",
        }, status=400)
        self.api("profile", {"player_token": self.player, "avatar": "data:image/webp;base64,AAAA"}, status=400)
        oversized_webp = b"RIFF" + (150_000).to_bytes(4, "little") + b"WEBP" + b"x" * (150_000 - 12)
        oversized_url = "data:image/webp;base64," + base64.b64encode(oversized_webp).decode("ascii")
        self.api("profile", {"player_token": self.player, "avatar": oversized_url}, status=400)

        # Current artwork slugs may exceed the original 16-character custom-value limit;
        # old saved aliases remain valid and arbitrary longer values stay rejected.
        for preset in ("avatar:pink-robot", "avatar:red-panda-skater"):
            with self.subTest(avatar=preset):
                saved = self.api("profile", {"player_token": self.player, "avatar": preset})
                self.assertEqual(saved["avatar"], preset)
        legacy_preset = self.api("profile", {"player_token": self.player, "avatar": "avatar:scientist"})
        self.assertEqual(legacy_preset["avatar"], "avatar:scientist")
        self.api("profile", {"player_token": self.player, "avatar": "avatar:unknown-long-preset"}, status=400)

        cleared_photo = self.api("profile", {"player_token": self.player, "avatar": ""})
        self.assertEqual(cleared_photo["avatar"], "")
        self.assertEqual((cleared_photo["first_name"], cleared_photo["last_name"]),
                         (photo["first_name"], photo["last_name"]))

        international = self.api("profile", {
            "player_token": self.player, "phone": "+98 912-000-0001",
        })
        self.assertEqual(international["phone"], "09120000001")
        self.api("profile", {"player_token": self.player, "phone": "++989120000001"}, status=400)
        self.api("profile", {"player_token": self.player, "theme": "not-a-theme"}, status=400)
        self.assertEqual(self.api("profile", token=self.player, method="GET")["theme"], "ocean")

    def test_registration_and_profile_normalize_free_text_major_and_validate_degree(self):
        account = {
            "username": "freemajor", "first_name": "رشته", "last_name": "آزمایشی",
            "student_id": "40777001", "phone": "09120000011",
            "education_level": "کارشناسی ارشد", "major": "  علوم   کامپیوتر  ",
            "password": secrets.token_urlsafe(15) + "xX3",
        }
        created = self.api("register", account)
        self.assertEqual((created["education_level"], created["major"]),
                         ("کارشناسی ارشد", "علوم کامپیوتر"))
        player_token = created["player_token"]
        profile = self.api("profile", token=player_token, method="GET")
        self.assertEqual((profile["education_level"], profile["major"]),
                         ("کارشناسی ارشد", "علوم کامپیوتر"))

        updated = self.api("profile", {
            "player_token": player_token, "education_level": "دکتری", "major": "  Data   Science  ",
        })
        self.assertEqual((updated["education_level"], updated["major"]), ("دکتری", "Data Science"))
        invalid_degree = self.api("profile", {
            "player_token": player_token, "education_level": "دیپلم",
        }, status=400)
        self.assertEqual(invalid_degree["error"], "مقطع تحصیلی را انتخاب کن.")
        empty_degree = self.api("profile", {
            "player_token": player_token, "education_level": "",
        }, status=400)
        self.assertEqual(empty_degree["error"], "مقطع تحصیلی را انتخاب کن.")
        for invalid_major in ("   \t  ", "x" * 81):
            with self.subTest(major=invalid_major[:8]):
                self.api("profile", {"player_token": player_token, "major": invalid_major}, status=400)

        without_degree = self.api("profile", {
            "player_token": player_token, "major": "  رشتهٔ   قدیمی  ",
        })
        self.assertEqual((without_degree["education_level"], without_degree["major"]),
                         ("دکتری", "رشتهٔ قدیمی"))
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            con.execute("UPDATE players SET education_level='' WHERE username='freemajor'")
        legacy = self.api("profile", token=player_token, method="GET")
        self.assertEqual((legacy["education_level"], legacy["major"]), ("", "رشتهٔ قدیمی"))
        completed = self.api("profile", {
            "player_token": player_token, "education_level": "کارشناسی", "major": legacy["major"],
        })
        self.assertEqual((completed["education_level"], completed["major"]),
                         ("کارشناسی", "رشتهٔ قدیمی"))

        nonstudent_account = {
            "username": "notstudent", "first_name": "بدون", "last_name": "دانشجویی",
            "student_id": "40777006", "phone": "09120000016",
            "education_level": "دانشجو نیستم", "major": "  \t ",
            "password": secrets.token_urlsafe(15) + "nN4",
        }
        nonstudent_created = self.api("register", nonstudent_account)
        self.assertEqual((nonstudent_created["education_level"], nonstudent_created["major"]),
                         ("دانشجو نیستم", ""))
        nonstudent_token = nonstudent_created["player_token"]
        nonstudent_profile = self.api("profile", token=nonstudent_token, method="GET")
        self.assertEqual((nonstudent_profile["education_level"], nonstudent_profile["major"]),
                         ("دانشجو نیستم", ""))
        saved_nonstudent = self.api("profile", {
            "player_token": nonstudent_token, "education_level": "دانشجو نیستم", "major": "",
        })
        self.assertEqual((saved_nonstudent["education_level"], saved_nonstudent["major"]),
                         ("دانشجو نیستم", ""))
        student_without_major = self.api("profile", {
            "player_token": nonstudent_token, "education_level": "کارشناسی", "major": "",
        }, status=400)
        self.assertEqual(student_without_major["error"], "رشتهٔ تحصیلی را وارد کن.")
        unchanged_nonstudent = self.api("profile", token=nonstudent_token, method="GET")
        self.assertEqual((unchanged_nonstudent["education_level"], unchanged_nonstudent["major"]),
                         ("دانشجو نیستم", ""))
        nonstudent_without_major = dict(nonstudent_account, username="notstudentempty", student_id="40777007", major="")
        accepted_empty_major = self.api("register", nonstudent_without_major)
        self.assertEqual((accepted_empty_major["education_level"], accepted_empty_major["major"]),
                         ("دانشجو نیستم", ""))

        missing_degree = dict(account, username="missingdegree", student_id="40777002")
        missing_degree.pop("education_level")
        missing_degree_error = self.api("register", missing_degree, status=400)
        self.assertEqual(missing_degree_error["error"], "مقطع تحصیلی را انتخاب کن.")
        invalid_degree = dict(account, username="invaliddegree", student_id="40777003", education_level="دیپلم")
        self.api("register", invalid_degree, status=400)
        blank_major = dict(account, username="blankmajor", student_id="40777004", major=" \t ")
        blank_major_error = self.api("register", blank_major, status=400)
        self.assertEqual(blank_major_error["error"], "رشتهٔ تحصیلی را وارد کن.")
        long_major = dict(account, username="longmajor", student_id="40777005", major="ر" * 81)
        self.api("register", long_major, status=400)

    def test_login_authenticates_registered_account_and_failed_login_is_rejected(self):
        signed_in = self.api("login", {
            "username": "quizplayer", "password": self.player_password,
        })
        self.assertTrue(signed_in["player_token"])
        self.assertEqual(self.api("profile", token=signed_in["player_token"], method="GET")["username"],
                         "quizplayer")
        self.api("login", {"username": "quizplayer", "password": "incorrect"}, status=401)

    def test_released_student_id_can_be_replaced_and_play_continues(self):
        profile = self.api("profile", token=self.player, method="GET")
        player_id = profile["id"]
        self.api("admin/player", {"player_id": player_id, "action": "release_sid"}, self.admin)
        self.assertEqual(self.api("profile", token=self.player, method="GET")["student_id"], "")

        second = {
            "username": "secondplayer", "first_name": "بازیکن", "last_name": "دوم",
            "student_id": "40123457", "phone": "09120000002", "education_level": "کارشناسی",
            "major": "علوم کامپیوتر", "password": secrets.token_urlsafe(15) + "aA1",
        }
        self.api("register", second)
        self.api("profile", {"player_token": self.player, "student_id": "40123457"}, status=409)
        updated = self.api("profile", {"player_token": self.player, "student_id": "40123458"})
        self.assertEqual(updated["student_id"], "40123458")

        self.set_stage("sort", 91)
        round_data = self.api("begin-round", {}, self.player)
        self.assertTrue(round_data.get("round_token"), round_data)

    def test_password_changes_revoke_old_player_tokens_and_return_a_fresh_session(self):
        new_password = secrets.token_urlsafe(15) + "aA1"
        changed = self.api("password", {
            "player_token": self.player, "current": self.player_password, "new": new_password,
        })
        self.assertTrue(changed["player_token"])
        self.api("profile", token=self.player, method="GET", status=401)
        fresh_profile = self.api("profile", token=changed["player_token"], method="GET")
        self.assertEqual(fresh_profile["username"], "quizplayer")

    def test_csv_export_neutralizes_formula_like_cells(self):
        profile = self.api("profile", token=self.player, method="GET")
        database = Path(self.data.name) / "ptg.sqlite3"
        with sqlite3.connect(database) as con:
            con.execute("UPDATE players SET username=?, major=? WHERE id=?",
                        ("=HYPERLINK(1)", "\t+1+1", profile["id"]))
            con.execute("""INSERT INTO scores(player_id,name,mode,lang,level,lines,score,win,time_left,duration_ms,created_at)
                            VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                         (profile["id"], "=1+1", "sort", "js", 2, "3", 100, 0, 7, 2345, int(time.time())))
        raw, content_type = self.request("admin/export.csv", token=self.admin, method="GET")
        self.assertIn("text/csv", content_type)
        rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
        self.assertEqual(rows[0]["id"], "1")
        self.assertEqual(rows[0]["name"], "'=1+1")
        self.assertEqual(rows[0]["username"], "'=HYPERLINK(1)")
        self.assertEqual(rows[0]["major"], "'\t+1+1")
        self.assertEqual((rows[0]["time_left_seconds"], rows[0]["duration_ms"]), ("7", "2345"))

    def test_player_rewards_api_pages_beyond_the_first_hundred(self):
        profile = self.api("profile", token=self.player, method="GET")
        player_id = profile["id"]
        database = Path(self.data.name) / "ptg.sqlite3"
        now = int(time.time())
        with sqlite3.connect(database) as con:
            con.executemany(
                "INSERT INTO player_rewards(player_id,kind,title,message,emoji,created_at,created_by) VALUES (?,?,?,?,?,?,?)",
                [(player_id, "gift", f"جایزه {i}", "", "gift", now + i, "admin") for i in range(125)],
            )
        first = self.api(f"admin/player-rewards?player_id={player_id}&page=1&page_size=50", token=self.admin, method="GET")
        third = self.api(f"admin/player-rewards?player_id={player_id}&page=3&page_size=50", token=self.admin, method="GET")
        self.assertEqual((first["total"], len(first["rewards"])), (125, 50))
        self.assertEqual((third["page"], len(third["rewards"])), (3, 25))
        self.assertEqual(first["rewards"][0]["title"], "جایزه 124")
        self.assertEqual(third["rewards"][-1]["title"], "جایزه 0")

    def test_admin_reward_lifecycle_supports_bulk_filters_status_and_stage_awards(self):
        profile = self.api("profile", token=self.player, method="GET")
        player_id = profile["id"]
        created = self.api("admin/rewards", {
            "action": "bulk_award", "player_ids": [player_id], "kind": "gift",
            "reward_type": "recharge_code", "title": "Test recharge 2026", "value": "PTG-ABC-2026",
            "message": "برای شما", "status": "awarded", "delivery_status": "pending",
        }, self.admin)
        self.assertEqual((created["count"], len(created["reward_ids"])), (1, 1))
        reward_id = created["reward_ids"][0]
        listed = self.api("admin/rewards?search=Test&status=awarded&delivery_status=pending",
                          token=self.admin, method="GET")
        self.assertEqual((listed["total"], listed["rewards"][0]["value"]), (1, "PTG-ABC-2026"))

        updated = self.api("admin/rewards", {
            "action": "update", "reward_id": reward_id, "kind": "occasion",
            "reward_type": "educational_subscription", "title": "اشتراک آموزشی",
            "value": "https://example.invalid/redeem", "message": "تحویل شد",
            "status": "redeemed", "delivery_status": "delivered",
        }, self.admin)
        self.assertEqual(updated["reward"]["delivery_status"], "delivered")
        self.assertIsNotNone(updated["reward"]["delivered_at"])
        self.api("admin/rewards", {"action": "delete", "reward_id": reward_id}, self.admin)
        self.assertEqual(self.api("admin/rewards", token=self.admin, method="GET")["total"], 0)
        self.api("admin/rewards", {
            "action": "bulk_award", "player_ids": [player_id, 999999], "kind": "gift",
            "reward_type": "ebook", "title": "کتاب", "status": "awarded", "delivery_status": "pending",
        }, self.admin, 404)
        self.assertEqual(self.api("admin/rewards", token=self.admin, method="GET")["total"], 0)

        stage = 121
        self.set_stage("sort", stage)
        game = self.api("begin-round", {}, self.player)
        self.api("round-start", {"round_token": game["round_token"]}, self.player)
        private = self.private_for(game["round_id"])["private"]
        self.api("finish-round", {
            "round_token": game["round_token"], "response": {"order": private["order"]},
        }, self.player)
        ranked = self.api("admin/rewards", {
            "action": "rank_award", "target": "rank", "stage": stage, "rank": 1,
            "kind": "win", "reward_type": "digital_certificate", "title": "گواهی رتبهٔ اول",
            "status": "awarded", "delivery_status": "pending",
        }, self.admin)
        self.assertEqual((ranked["player_id"], ranked["rank"], ranked["stage"]), (player_id, 1, stage))
        raffle = self.api("admin/rewards", {
            "action": "raffle", "stage": stage, "kind": "gift", "reward_type": "ebook",
            "title": "جایزهٔ قرعه‌کشی", "status": "awarded", "delivery_status": "pending",
        }, self.admin)
        self.assertEqual((raffle["player_id"], raffle["pool_size"], raffle["source"]), (player_id, 1, "raffle"))

    def test_profile_hides_unearned_badges_and_admin_can_manage_player_rewards(self):
        profile = self.api("profile", token=self.player, method="GET")
        self.assertEqual(profile["badges"], {})
        self.assertEqual(profile["badge_names"], {})
        self.assertEqual(profile["rewards"], [])
        self.assertEqual(self.api("topics", token=self.player, method="GET")["topics"], {})
        player_id = profile["id"]

        self.api("admin/player-rewards?player_id=" + str(player_id), token=self.player, method="GET", status=403)
        self.api("admin/player-reward", {"player_id": player_id, "title": "جایزه"}, token=self.player, status=403)
        self.api("admin/player-reward", {"player_id": player_id, "title": "x"}, self.admin, status=400)
        gift = self.api("admin/player-reward", {
            "player_id": player_id, "kind": "occasion", "emoji": "birthday",
            "title": "جایزهٔ تولد", "message": "از طرف برگزارکننده، با آرزوی موفقیت!",
        }, self.admin)
        self.assertGreater(gift["reward_id"], 0)
        listed = self.api(f"admin/player-rewards?player_id={player_id}", token=self.admin, method="GET")
        self.assertEqual(listed["rewards"][0]["title"], "جایزهٔ تولد")
        profile = self.api("profile", token=self.player, method="GET")
        self.assertEqual(profile["rewards"][0]["emoji"], "birthday")
        self.api("admin/player-reward", {
            "action": "delete", "player_id": player_id, "reward_id": gift["reward_id"],
        }, self.admin)
        legacy = self.api("admin/player-reward", {
            "player_id": player_id, "kind": "occasion", "emoji": "\U0001f382",
            "title": "جایزهٔ قدیمی", "message": "دادهٔ قدیمی باید به شناسهٔ نماد تبدیل شود.",
        }, self.admin)
        self.assertEqual(self.api("profile", token=self.player, method="GET")["rewards"][0]["emoji"], "birthday")
        self.api("admin/player-reward", {
            "action": "delete", "player_id": player_id, "reward_id": legacy["reward_id"],
        }, self.admin)
        self.assertEqual(self.api("profile", token=self.player, method="GET")["rewards"], [])

    def test_profile_reward_details_cover_url_code_empty_value_and_owner_scope(self):
        owner_profile = self.api("profile", token=self.player, method="GET")
        owner_id = owner_profile["id"]
        url_value = "https://prizes.example.test/claim?token=owner-url-secret"
        code_value = "PTG-OWNER-CODE-8451"
        fixtures = [
            ("گواهی دیجیتال خصوصی", "digital_certificate", url_value, "پیام لینک خصوصی"),
            ("کد شارژ خصوصی", "recharge_code", code_value, "پیام کد خصوصی"),
            ("کتاب بدون ارزش", "ebook", "", "پیام بدون لینک یا کد"),
        ]
        for title, reward_type, value, message in fixtures:
            result = self.api("admin/player-reward", {
                "player_id": owner_id, "kind": "gift", "reward_type": reward_type,
                "title": title, "value": value, "message": message,
                "status": "awarded", "delivery_status": "delivered",
            }, self.admin)
            self.assertGreater(result["reward_id"], 0)

        owner_rewards = self.api("profile", token=self.player, method="GET")["rewards"]
        rewards_by_title = {reward["title"]: reward for reward in owner_rewards}
        self.assertEqual(rewards_by_title[fixtures[0][0]]["value"], url_value)
        self.assertEqual(rewards_by_title[fixtures[0][0]]["reward_type"], "digital_certificate")
        self.assertEqual(rewards_by_title[fixtures[0][0]]["message"], fixtures[0][3])
        self.assertEqual(rewards_by_title[fixtures[0][0]]["delivery_status"], "delivered")
        self.assertEqual(rewards_by_title[fixtures[1][0]]["value"], code_value)
        self.assertEqual(rewards_by_title[fixtures[1][0]]["reward_type"], "recharge_code")
        self.assertEqual(rewards_by_title[fixtures[1][0]]["message"], fixtures[1][3])
        self.assertEqual(rewards_by_title[fixtures[1][0]]["delivery_status"], "delivered")
        self.assertEqual(rewards_by_title[fixtures[2][0]]["value"], "")
        self.assertEqual(rewards_by_title[fixtures[2][0]]["message"], fixtures[2][3])
        self.assertEqual(rewards_by_title[fixtures[2][0]]["delivery_status"], "delivered")

        other = self.api("register", {
            "username": "rewardviewer", "first_name": "بازبین", "last_name": "جایزه",
            "student_id": "40123457", "phone": "09120000002",
            "education_level": "کارشناسی", "major": "علوم کامپیوتر",
            "password": secrets.token_urlsafe(15) + "aA1",
        })
        other_profile = self.api(
            f"profile?player_id={owner_id}", token=other["player_token"], method="GET",
        )
        self.assertEqual(other_profile["id"], other["player_id"])
        self.assertEqual(other_profile["rewards"], [])
        serialized_other_profile = json.dumps(other_profile, ensure_ascii=False)
        for secret in (url_value, code_value, fixtures[0][3], fixtures[1][3]):
            self.assertNotIn(secret, serialized_other_profile)
        self.api("profile?player_id=" + str(owner_id), method="GET", status=401)
        self.api(f"admin/player-rewards?player_id={owner_id}", token=other["player_token"], method="GET", status=403)

    def test_server_records_win_loss_timeout_quit_and_partial_outcomes(self):
        cases = [
            (101, "mistake", True, "loss"),
            (102, "time", True, "timeout"),
            (103, "quit", True, "quit"),
            (104, "finish", False, "partial"),
            (105, "win", False, "win"),
        ]
        for stage, reason, forfeit, expected in cases:
            with self.subTest(outcome=expected):
                self.set_stage("predict", stage)
                game = self.api("begin-round", {}, self.player)
                self.api("round-start", {"round_token": game["round_token"]}, self.player)
                response = {}
                if expected == "win":
                    response = correct_response("predict", self.private_for(game["round_id"])["private"])
                result = self.api("finish-round", {
                    "round_token": game["round_token"], "reason": reason,
                    "forfeit": forfeit, "response": response,
                }, self.player)
                self.assertEqual(result["outcome"], expected)
                self.assertEqual(bool(result["win"]), expected == "win")
                replay = self.api("finish-round", {"round_token": game["round_token"]}, self.player)
                self.assertEqual(replay, result)
                if expected == "timeout":
                    self.assertFalse(result["timed_out"], "an explicit timeout reason should replay the saved timer flag")
        profile = self.api("profile", token=self.player, method="GET")
        self.assertEqual(set(profile["badges"]), {"predict"})
        self.assertEqual(profile["badge_names"], {"predict": "حدس خروجی"})
        self.assertEqual(self.api("topics", token=self.player, method="GET")["topics"], profile["badge_names"])

    def set_stage(self, mode, stage, **extra):
        # These tests exercise individual puzzle modes against a one-game stage
        # in this test's disposable database.
        body = {"games": [mode], "mode": mode, "stage": stage, "lang": "js", "level": 2,
                "time": 30, "shields": 2, "bonus": 1, "open": 1,
                "title": f"مرحلهٔ {stage}", "auto": 0, "start_at": 0, "end_at": 0}
        body.update(extra)
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            con.execute(
                "INSERT INTO settings(key,value,updated_at) VALUES('active',?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=excluded.updated_at",
                (json.dumps(body, ensure_ascii=False), int(time.time())),
            )

    def private_for(self, round_id):
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            raw = con.execute("SELECT game_data FROM rounds WHERE id=?", (round_id,)).fetchone()[0]
        return json.loads(raw)

    def test_all_fifteen_modes_round_trip_through_http_and_server_grading(self):
        for stage, mode in enumerate(quiz_games.MODE_KINDS, 1):
            with self.subTest(mode=mode):
                self.set_stage(mode, stage)
                round_data = self.api("begin-round", {}, self.player)
                self.assertEqual(round_data["mode"], mode)
                public = round_data["game"]
                self.assertEqual(public["mode"], mode)
                self.assertNotIn("prompt", public)
                self.assertNotIn("data", public)
                self.assertNotIn("title", public)
                self.assertNotIn("private", public)
                self.assertNotIn("answer", public)
                self.assertNotIn("correct_order", public)
                private = self.private_for(round_data["round_id"])["private"]
                started = self.api("round-start", {"round_token": round_data["round_token"]}, self.player)
                self.assertIn("prompt", started["game"])
                self.assertIn("data", started["game"])
                self.assertIn("title", started["game"])
                response = correct_response(mode, private)
                progress = self.api("round-progress", {"round_token": round_data["round_token"], "response": response}, self.player)
                self.assertTrue(progress["full"], mode)
                self.assertNotIn("explanation", progress)
                self.assertEqual(progress["response_units"], progress["total_units"])
                self.assertEqual(progress["score_preview"],
                                 1000 + progress["remaining"] * 10 + round_data["line_count"] * 25)
                result = self.api("finish-round", {"round_token": round_data["round_token"], "response": response,
                                                     "seconds_left": 999999, "duration_ms": 0}, self.player)
                self.assertTrue(result["win"], mode)
                self.assertTrue(result["server_trusted"])
                self.assertEqual(result["score"], 1000 + result["time_left"] * 10 + round_data["line_count"] * 25)
                replay = self.api("finish-round", {
                    "round_token": round_data["round_token"], "response": response,
                }, self.player)
                self.assertEqual(replay, result)
        profile = self.api("profile", token=self.player, method="GET")
        self.assertEqual((profile["rank"], profile["ranked_players"]), (1, 1))

    def test_predict_round_honors_admin_language_level_and_explains_scoring(self):
        self.set_stage("predict", 95, lang="py", level=2, time=30, shields=2, bonus=0)
        issued = self.api("begin-round", {}, self.player)
        self.assertEqual((issued["mode"], issued["lang"], issued["level"]), ("predict", "py", 2))
        self.assertEqual((issued["game"]["language"], issued["game"]["level"]), ("py", 2))

        started = self.api("round-start", {"round_token": issued["round_token"]}, self.player)
        game = started["game"]
        self.assertEqual((game["language"], game["level"], game["level_name"]), ("py", 2, "متوسط"))
        self.assertEqual(game["data"]["language"], "py")
        self.assertIn("if n % 2 == 0", game["data"]["code"])
        self.assertNotIn("[n * 2 for n in nums]", game["data"]["code"])

        private = self.private_for(issued["round_id"])["private"]
        choices = game["data"]["choices"]
        wrong = next(choice["id"] for choice in choices if choice["id"] != private["choice"])
        rejected = self.api("round-progress", {
            "round_token": issued["round_token"], "response": {"choice": wrong},
        }, self.player)
        self.assertEqual((rejected["mistakes"], rejected["shields_left"]), (1, 1))
        correct = self.api("round-progress", {
            "round_token": issued["round_token"], "response": correct_response("predict", private),
        }, self.player)
        self.assertTrue(correct["full"])
        result = self.api("finish-round", {
            "round_token": issued["round_token"], "response": correct_response("predict", private),
        }, self.player)
        breakdown = result["score_breakdown"]
        self.assertTrue(result["win"])
        self.assertEqual(breakdown["base_score"], antifraud.SCORE_WIN_BONUS + antifraud.SCORE_WIN_PER_UNIT)
        self.assertEqual(breakdown["time_bonus"], result["time_left"] * antifraud.SCORE_PER_SECOND)
        self.assertEqual(breakdown["shield_effect"], 0)
        self.assertEqual((breakdown["mistakes"], breakdown["shields"]), (1, 2))
        self.assertEqual(breakdown["total"], result["score"])

    def test_finish_round_is_idempotent_for_concurrent_and_changed_retries(self):
        self.set_stage("predict", 96)
        game = self.api("begin-round", {}, self.player)
        self.api("round-start", {"round_token": game["round_token"]}, self.player)
        private = self.private_for(game["round_id"])["private"]
        payload = {
            "round_token": game["round_token"],
            "response": correct_response("predict", private),
        }
        barrier = Barrier(2)

        def submit_finish():
            barrier.wait(timeout=3)
            return self.api("finish-round", payload, self.player)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = [future.result(timeout=10) for future in (
                pool.submit(submit_finish), pool.submit(submit_finish),
            )]
        self.assertEqual(results[0], results[1])
        self.assertTrue(results[0]["win"])
        changed_retry = self.api("finish-round", {
            "round_token": game["round_token"], "forfeit": True, "reason": "quit",
        }, self.player)
        self.assertEqual(changed_retry, results[0])
        durable_result = self.api(
            f"round-result?round_id={game['round_id']}", token=self.player, method="GET",
        )
        self.assertEqual(durable_result, {"ok": True, "finished": True, "result": results[0]})
        not_found = self.api("round-result?round_id=999999", token=self.player, method="GET")
        self.assertEqual(not_found, {"ok": True, "finished": False})
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            self.assertEqual(con.execute(
                "SELECT COUNT(*) FROM scores WHERE round_id=?", (game["round_id"],),
            ).fetchone()[0], 1)
            self.assertEqual(con.execute(
                "SELECT status FROM rounds WHERE id=?", (game["round_id"],),
            ).fetchone()[0], "done")

    def test_free_play_is_authenticated_unranked_and_does_not_create_contest_rows(self):
        self.api("free-play/games", method="GET", status=401)
        catalog = self.api("free-play/games", token=self.player, method="GET")
        self.assertEqual(
            set(item["mode"] for item in catalog["games"]),
            set(quiz_games.MODE_KINDS) | set(practice_games.GAMES),
        )
        self.assertEqual(len(catalog["games"]), 24)
        math_entries = [item for item in catalog["games"] if item["mode"] in practice_games.GAMES]
        self.assertEqual({item["category"] for item in math_entries}, {practice_games.CATEGORY})
        self.assertEqual({item["name"] for item in math_entries},
                         {details["name"] for details in practice_games.GAMES.values()})
        self.assertEqual([(item["value"], item["name"]) for item in catalog["levels"]],
                         [(1, "آسان"), (2, "متوسط"), (3, "سخت")])
        self.assertTrue(all(item["description"] for item in catalog["games"]))

        second = self.api("register", {
            "username": "practiceguest", "first_name": "تمرین", "last_name": "مهمان",
            "student_id": "40123457", "phone": "09120000002", "education_level": "کارشناسی",
            "major": "علوم کامپیوتر", "password": secrets.token_urlsafe(15) + "bB2",
        })["player_token"]
        self.api("free-play/start", {"mode": "not-a-game", "lang": "js", "level": 2}, self.player, 400)
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            before = {table: con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                      for table in ("players", "scores", "rounds")}

        practice = self.api("free-play/start", {"mode": "sort", "lang": "js", "level": 2}, self.player)
        self.assertTrue(practice["practice"])
        self.assertTrue(practice["practice_token"])
        self.assertEqual(practice["seconds"], 0)
        self.assertFalse(practice["started"])
        self.assertNotIn("private", practice["game"])
        self.assertNotIn("answer", practice["game"])
        self.assertNotIn("prompt", practice["game"])
        self.assertNotIn("data", practice["game"])
        self.assertNotIn("title", practice["game"])
        resumed = self.api("free-play/resume", {
            "practice_token": practice["practice_token"],
        }, self.player)
        self.assertTrue(resumed["active"])
        self.assertFalse(resumed["started"])
        self.assertEqual(resumed["game"], practice["game"])
        started = self.api("free-play/round-start", {
            "practice_token": practice["practice_token"],
        }, self.player)
        self.assertTrue(started["started"])
        self.assertIn("prompt", started["game"])
        self.assertIn("data", started["game"])
        self.assertIn("title", started["game"])
        saved_state = {"mode": "sort", "sortOrder": ["resume-marker"]}
        self.api("free-play/state", {
            "practice_token": practice["practice_token"], "ui_state": saved_state,
        }, self.player)
        restored = self.api("free-play/resume", {
            "practice_token": practice["practice_token"],
        }, self.player)
        self.assertTrue(restored["started"])
        self.assertEqual(restored["ui_state"], saved_state)
        self.assertEqual(restored["game"], started["game"])
        self.api("free-play/progress", {
            "practice_token": practice["practice_token"], "response": {"order": []},
        }, second, 403)
        partial = self.api("free-play/progress", {
            "practice_token": practice["practice_token"], "response": {"order": []},
        }, self.player)
        self.assertFalse(partial["full"])
        self.assertEqual(partial["score_preview"], 0)
        finished = self.api("free-play/finish", {
            "practice_token": practice["practice_token"], "response": {"order": []},
            "forfeit": False, "reason": "finish",
        }, self.player)
        self.assertTrue(finished["practice"])
        self.assertFalse(finished["win"])
        self.assertEqual(finished["score"], 0)
        repeated = self.api("free-play/finish", {"practice_token": practice["practice_token"]}, self.player)
        self.assertEqual(repeated["score"], finished["score"])
        self.assertFalse(repeated["win"])
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            after = {table: con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                     for table in ("players", "scores", "rounds")}
        self.assertEqual(after, before)
        profile = self.api("profile", token=self.player, method="GET")
        self.assertEqual(profile["practice"]["plays"], 1)
        self.assertEqual(profile["practice"]["score"], 0)
        self.assertEqual(profile["practice"]["records"]["sort"]["plays"], 1)
        self.assertIsNone(profile["rank"])

    def test_nine_math_practice_modes_persist_separate_score_and_personal_best(self):
        before_board = self.api("scores", token=self.player, method="GET")
        before_profile = self.api("profile", token=self.player, method="GET")
        database = Path(self.data.name) / "ptg.sqlite3"
        with sqlite3.connect(database) as con:
            contest_counts_before = tuple(con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                                          for table in ("scores", "rounds"))

        total_score = 0
        scores_by_mode = {mode: [] for mode in practice_games.GAMES}
        for mode in practice_games.GAMES:
            for level in (1, 2, 3):
                with self.subTest(mode=mode, level=level):
                    practice = self.api("free-play/start", {
                        "mode": mode, "lang": "math", "level": level,
                    }, self.player)
                    self.assertEqual(practice["mode"], mode)
                    self.assertEqual(practice["level"], level)
                    self.assertNotIn("prompt", practice["game"])
                    self.assertNotIn("data", practice["game"])
                    self.assertNotIn("title", practice["game"])
                    started = self.api("free-play/round-start", {
                        "practice_token": practice["practice_token"],
                    }, self.player)
                    self.assertTrue(started["started"])
                    choices = started["game"]["data"]["choices"]
                    self.assertEqual(len(choices), 4)
                    self.assertEqual(len({choice["text"] for choice in choices}), 4)
                    token_hash = hashlib.sha256(practice["practice_token"].encode()).hexdigest()
                    with sqlite3.connect(database) as con:
                        private = json.loads(con.execute(
                            "SELECT answer_json FROM practice_sessions WHERE token_hash=?", (token_hash,),
                        ).fetchone()[0])
                    correct_choice = private["choice"]
                    wrong_choice = next(item["id"] for item in choices if item["id"] != correct_choice)
                    wrong = self.api("free-play/progress", {
                        "practice_token": practice["practice_token"],
                        "response": {"choice": wrong_choice}, "ui_state": {"mode": mode},
                    }, self.player)
                    self.assertFalse(wrong["full"])
                    self.assertNotIn("explanation", wrong)
                    self.assertEqual(wrong["mistakes"], 1)
                    completed = self.api("free-play/progress", {
                        "practice_token": practice["practice_token"],
                        "response": {"choice": correct_choice},
                    }, self.player)
                    self.assertTrue(completed["full"])
                    result = self.api("free-play/finish", {
                        "practice_token": practice["practice_token"],
                        "response": {"choice": correct_choice},
                    }, self.player)
                    self.assertTrue(result["win"])
                    self.assertGreater(result["score"], 0)
                    total_score += result["score"]
                    scores_by_mode[mode].append(result["score"])

        profile = self.api("profile", token=self.player, method="GET")
        self.assertEqual(profile["practice"]["plays"], 27)
        self.assertEqual(profile["practice"]["score"], total_score)
        self.assertEqual(set(profile["practice"]["records"]), set(practice_games.GAMES))
        for mode in practice_games.GAMES:
            record = profile["practice"]["records"][mode]
            self.assertEqual(record["plays"], 3)
            self.assertEqual(record["best_score"], max(scores_by_mode[mode]))
            self.assertEqual(record["wins"], 3)
        self.assertEqual(self.api("scores", token=self.player, method="GET"), before_board)
        self.assertEqual((profile["rank"], profile["ranked_players"]),
                         (before_profile["rank"], before_profile["ranked_players"]))
        self.assertEqual((profile["plays"], profile["wins"], profile["best"]),
                         (before_profile["plays"], before_profile["wins"], before_profile["best"]))
        with sqlite3.connect(database) as con:
            contest_counts_after = tuple(con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                                         for table in ("scores", "rounds"))
        self.assertEqual(contest_counts_after, contest_counts_before)

    def test_multiple_choice_practice_penalty_scales_and_limits_guessing_rewards(self):
        database = Path(self.data.name) / "ptg.sqlite3"
        for level in (1, 3):
            with self.subTest(level=level):
                practice = self.api("free-play/start", {
                    "mode": "practice_calc", "lang": "math", "level": level,
                }, self.player)
                started = self.api("free-play/round-start", {
                    "practice_token": practice["practice_token"],
                }, self.player)
                token_hash = hashlib.sha256(practice["practice_token"].encode()).hexdigest()
                with sqlite3.connect(database) as con:
                    private = json.loads(con.execute(
                        "SELECT answer_json FROM practice_sessions WHERE token_hash=?", (token_hash,),
                    ).fetchone()[0])
                correct_choice = private["choice"]
                wrong_choices = [item["id"] for item in started["game"]["data"]["choices"]
                                 if item["id"] != correct_choice]
                self.assertEqual(len(wrong_choices), 3)
                for count, wrong_choice in enumerate(wrong_choices, 1):
                    wrong = self.api("free-play/progress", {
                        "practice_token": practice["practice_token"],
                        "response": {"choice": wrong_choice},
                    }, self.player)
                    self.assertFalse(wrong["full"])
                    self.assertEqual(wrong["mistakes"], count)
                    self.assertEqual(wrong["mistake_penalty"], 25 * level)
                completed = self.api("free-play/progress", {
                    "practice_token": practice["practice_token"],
                    "response": {"choice": correct_choice},
                }, self.player)
                self.assertTrue(completed["full"])
                self.assertEqual(completed["score_preview"], 50 * level)
                result = self.api("free-play/finish", {
                    "practice_token": practice["practice_token"],
                    "response": {"choice": correct_choice},
                }, self.player)
                self.assertTrue(result["win"])
                self.assertEqual(result["score"], 50 * level)

        # The larger penalty is scoped to multiple-choice guessing; the existing
        # small practice penalty for a non-choice game remains unchanged.
        sort = self.api("free-play/start", {"mode": "sort", "lang": "js", "level": 1}, self.player)
        self.api("free-play/round-start", {"practice_token": sort["practice_token"]}, self.player)
        token_hash = hashlib.sha256(sort["practice_token"].encode()).hexdigest()
        with sqlite3.connect(database) as con:
            private = json.loads(con.execute(
                "SELECT answer_json FROM practice_sessions WHERE token_hash=?", (token_hash,),
            ).fetchone()[0])
        wrong = self.api("free-play/progress", {
            "practice_token": sort["practice_token"], "response": {"order": list(reversed(private["order"]))},
        }, self.player)
        self.assertEqual(wrong["mistake_penalty"], 5)
        done = self.api("free-play/progress", {
            "practice_token": sort["practice_token"], "response": {"order": private["order"]},
        }, self.player)
        self.assertTrue(done["full"])
        self.assertEqual(done["score_preview"], 120)

    def test_profile_rank_matches_current_contest_leaderboard(self):
        self.set_stage("sort", 97)
        other_accounts = []
        for username, sid, first in (("rankhigh", "40999701", "رتبه"),
                                     ("ranklow", "40999702", "رتبه")):
            response = self.api("register", {
                "username": username, "first_name": first, "last_name": username,
                "student_id": sid, "phone": "09120000012", "education_level": "کارشناسی",
                "major": "علوم کامپیوتر", "password": secrets.token_urlsafe(15) + "R7a",
            })
            other_accounts.append(self.api("profile", token=response["player_token"], method="GET"))
        mine = self.api("profile", token=self.player, method="GET")
        webp = b"RIFF" + (16).to_bytes(4, "little") + b"WEBPVP8 PTG0"
        photo_avatar = "data:image/webp;base64," + base64.b64encode(webp).decode("ascii")
        avatar_update = self.api("profile", {"player_token": self.player, "avatar": photo_avatar})
        self.assertEqual(avatar_update["avatar"], photo_avatar)
        database = Path(self.data.name) / "ptg.sqlite3"
        timestamp = int(time.time())
        current_rows = [(mine["id"], mine["name"], 50),
                        (other_accounts[0]["id"], other_accounts[0]["name"], 100),
                        (other_accounts[1]["id"], other_accounts[1]["name"], 25)]
        with sqlite3.connect(database) as con:
            for index, (player_id, name, score) in enumerate(current_rows):
                cur = con.execute(
                    """INSERT INTO rounds(player_id,puzzle_key,mode,lang,level,lines,issued_at,stage,stage_key)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    (player_id, f"rank-{index}", "sort", "js", 2, 3, timestamp, 97, "97:0"),
                )
                con.execute(
                    """INSERT INTO scores(player_id,name,mode,lang,level,lines,score,win,outcome,created_at,round_id)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (player_id, name, "sort", "js", 2, "3/3", score, 1, "win", timestamp + index, cur.lastrowid),
                )
            old_round = con.execute(
                """INSERT INTO rounds(player_id,puzzle_key,mode,lang,level,lines,issued_at,stage,stage_key)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (mine["id"], "rank-old-stage", "sort", "js", 2, 3, timestamp, 3, "3:0"),
            )
            con.execute(
                """INSERT INTO scores(player_id,name,mode,lang,level,lines,score,win,outcome,created_at,round_id)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (mine["id"], mine["name"], "sort", "js", 2, "3/3", 9999, 1, "win", timestamp - 100, old_round.lastrowid),
            )
        board = self.api("scores", token=self.player, method="GET")
        profile = self.api("profile", token=self.player, method="GET")
        self.assertEqual([row["score"] for row in board], [100, 50, 25])
        self.assertEqual(board[1]["avatar"], photo_avatar)
        self.assertEqual(profile["rank"], 2)
        self.assertEqual(profile["ranked_players"], len(board))
        self.assertEqual(board[profile["rank"] - 1]["name"], profile["name"])
        self.assertEqual(profile["best"], 9999)

    def test_profile_better_than_counts_players_below_rank_seven_of_eight(self):
        self.set_stage("sort", 95)
        mine = self.api("profile", token=self.player, method="GET")
        other_players = []
        for index in range(7):
            account = self.api("register", {
                "username": f"ahead{index + 1:02d}",
                "first_name": "رتبه", "last_name": f"بازیکن {index + 1}",
                "student_id": f"409995{index + 1:02d}",
                "phone": f"091200003{index + 1:02d}",
                "education_level": "کارشناسی", "major": "علوم کامپیوتر",
                "password": secrets.token_urlsafe(15) + "R7a",
            })
            other_players.append(self.api("profile", token=account["player_token"], method="GET"))

        current_rows = [(mine["id"], mine["name"], 20)] + [
            (player["id"], player["name"], score)
            for player, score in zip(other_players, (100, 90, 80, 70, 60, 50, 10))
        ]
        timestamp = int(time.time())
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            for index, (player_id, name, score) in enumerate(current_rows):
                round_row = con.execute(
                    """INSERT INTO rounds(player_id,puzzle_key,mode,lang,level,lines,issued_at,stage,stage_key)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    (player_id, f"better-than-{index}", "sort", "js", 2, 1,
                     timestamp, 95, "95:0"),
                )
                con.execute(
                    """INSERT INTO scores(player_id,name,mode,lang,level,lines,score,win,outcome,created_at,round_id)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (player_id, name, "sort", "js", 2, "1/1", score, 1, "win",
                     timestamp + index, round_row.lastrowid),
                )

        profile = self.api("profile", token=self.player, method="GET")
        self.assertEqual(profile["rank"], 7)
        self.assertEqual(profile["ranked_players"], 8)
        self.assertEqual(profile["better_than"], 1)

    def test_server_clock_ignores_client_time_and_rejects_a_late_win(self):
        self.set_stage("sort", 80, time=10, bonus=0)
        round_data = self.api("begin-round", {}, self.player)
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            self.assertIsNone(con.execute("SELECT seen_at FROM rounds WHERE id=?", (round_data["round_id"],)).fetchone()[0])
        self.api("round-start", {"round_token": round_data["round_token"]}, self.player)
        private = self.private_for(round_data["round_id"])["private"]
        response = correct_response("sort", private)
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            forced_start = int(time.time()) - 16
            con.execute("UPDATE rounds SET seen_at=?, seen_at_ms=?, seconds=10, bonus=0, fixed=2 WHERE id=?",
                        (forced_start, forced_start * 1000, round_data["round_id"]))
        result = self.api("finish-round", {
            "round_token": round_data["round_token"], "response": response,
            "seconds_left": 999999, "duration_ms": 1,
        }, self.player)
        self.assertFalse(result["win"])
        self.assertTrue(result["timed_out"])
        self.assertEqual(result["time_left"], 0)
        self.assertEqual(result["correct_lines"], 2)
        self.assertEqual(result["score"], 40)

    def test_completed_round_freezes_server_clock_at_first_verified_solve(self):
        self.set_stage("predict", 79, time=30, bonus=0)
        game = self.api("begin-round", {}, self.player)
        self.api("round-start", {"round_token": game["round_token"]}, self.player)
        private = self.private_for(game["round_id"])["private"]
        response = correct_response("predict", private)
        progress = self.api("round-progress", {
            "round_token": game["round_token"], "response": response,
        }, self.player)
        self.assertTrue(progress["full"])
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            row = con.execute("SELECT seen_at_ms, solved_at_ms FROM rounds WHERE id=?", (game["round_id"],)).fetchone()
            self.assertIsNotNone(row[1])
            self.assertGreaterEqual(row[1], row[0])
            started_ms = time.time_ns() // 1_000_000 - 15_000
            solved_ms = started_ms + 4_000
            con.execute("UPDATE rounds SET seen_at=?, seen_at_ms=?, solved_at_ms=? WHERE id=?",
                        (started_ms // 1000, started_ms, solved_ms, game["round_id"]))

        resumed = self.api("current-round", token=self.player, method="GET")
        self.assertTrue(resumed["progress"]["solved"])
        self.assertEqual(resumed["progress"]["remaining"], 26)
        started = self.api("round-start", {"round_token": resumed["round_token"]}, self.player)
        self.assertTrue(started["solved"])
        self.assertEqual(started["seconds_left"], 26)
        result = self.api("finish-round", {
            "round_token": resumed["round_token"], "response": response,
        }, self.player)
        self.assertTrue(result["win"])
        self.assertEqual(result["time_left"], 26)

    def test_reload_resumes_same_round_with_server_progress_question_and_ui_state(self):
        self.set_stage("sort", 77, time=30, shields=2, bonus=1)
        issued = self.api("begin-round", {}, self.player)
        self.assertNotIn("data", issued["game"])
        self.assertNotIn("prompt", issued["game"])
        self.assertNotIn("title", issued["game"])
        first_start = self.api("round-start", {"round_token": issued["round_token"]}, self.player)
        private = self.private_for(issued["round_id"])["private"]
        order = list(private["order"])
        wrong_order = list(reversed(order))
        ui_state = {"mode": "sort", "sortOrder": wrong_order, "sortSelected": None}
        progress = self.api("round-progress", {
            "round_token": issued["round_token"], "response": {"order": wrong_order},
            "ui_state": ui_state,
        }, self.player)
        self.assertEqual(progress["mistakes"], 1)
        latest_ui_state = {"mode": "sort", "sortOrder": order, "sortSelected": order[0]}
        self.api("round-state", {
            "round_token": issued["round_token"], "ui_state": latest_ui_state,
        }, self.player)
        self.api("round-state", {
            "round_token": issued["round_token"], "ui_state": {"mode": "sort", "blob": "x" * 17_000},
        }, self.player, status=400)

        resumed = self.api("current-round", token=self.player, method="GET")
        self.assertTrue(resumed["active"])
        self.assertEqual(resumed["round_id"], issued["round_id"])
        self.assertTrue(resumed["started"])
        self.assertEqual(resumed["progress"]["fixed"], progress["correct_units"])
        self.assertEqual(resumed["progress"]["mistakes"], 1)
        self.assertEqual(resumed["ui_state"], latest_ui_state)
        self.assertNotIn("data", resumed["game"])
        self.assertNotIn("prompt", resumed["game"])
        self.assertNotIn("title", resumed["game"])
        self.assertLessEqual(resumed["progress"]["remaining"], issued["seconds"])

        duplicate_begin = self.api("begin-round", {}, self.player)
        self.assertEqual(duplicate_begin["round_id"], issued["round_id"])
        self.assertTrue(duplicate_begin["resumed"])
        resumed_start = self.api("round-start", {"round_token": resumed["round_token"]}, self.player)
        self.assertEqual(resumed_start["game"]["data"], first_start["game"]["data"])
        self.assertEqual(resumed_start["mistakes"], 1)
        self.assertEqual(resumed_start["ui_state"], latest_ui_state)

    def test_sortlive_rejects_unsorted_array_as_a_win_at_the_server(self):
        self.set_stage("sortlive", 78, time=30, shields=2, bonus=0)
        game = self.api("begin-round", {}, self.player)
        self.api("round-start", {"round_token": game["round_token"]}, self.player)
        private = self.private_for(game["round_id"])["private"]
        unsorted = list(private["sorted"])
        unsorted[-1], unsorted[-2] = unsorted[-2], unsorted[-1]
        progress = self.api("round-progress", {
            "round_token": game["round_token"], "response": {"values": unsorted},
        }, self.player)
        self.assertFalse(progress["full"])
        self.assertLess(progress["correct_units"], progress["total_units"])
        self.assertEqual(progress["score_preview"], progress["correct_units"] * 20)
        result = self.api("finish-round", {
            "round_token": game["round_token"], "response": {"values": unsorted},
        }, self.player)
        self.assertFalse(result["win"])
        self.assertEqual(result["score"], result["correct_lines"] * 20)

    def test_legacy_click_path_uses_server_clock_progress_and_shields(self):
        self.set_stage("sort", 78, time=10, shields=1, bonus=2)
        game = self.api("begin-round", {}, self.player)
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            con.execute(
                "UPDATE rounds SET correct_order='[0,1]', game_data='{}', lines=2, seconds=10, "
                "bonus=2, shields=1, fixed=0, mistakes=0, bonus_awarded=0 WHERE id=?",
                (game["round_id"],),
            )
        self.api("round-start", {"round_token": game["round_token"]}, self.player)

        wrong = self.api("click", {"round_token": game["round_token"], "index": 1}, self.player)
        self.assertFalse(wrong["correct"])
        self.assertEqual((wrong["fixed"], wrong["mistakes"]), (0, 1))
        self.assertFalse(wrong["exhausted"])
        first = self.api("click", {"round_token": game["round_token"], "index": 0}, self.player)
        self.assertEqual((first["fixed"], first["bonus_awarded"]), (1, 1))
        last = self.api("click", {"round_token": game["round_token"], "index": 1}, self.player)
        self.assertTrue(last["done"])
        result = self.api("finish-round", {"round_token": game["round_token"]}, self.player)
        self.assertTrue(result["win"])
        self.assertEqual(result["correct_lines"], 2)

        self.set_stage("sort", 79, time=10, shields=1, bonus=2)
        exhausted_game = self.api("begin-round", {}, self.player)
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            con.execute(
                "UPDATE rounds SET correct_order='[0,1]', game_data='{}', lines=2, seconds=10, "
                "bonus=2, shields=1, fixed=0, mistakes=0, bonus_awarded=0 WHERE id=?",
                (exhausted_game["round_id"],),
            )
        self.api("round-start", {"round_token": exhausted_game["round_token"]}, self.player)
        self.api("click", {"round_token": exhausted_game["round_token"], "index": 1}, self.player)
        final_wrong = self.api("click", {"round_token": exhausted_game["round_token"], "index": 1}, self.player)
        self.assertTrue(final_wrong["exhausted"])
        denied_win = self.api("finish-round", {
            "round_token": exhausted_game["round_token"], "seq": [0, 1],
        }, self.player)
        self.assertFalse(denied_win["win"])
        self.assertEqual(denied_win["outcome"], "loss")

    def test_progress_cannot_chain_late_bonus_extensions_or_use_second_precision(self):
        self.set_stage("sort", 79, time=10, bonus=2)
        game = self.api("begin-round", {}, self.player)
        self.api("round-start", {"round_token": game["round_token"]}, self.player)
        private = self.private_for(game["round_id"])["private"]
        database = Path(self.data.name) / "ptg.sqlite3"
        with sqlite3.connect(database) as con:
            old_start_ms = time.time_ns() // 1_000_000 - 11_500
            old_start = old_start_ms // 1000
            con.execute("UPDATE rounds SET seen_at=?, seen_at_ms=?, seconds=10, bonus=2, bonus_awarded=0 WHERE id=?",
                        (old_start, old_start_ms, game["round_id"]))

        first = self.api("round-progress", {
            "round_token": game["round_token"], "response": {"order": private["order"][:1]},
        }, self.player)
        self.assertEqual(first["correct_units"], 1)
        self.assertEqual(first["bonus_added"], 0)
        self.assertEqual(first["bonus_awarded"], 0)

        second = self.api("round-progress", {
            "round_token": game["round_token"], "response": {"order": private["order"][:2]},
        }, self.player)
        self.assertEqual(second["correct_units"], 2)
        self.assertEqual(second["bonus_added"], 0)
        self.assertEqual(second["bonus_awarded"], 0)

        with sqlite3.connect(database) as con:
            expired_start_ms = time.time_ns() // 1_000_000 - 16_000
            con.execute("UPDATE rounds SET seen_at=?, seen_at_ms=? WHERE id=?",
                        (expired_start_ms // 1000, expired_start_ms, game["round_id"]))
        self.api("round-progress", {
            "round_token": game["round_token"], "response": {"order": private["order"][:3]},
        }, self.player, status=409)

    def test_server_counts_wrong_answers_and_enforces_the_round_shield_limit(self):
        self.set_stage("predict", 81, shields=1)
        game = self.api("begin-round", {}, self.player)
        started = self.api("round-start", {"round_token": game["round_token"]}, self.player)
        private = self.private_for(game["round_id"])["private"]
        choices = started["game"]["data"]["choices"]
        wrong_ids = [choice["id"] for choice in choices if choice["id"] != private["choice"]]
        self.assertGreaterEqual(len(wrong_ids), 2)

        first = self.api("round-progress", {
            "round_token": game["round_token"], "response": {"choice": wrong_ids[0]}, "mistake": False,
        }, self.player)
        self.assertEqual(first["mistakes"], 1)
        self.assertEqual(first["shields_left"], 0)
        self.assertFalse(first["exhausted"])

        second = self.api("round-progress", {
            "round_token": game["round_token"], "response": {"choice": wrong_ids[1]}, "mistake": False,
        }, self.player)
        self.assertEqual(second["mistakes"], 2)
        self.assertTrue(second["exhausted"])

        after_exhaustion = self.api("round-progress", {
            "round_token": game["round_token"], "response": {"choice": private["choice"]},
        }, self.player)
        self.assertTrue(after_exhaustion["exhausted"])
        self.assertFalse(after_exhaustion["full"])
        self.assertEqual(after_exhaustion["correct_units"], 0)

        result = self.api("finish-round", {
            "round_token": game["round_token"],
            "response": {"choice": private["choice"]}, "forfeit": False,
        }, self.player)
        self.assertFalse(result["win"])
        self.assertEqual(result["outcome"], "loss")
        self.assertEqual((result["correct_lines"], result["mistakes"]), (0, 2))

    def test_login_attempts_are_throttled_and_recorded_without_passwords(self):
        for _ in range(8):
            self.api("login", {"username": "not-a-user", "password": "wrong"}, status=401)
        self.api("login", {"username": "not-a-user", "password": "wrong"}, status=429)
        overview = self.api("admin/overview", token=self.admin, method="GET")
        failures = [entry for entry in overview["audit"] if entry["action"] == "login_failed"]
        self.assertEqual(len(failures), 8)
        self.assertTrue(all("not-a-user" in entry["detail"] for entry in failures))
        self.assertTrue(all("wrong" not in entry["detail"] for entry in failures))

    def test_admin_can_attach_and_remove_flags_from_a_specific_result(self):
        self.set_stage("predict", 82)
        game = self.api("begin-round", {}, self.player)
        private = self.private_for(game["round_id"])["private"]
        result = self.api("finish-round", {
            "round_token": game["round_token"], "response": correct_response("predict", private),
        }, self.player)
        self.assertTrue(result["win"])
        profile = self.api("profile", token=self.player, method="GET")
        score = self.api("admin/results?stage=82", token=self.admin, method="GET")["rows"][0]
        self.api("admin/result", {"action": "flag", "score_id": score["id"], "reason": "پاسخ مشکوک"}, self.admin)
        flagged = self.api("admin/results?stage=82&flag=flagged", token=self.admin, method="GET")
        self.assertEqual((flagged["total"], flagged["rows"][0]["flag"]), (1, "پاسخ مشکوک"))
        self.assertEqual(self.api("admin/results?stage=82&flag=unflagged", token=self.admin, method="GET")["total"], 0)
        self.assertEqual(self.api("profile", token=self.player, method="GET")["badges"], {})
        self.api("admin/result", {"action": "unflag", "score_id": score["id"]}, self.admin)
        clean = self.api("admin/results?stage=82&flag=unflagged", token=self.admin, method="GET")
        self.assertEqual((clean["total"], clean["rows"][0]["flag"]), (1, ""))
        self.assertEqual(self.api("admin/results?stage=82&flag=flagged", token=self.admin, method="GET")["total"], 0)
        self.assertIn("predict", self.api("profile", token=self.player, method="GET")["badges"])
        self.assertEqual(profile["id"], self.api("profile", token=self.player, method="GET")["id"])

        self.set_stage("math", 83)
        other_game = self.api("begin-round", {}, self.player)
        other_private = self.private_for(other_game["round_id"])["private"]
        other_result = self.api("finish-round", {
            "round_token": other_game["round_token"], "response": correct_response("math", other_private),
        }, self.player)
        self.assertTrue(other_result["win"])
        self.assertEqual(self.api("admin/results?stage=83", token=self.admin, method="GET")["total"], 1)
        self.assertEqual(self.api("admin/results?stage=82", token=self.admin, method="GET")["total"], 1)
        self.api("admin/results?stage=not-a-number", token=self.admin, method="GET", status=400)
        self.api("admin/results?flag=maybe", token=self.admin, method="GET", status=400)

    def test_anticheat_review_counter_list_actions_and_activity_use_isolated_test_results(self):
        """Flagged fixtures live only in QuizApiTest's disposable DATA_DIR."""
        profile = self.api("profile", token=self.player, method="GET")

        def finish_predict(stage):
            self.set_stage("predict", stage)
            game = self.api("begin-round", {}, self.player)
            private = self.private_for(game["round_id"])["private"]
            finished = self.api("finish-round", {
                "round_token": game["round_token"], "response": correct_response("predict", private),
            }, self.player)
            self.assertTrue(finished["win"])
            return self.api(f"admin/results?stage={stage}", token=self.admin, method="GET")["rows"][0]

        # Duplicate flag events for one result must still be one review row and one dashboard count.
        clear_result = finish_predict(190)
        reasons = ["پایان غیرممکن در زمان کوتاه", "ناسازگاری زمان ثبت‌شده با زمان دور"]
        for reason in reasons:
            self.api("admin/result", {"action": "flag", "score_id": clear_result["id"], "reason": reason}, self.admin)
        review = self.api("admin/results?page=1&page_size=100&flag=flagged", token=self.admin, method="GET")
        overview = self.api("admin/overview", token=self.admin, method="GET")
        self.assertEqual((overview["stats"]["flags"], review["total"], len(review["rows"])), (1, 1, 1))
        row = review["rows"][0]
        self.assertEqual((row["id"], row["player_id"], row["player_blocked"]),
                         (clear_result["id"], profile["id"], 0))
        self.assertEqual((row["username"], row["name"], row["student_id"], row["stage"], row["mode"], row["score"]),
                         ("quizplayer", "آزمایش بازی", "40123456", 190, "predict", clear_result["score"]))
        self.assertGreater(row["created_at"], 0)
        self.assertEqual(row["flag"], " · ".join(reasons))

        # Confirming a result preserves the score, clears all its flags, and refreshes the matching count.
        cleared = self.api("admin/result", {"action": "unflag", "score_id": clear_result["id"]}, self.admin)
        self.assertEqual(cleared["deleted"], 2)
        self.assertEqual(self.api("admin/results?flag=flagged", token=self.admin, method="GET")["total"], 0)
        self.assertEqual(self.api("admin/overview", token=self.admin, method="GET")["stats"]["flags"], 0)
        retained = self.api("admin/results?stage=190&flag=unflagged", token=self.admin, method="GET")
        self.assertEqual((retained["total"], retained["rows"][0]["id"], retained["rows"][0]["flag"]),
                         (1, clear_result["id"], ""))

        # Deletion removes the one result, not the account.
        delete_result = finish_predict(191)
        self.api("admin/result", {
            "action": "flag", "score_id": delete_result["id"], "reason": "ارسال مکرر پاسخ نامعتبر",
        }, self.admin)
        deleted = self.api("admin/result", {"action": "delete", "score_id": delete_result["id"]}, self.admin)
        self.assertEqual(deleted["deleted"], delete_result["id"])
        self.assertEqual(self.api("admin/results?stage=191", token=self.admin, method="GET")["total"], 0)
        self.assertEqual(self.api("profile", token=self.player, method="GET")["id"], profile["id"])
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            completed_attempt = con.execute(
                "SELECT status FROM rounds WHERE player_id=? AND stage=? AND mode='predict'",
                (profile["id"], 191),
            ).fetchone()
        self.assertEqual(completed_attempt[0], "done", "deleting a score must not erase its completed round")
        denied_retry = self.api("begin-round", {}, self.player, status=403)
        self.assertTrue(denied_retry["already_played"], "a deleted result must not grant another attempt")

        # Blocking from review uses the existing block API and revokes the player's current session.
        block_result = finish_predict(192)
        self.api("admin/result", {
            "action": "flag", "score_id": block_result["id"], "reason": "پاسخ نامعتبر تکراری",
        }, self.admin)
        self.api("admin/player", {
            "player_id": profile["id"], "action": "block", "review_score_id": block_result["id"],
        }, self.admin)
        self.api("begin-round", {}, self.player, status=401)
        blocked_review = self.api("admin/results?flag=flagged", token=self.admin, method="GET")
        self.assertEqual((blocked_review["total"], blocked_review["rows"][0]["player_blocked"]), (1, 1))

        activity = self.api("admin/overview", token=self.admin, method="GET")["audit"]
        actions = {event["action"]: event for event in activity}
        for action in ("result_unflag", "result_delete", "player_block"):
            self.assertIn(action, actions)
            self.assertTrue(actions[action]["action_label"])
            self.assertTrue(actions[action]["detail_summary"])
        self.assertIn("آزمایش بازی", actions["result_unflag"]["detail_summary"])
        self.assertIn(f"#{clear_result['id']}", actions["result_unflag"]["detail_summary"])
        self.assertIn("@quizplayer", actions["result_unflag"]["detail_summary"])
        self.assertIn(f"#{delete_result['id']}", actions["result_delete"]["detail_summary"])
        self.assertIn(f"#{block_result['id']}", actions["player_block"]["detail_summary"])
        self.assertIn("مرحلهٔ 192", actions["player_block"]["detail_summary"])

    def test_admin_pagination_clamps_huge_page_numbers(self):
        players = self.api("admin/players?page=99999999999999999999&page_size=50", token=self.admin, method="GET")
        results = self.api("admin/results?page=99999999999999999999&page_size=50", token=self.admin, method="GET")
        self.assertEqual(players["page"], 1)
        self.assertEqual(results["page"], 1)

    def test_blocking_revokes_existing_tokens_and_deleting_a_player_removes_feedback(self):
        profile = self.api("profile", token=self.player, method="GET")
        player_id = profile["id"]
        self.api("admin/player", {"player_id": player_id, "action": "block"}, self.admin)
        self.api("profile", token=self.player, method="GET", status=401)
        self.api("admin/player", {"player_id": player_id, "action": "unblock"}, self.admin)
        self.api("profile", token=self.player, method="GET", status=401)

        signed_in = self.api("login", {"username": "quizplayer", "password": self.player_password})
        fresh_token = signed_in["player_token"]
        self.api("feedback", {"kind": "bug", "message": "یک گزارش برای آزمون حذف حساب"}, fresh_token)
        self.assertEqual(self.api("admin/feedback", token=self.admin, method="GET")["total"], 1)
        self.api("admin/player", {"player_id": player_id, "action": "delete"}, self.admin)
        self.assertEqual(self.api("admin/feedback", token=self.admin, method="GET")["total"], 0)
        self.api("profile", token=fresh_token, method="GET", status=401)

    def test_organizer_assets_are_versioned_from_content_and_serve_those_urls(self):
        app_url = self.base.rsplit("/api/", 1)[0]
        with urlopen(app_url + "/organizer", timeout=5) as response:
            self.assertEqual(response.status, 200)
            document = response.read().decode("utf-8")
        for asset, tag in (("admin.css", "href"), ("admin.js", "src")):
            match = re.search(rf'{tag}="/{re.escape(asset)}\?v=([0-9a-f]{{12}})"', document)
            self.assertIsNotNone(match, f"/organizer must fingerprint {asset}")
            version = match.group(1)
            contents = (ROOT / "src" / asset).read_bytes()
            self.assertEqual(version, hashlib.sha256(contents).hexdigest()[:12])
            with urlopen(f"{app_url}/{asset}?v={version}", timeout=5) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.read(), contents)

    def test_stage_save_rejects_numbers_used_by_results_or_saved_rounds(self):
        official_games = ["sort", "predict", "flash", "graph"]

        def save_stage(stage):
            return self.api("admin/active", {
                "games": official_games, "mode": "sort", "stage": stage,
                "lang": "js", "level": 2, "time": 30, "shields": 1, "bonus": 1,
                "title": f"مرحلهٔ {stage}", "open": 0, "auto": 0,
            }, self.admin)

        # A completed result prevents an organizer from reusing its stage number.
        self.set_stage("sort", 180)
        game = self.api("begin-round", {}, self.player)
        self.api("round-start", {"round_token": game["round_token"]}, self.player)
        private = self.private_for(game["round_id"])["private"]
        self.api("finish-round", {
            "round_token": game["round_token"], "response": correct_response("sort", private),
        }, self.player)
        self.assertEqual(save_stage(1)["stage"]["stage"], 1)
        conflict = self.api("admin/active", {
            "games": official_games, "mode": "sort", "stage": 180,
            "lang": "js", "level": 2, "time": 30, "shields": 1, "bonus": 1,
            "title": "مرحلهٔ تکراری", "open": 0, "auto": 0,
        }, self.admin, status=409)
        self.assertFalse(conflict["ok"])
        self.assertIn("شمارهٔ مرحله", conflict["error"])
        self.assertEqual(self.api("admin/active", token=self.admin, method="GET")["stage"]["stage"], 1)

        # Even without a score, an issued round is durable stage history too.
        self.set_stage("sort", 181)
        pending = self.api("begin-round", {}, self.player)
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            self.assertEqual(con.execute("SELECT stage FROM rounds WHERE id=?", (pending["round_id"],)).fetchone()[0], 181)
        self.assertEqual(save_stage(1)["stage"]["stage"], 1)
        conflict = self.api("admin/active", {
            "games": official_games, "mode": "sort", "stage": 181,
            "lang": "js", "level": 2, "time": 30, "shields": 1, "bonus": 1,
            "title": "مرحلهٔ دارای دور ذخیره‌شده", "open": 0, "auto": 0,
        }, self.admin, status=409)
        self.assertFalse(conflict["ok"])
        self.assertEqual(self.api("admin/active", token=self.admin, method="GET")["stage"]["stage"], 1)

    def test_admin_saves_and_runs_two_games_in_order_and_requires_progress_warning(self):
        body = {
            "title": "مرحلهٔ دو بازی", "stage": 186, "games": ["graph", "sort"], "mode": "graph",
            "lang": "py", "level": 3, "time": 47, "shields": 3, "bonus": 4,
            "open": 0, "auto": 0,
        }
        saved = self.api("admin/active", body, self.admin)["stage"]
        self.assertEqual((saved["games"], saved["mode"]), (["graph", "sort"], "graph"))
        self.assertEqual((saved["lang"], saved["level"], saved["time"], saved["shields"], saved["bonus"]),
                         ("py", 3, 47, 3, 4))
        self.assertEqual(saved["state"], "closed")
        admin_stage = self.api("admin/active", token=self.admin, method="GET")["stage"]
        self.assertEqual(admin_stage["games"], ["graph", "sort"])
        self.assertIn("progress", admin_stage)
        self.assertNotIn("progress", self.api("active", token=self.player, method="GET"))
        self.api("admin/open", {}, self.admin)
        player_stage = self.api("active", token=self.player, method="GET")
        self.assertEqual(player_stage["games"], ["graph", "sort"])
        self.assertEqual((player_stage["state"], player_stage["lang"], player_stage["level"],
                          player_stage["time"], player_stage["shields"], player_stage["bonus"]),
                         ("open", "py", 3, 47, 3, 4))

        first = self.api("begin-round", {}, self.player)
        self.assertEqual((first["mode"], first["game_index"], first["games_total"]), ("graph", 1, 2))
        self.assertTrue(first["shields_applicable"])
        self.assertEqual((first["lang"], first["level"], first["seconds"], first["shields"], first["bonus"]),
                         ("py", 3, 47, 3, 4))
        first_started = self.api("round-start", {"round_token": first["round_token"]}, self.player)
        self.assertTrue(first_started["shields_applicable"])
        first_private = self.private_for(first["round_id"])["private"]
        before_bonus = first_started["seconds_left"]
        partial_path = first_private["paths"][0][:2]
        earned_bonus = self.api("round-progress", {
            "round_token": first["round_token"], "response": {"path": partial_path},
        }, self.player)
        self.assertEqual((earned_bonus["bonus_added"], earned_bonus["bonus_awarded"]), (1, 1))
        self.assertGreaterEqual(earned_bonus["remaining"], before_bonus + 2)
        first_result = self.api("finish-round", {
            "round_token": first["round_token"], "response": correct_response("graph", first_private),
        }, self.player)
        self.assertTrue(first_result["win"])
        self.assertGreater(first_result["time_left"], body["time"] - 2)
        self.assertEqual(first_result["score"], 1000 + first_result["time_left"] * 10 + first["line_count"] * 25)

        second = self.api("begin-round", {}, self.player)
        self.assertEqual((second["mode"], second["game_index"], second["games_total"]), ("sort", 2, 2))
        self.assertFalse(second["shields_applicable"])
        second_started = self.api("round-start", {"round_token": second["round_token"]}, self.player)
        self.assertFalse(second_started["shields_applicable"])
        second_private = self.private_for(second["round_id"])["private"]
        second_result = self.api("finish-round", {
            "round_token": second["round_token"], "response": correct_response("sort", second_private),
        }, self.player)
        self.assertTrue(second_result["win"])

        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            sequence = con.execute(
                "SELECT mode,game_index,games_total,lang,level,seconds,shields,bonus "
                "FROM rounds WHERE stage=186 ORDER BY id",
            ).fetchall()
            score_count = con.execute("SELECT COUNT(*) FROM scores WHERE stage=186").fetchone()[0]
        self.assertEqual(sequence, [("graph", 1, 2, "py", 3, 47, 3, 4),
                                   ("sort", 2, 2, "py", 3, 47, 3, 4)])
        self.assertEqual(score_count, 2)

        changed = dict(body, games=["sort"], mode="sort")
        warning = self.api("admin/active", changed, self.admin, status=409)
        self.assertIn("2 نتیجهٔ ثبت‌شده", warning["error"])
        self.assertNotIn("دور", warning["error"])
        self.assertEqual(self.api("admin/active", token=self.admin, method="GET")["stage"]["games"], ["graph", "sort"])
        changed["confirm_progress_change"] = True
        accepted = self.api("admin/active", changed, self.admin)["stage"]
        self.assertEqual(accepted["games"], ["sort"])
        self.assertEqual(accepted["progress"]["results"], 2)

    def test_stage_confirmation_covers_only_result_affecting_changes_when_results_exist(self):
        baseline = {
            "title": "مرحلهٔ تأیید تنظیمات", "stage": 187, "games": ["graph", "sort"],
            "mode": "graph", "lang": "js", "level": 2, "time": 30,
            "shields": 1, "bonus": 2, "open": 1, "auto": 0,
        }
        self.api("admin/active", baseline, self.admin)
        issued = self.api("begin-round", {}, self.player)
        self.api("round-start", {"round_token": issued["round_token"]}, self.player)
        private = self.private_for(issued["round_id"])["private"]
        self.api("finish-round", {
            "round_token": issued["round_token"], "response": correct_response("graph", private),
        }, self.player)

        progress = self.api("admin/active", token=self.admin, method="GET")["stage"]["progress"]
        self.assertEqual(progress["results"], 1)
        self.assertGreaterEqual(progress["rounds"], 1)

        # A no-op save and edits that cannot affect recorded results do not need confirmation.
        self.api("admin/active", baseline, self.admin)
        metadata_only = dict(baseline, title="عنوان تازه", open=0)
        self.api("admin/active", metadata_only, self.admin)
        self.api("admin/active", baseline, self.admin)

        changes = {
            "games": (["sort", "graph"], "sort"),
            "lang": ("py", "graph"),
            "level": (3, "graph"),
            "time": (35, "graph"),
            "shields": (2, "graph"),
            "bonus": (3, "graph"),
        }
        for field, (value, mode) in changes.items():
            with self.subTest(field=field):
                changed = dict(baseline, **{field: value}, mode=mode)
                warning = self.api("admin/active", changed, self.admin, status=409)
                self.assertIn("1 نتیجهٔ ثبت‌شده دارد", warning["error"])
                current = self.api("admin/active", token=self.admin, method="GET")["stage"]
                self.assertEqual(current["games"], baseline["games"])
                self.assertEqual(current[field], baseline[field])

                accepted = self.api("admin/active", dict(changed, confirm_progress_change=True), self.admin)["stage"]
                self.assertEqual(accepted[field], value)
                restored = self.api("admin/active", dict(baseline, confirm_progress_change=True), self.admin)["stage"]
                self.assertEqual(restored[field], baseline[field])

        # Durable rounds without a score do not trigger a results warning or block the save.
        self.set_stage("sort", 188)
        pending = self.api("begin-round", {}, self.player)
        resultless_change = {
            "title": "مرحلهٔ دور بدون نتیجه", "stage": 188, "games": ["sort"], "mode": "sort",
            "lang": "js", "level": 2, "time": 36, "shields": 2, "bonus": 1,
            "open": 1, "auto": 0,
        }
        self.assertGreater(pending["round_id"], 0)
        saved = self.api("admin/active", resultless_change, self.admin)["stage"]
        self.assertEqual(saved["time"], 36)
        self.assertEqual(saved["progress"]["results"], 0)
        self.assertGreaterEqual(saved["progress"]["rounds"], 1)

    def test_code_sort_does_not_consume_shields_and_reload_keeps_them_unavailable(self):
        configured = self.api("admin/active", {
            "title": "مرتب‌سازی کد", "stage": 194, "games": ["sort"], "mode": "sort",
            "lang": "js", "level": 2, "time": 30, "shields": 1, "bonus": 2,
            "open": 1, "auto": 0,
        }, self.admin)["stage"]
        self.assertEqual((configured["games"], configured["shields"], configured["state"]),
                         (["sort"], 1, "open"))

        issued = self.api("begin-round", {}, self.player)
        self.assertEqual(issued["mode"], "sort")
        self.assertEqual(issued["shields"], 1)
        self.assertFalse(issued["shields_applicable"])
        self.api("round-start", {"round_token": issued["round_token"]}, self.player)
        private = self.private_for(issued["round_id"])["private"]
        wrong_order = list(reversed(private["order"]))
        self.assertNotEqual(wrong_order, private["order"])

        for expected_mistakes in (1, 2):
            progress = self.api("round-progress", {
                "round_token": issued["round_token"], "response": {"order": wrong_order},
            }, self.player)
            self.assertEqual(progress["mistakes"], expected_mistakes)
            self.assertFalse(progress["exhausted"])

        resumed = self.api("current-round", token=self.player, method="GET")
        self.assertTrue(resumed["active"])
        self.assertEqual(resumed["progress"]["mistakes"], 2)
        self.assertFalse(resumed["shields_applicable"])
        self.assertFalse(resumed["progress"]["exhausted"])
        resumed_start = self.api("round-start", {"round_token": resumed["round_token"]}, self.player)
        self.assertFalse(resumed_start["shields_applicable"])
        self.assertEqual(resumed_start["shields_left"], 0)

        result = self.api("finish-round", {
            "round_token": resumed["round_token"], "response": correct_response("sort", private),
        }, self.player)
        self.assertTrue(result["win"])
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            saved_shields = con.execute("SELECT shields FROM rounds WHERE id=?", (issued["round_id"],)).fetchone()[0]
        self.assertEqual(saved_shields, 1)

    def test_post_rate_limit_uses_player_token_from_json_body(self):
        first = self.api("profile", {"player_token": self.player, "bio": "اولین درخواست"})
        self.assertEqual(first["bio"], "اولین درخواست")
        self.api("profile", {"player_token": self.player, "bio": "درخواست بعدی"}, status=429)

    def test_request_body_cache_is_reset_between_keep_alive_posts(self):
        host_port, base_path = self.base.removeprefix("http://").split("/", 1)
        host, port = host_port.split(":", 1)
        connection = http.client.HTTPConnection(host, int(port), timeout=5)
        self.addCleanup(connection.close)
        connection.request("POST", "/" + base_path + "profile", body=b"{",
                           headers={"Content-Type": "application/json"})
        malformed = connection.getresponse()
        self.assertEqual(malformed.status, 400)
        malformed.read()
        for bio in ("درخواست اول", "درخواست دوم"):
            connection.request(
                "POST", "/" + base_path + "profile",
                body=json.dumps({"player_token": self.player, "bio": bio}).encode(),
                headers={"Content-Type": "application/json"},
            )
            response = connection.getresponse()
            self.assertEqual(response.status, 200)
            self.assertEqual(json.loads(response.read())["bio"], bio)

    def test_http_security_headers_and_server_banner(self):
        with urlopen(self.base + "site", timeout=5) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers.get("X-Content-Type-Options"), "nosniff")
            self.assertEqual(response.headers.get("Referrer-Policy"), "strict-origin-when-cross-origin")
            self.assertIn("frame-ancestors", response.headers.get("Content-Security-Policy", ""))
            self.assertNotIn("Python/", response.headers.get("Server", ""))

    def test_legacy_default_subtitle_is_migrated_without_a_separator(self):
        database = Path(self.data.name) / "ptg.sqlite3"
        with sqlite3.connect(database) as con:
            con.execute(
                "INSERT INTO settings(key,value,updated_at) VALUES (?,?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                ("site_subtitle", "انجمن علمی علوم کامپیوتر — دانشگاه ملایر", int(time.time())),
            )
        site = self.api("site", method="GET")
        expected = "انجمن علمی علوم کامپیوتر دانشگاه ملایر"
        self.assertEqual(site["site_subtitle"], expected)
        with sqlite3.connect(database) as con:
            stored = con.execute("SELECT value FROM settings WHERE key='site_subtitle'").fetchone()[0]
        self.assertEqual(stored, expected)

    def test_site_settings_are_public_consumable_and_registration_respects_them(self):
        site = self.api("site", method="GET")
        self.assertTrue(site["registration_open"])
        self.assertNotIn("admin_password_hash", site)
        settings = {"site_title": "مسابقهٔ تازه", "site_subtitle": "زیرعنوان پویا",
                    "registration_open": "1", "majors": ["علوم رایانه", "طراحی بازی"]}
        saved = self.api("admin/settings", settings, self.admin)
        self.assertEqual(json.loads(saved["settings"]["majors"]), settings["majors"])
        site = self.api("site", method="GET")
        self.assertEqual(site["site_title"], settings["site_title"])
        self.assertEqual(site["site_subtitle"], settings["site_subtitle"])
        self.assertEqual(site["majors"], settings["majors"])
        self.api("admin/settings", {"site_title": "نباید ذخیره شود", "majors": []},
                 self.admin, status=400)
        self.assertEqual(self.api("site", method="GET")["site_title"], settings["site_title"])
        account = {"username": "dynamicmajor", "first_name": "نام", "last_name": "آزمایشی",
                   "student_id": "40999999", "phone": "09120000002", "education_level": "کارشناسی",
                   "major": "طراحی بازی", "password": secrets.token_urlsafe(15) + "aA1"}
        self.api("register", account)
        fixed_choice = {"username": "fixedmajor", "first_name": "نام", "last_name": "آزمایشی",
                        "student_id": "40999997", "phone": "09120000003", "education_level": "کارشناسی",
                        "major": "علوم کامپیوتر", "password": secrets.token_urlsafe(15) + "aA1"}
        fixed_player = self.api("register", fixed_choice)
        self.assertEqual(fixed_player["major"], "علوم کامپیوتر")
        updated_fixed_player = self.api("profile", {
            "player_token": fixed_player["player_token"], "major": "مهندسی کامپیوتر",
        })
        self.assertEqual(updated_fixed_player["major"], "مهندسی کامپیوتر")
        self.api("admin/settings", {"registration_open": "0"}, self.admin)
        self.assertFalse(self.api("site", method="GET")["registration_open"])
        account.update(username="signupclosed", student_id="40999998")
        self.api("register", account, status=403)

    def test_public_site_exposes_only_login_safe_contest_details(self):
        authenticated_stage = self.api("active", token=self.player, method="GET")
        site = self.api("site", method="GET")
        contest = site["contest"]
        self.assertEqual(set(contest), {"stage", "title", "games", "state", "finished", "start_at", "end_at"})
        self.assertEqual(contest["stage"], authenticated_stage["stage"])
        self.assertEqual(contest["title"], authenticated_stage["title"])
        self.assertEqual(contest["games"], authenticated_stage["games_names"])
        self.assertEqual(contest["state"], authenticated_stage["state"])
        self.assertEqual(contest["finished"], authenticated_stage["finished"])
        self.assertEqual(contest["start_at"], authenticated_stage["start_at"])
        self.assertEqual(contest["end_at"], authenticated_stage["end_at"])
        self.assertTrue(contest["games"])
        self.assertFalse(contest["finished"])
        self.assertNotIn("answer", contest)
        self.assertNotIn("private", contest)

    def test_public_contest_status_tracks_open_schedule_closed_and_finished_states(self):
        def contest():
            return self.api("site", method="GET")["contest"]

        default = contest()
        self.assertEqual((default["state"], default["finished"], default["start_at"]),
                         ("closed", False, 0))

        self.api("admin/open", {}, self.admin)
        manual_open = contest()
        self.assertEqual(manual_open["state"], "open")
        self.assertFalse(manual_open["finished"])

        self.api("admin/close", {}, self.admin)
        manually_finished = contest()
        self.assertEqual(manually_finished["state"], "closed")
        self.assertTrue(manually_finished["finished"])

        base = self.api("admin/active", token=self.admin, method="GET")["stage"]
        future_start = int(time.time()) + 600
        scheduled = {
            "title": base["title"], "stage": base["stage"], "games": base["games"],
            "mode": base["games"][0], "lang": base["lang"], "level": base["level"],
            "time": base["time"], "shields": base["shields"], "bonus": base["bonus"],
            "open": 0, "auto": 1, "start_at": future_start, "window_min": 60,
        }
        self.api("admin/active", scheduled, self.admin)
        future = contest()
        self.assertEqual(future["state"], "soon")
        self.assertEqual(future["start_at"], future_start)
        self.assertFalse(future["finished"])

        scheduled["start_at"] = int(time.time()) + 2
        scheduled_stage = self.api("admin/active", scheduled, self.admin)["stage"]
        time.sleep(max(0, scheduled["start_at"] - time.time() + 0.1))
        reached = contest()
        self.assertEqual(reached["state"], "open")
        self.assertEqual(reached["end_at"], scheduled["start_at"] + 60 * 60)
        self.assertEqual(scheduled_stage["end_at"], reached["end_at"])
        self.assertFalse(reached["finished"])

    def test_scheduled_windows_support_24_48_72_hours_and_the_30_day_maximum(self):
        base = self.api("admin/active", token=self.admin, method="GET")["stage"]
        cases = ((24, "hours", 24 * 3600), (48, "hours", 48 * 3600),
                 (72, "hours", 72 * 3600), (30, "days", 30 * 24 * 3600))
        for value, unit, duration in cases:
            with self.subTest(value=value, unit=unit):
                start_at = int(time.time()) + 3600
                payload = {
                    "title": base["title"], "stage": base["stage"],
                    "games": base["games"], "mode": base["mode"], "lang": base["lang"],
                    "level": base["level"], "time": base["time"],
                    "shields": base["shields"], "bonus": base["bonus"],
                    "open": 0, "auto": 1, "start_at": start_at,
                    "window_value": value, "window_unit": unit,
                }
                saved = self.api("admin/active", payload, self.admin)["stage"]
                self.assertEqual(saved["start_at"], start_at)
                self.assertEqual(saved["end_at"], start_at + duration)
                reloaded = self.api("admin/active", token=self.admin, method="GET")["stage"]
                self.assertEqual((reloaded["start_at"], reloaded["end_at"]),
                                 (start_at, start_at + duration))
                base = reloaded

        public = self.api("site", method="GET")["contest"]
        self.assertEqual(public["start_at"], base["start_at"])
        self.assertEqual(public["end_at"], base["end_at"])

    def test_legacy_minute_windows_are_not_clamped_or_reinterpreted(self):
        base = self.api("admin/active", token=self.admin, method="GET")["stage"]
        for window_min in (60, 600, 43_200):
            with self.subTest(window_min=window_min):
                start_at = int(time.time()) + 3600
                saved = self.api("admin/active", {
                    "title": base["title"], "stage": base["stage"],
                    "games": base["games"], "mode": base["mode"], "lang": base["lang"],
                    "level": base["level"], "time": base["time"],
                    "shields": base["shields"], "bonus": base["bonus"],
                    "open": 0, "auto": 1, "start_at": start_at, "window_min": window_min,
                }, self.admin)["stage"]
                self.assertEqual(saved["end_at"] - saved["start_at"], window_min * 60)
                base = saved

        legacy_start = int(time.time()) + 3600
        self.set_stage("sort", base["stage"], auto=1, start_at=legacy_start,
                       end_at=0, window_min=90, open=0)
        migrated = self.api("admin/active", token=self.admin, method="GET")["stage"]
        self.assertEqual(migrated["end_at"], legacy_start + 90 * 60)
        saved = self.api("admin/active", {"title": "برنامهٔ قدیمی"}, self.admin)["stage"]
        self.assertEqual(saved["end_at"], legacy_start + 90 * 60)
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            raw = json.loads(con.execute("SELECT value FROM settings WHERE key='active'").fetchone()[0])
        self.assertEqual(raw["end_at"], legacy_start + 90 * 60)
        self.assertNotIn("window_min", raw)

    def test_invalid_schedule_windows_return_persian_errors_without_saving(self):
        base = self.api("admin/active", token=self.admin, method="GET")["stage"]
        valid_start = int(time.time()) + 3600
        valid = {
            "title": base["title"], "stage": base["stage"], "games": base["games"],
            "mode": base["mode"], "lang": base["lang"], "level": base["level"],
            "time": base["time"], "shields": base["shields"], "bonus": base["bonus"],
            "open": 0, "auto": 1, "start_at": valid_start,
            "window_value": 24, "window_unit": "hours",
        }
        self.api("admin/active", valid, self.admin)
        before = self.api("admin/active", token=self.admin, method="GET")["stage"]
        cases = (
            ({**valid, "title": "آغاز گذشته", "start_at": int(time.time()) - 5}, "زمان شروع نمی‌تواند در گذشته باشد"),
            ({**valid, "title": "مدت صفر", "window_value": 0}, "زمان پایان باید پس از زمان شروع باشد"),
            ({**{key: value for key, value in valid.items() if key not in ("window_value", "window_unit")},
              "title": "پایان زودتر", "end_at": valid_start - 1},
             "زمان پایان باید پس از زمان شروع باشد"),
            ({**valid, "title": "بیش از سقف", "window_value": 31, "window_unit": "days"},
             "بیشتر از ۳۰ روز"),
        )
        for payload, expected_error in cases:
            with self.subTest(error=expected_error):
                response = self.api("admin/active", payload, self.admin, status=400)
                self.assertIn(expected_error, response["error"])
                after = self.api("admin/active", token=self.admin, method="GET")["stage"]
                self.assertEqual((after["title"], after["start_at"], after["end_at"], after["auto"]),
                                 (before["title"], before["start_at"], before["end_at"], before["auto"]))

    def test_scheduled_stage_opens_and_closes_automatically_but_manual_open_does_not_expire(self):
        base = self.api("admin/active", token=self.admin, method="GET")["stage"]
        start_at = int(time.time()) + 3
        end_at = start_at + 3
        saved = self.api("admin/active", {
            "title": base["title"], "stage": base["stage"], "games": base["games"],
            "mode": base["mode"], "lang": base["lang"], "level": base["level"],
            "time": base["time"], "shields": base["shields"], "bonus": base["bonus"],
            "open": 0, "auto": 1, "start_at": start_at, "end_at": end_at,
        }, self.admin)["stage"]
        self.assertEqual(saved["state"], "soon")
        time.sleep(max(0, start_at - time.time() + 0.15))
        opened = self.api("admin/active", token=self.admin, method="GET")["stage"]
        self.assertEqual(opened["state"], "open")
        time.sleep(max(0, end_at - time.time() + 0.15))
        closed = self.api("admin/active", token=self.admin, method="GET")["stage"]
        self.assertEqual(closed["state"], "closed")

        manual = self.api("admin/open", {}, self.admin)["stage"]
        self.assertEqual((manual["state"], manual["auto"], manual["start_at"], manual["end_at"]),
                         ("open", 0, 0, 0))
        time.sleep(1.1)
        still_open = self.api("admin/active", token=self.admin, method="GET")["stage"]
        self.assertEqual(still_open["state"], "open")
        self.api("admin/close", {}, self.admin)

    def test_schedule_window_changes_with_results_require_confirmation(self):
        self.set_stage("sort", 207)
        game = self.api("begin-round", {}, self.player)
        self.api("round-start", {"round_token": game["round_token"]}, self.player)
        private = self.private_for(game["round_id"])["private"]
        self.api("finish-round", {
            "round_token": game["round_token"], "response": correct_response("sort", private),
        }, self.player)
        base = self.api("admin/active", token=self.admin, method="GET")["stage"]
        start_at = int(time.time()) + 3600
        payload = {
            "title": base["title"], "stage": base["stage"], "games": base["games"],
            "mode": base["mode"], "lang": base["lang"], "level": base["level"],
            "time": base["time"], "shields": base["shields"], "bonus": base["bonus"],
            "open": 0, "auto": 1, "start_at": start_at, "end_at": start_at + 86400,
        }
        blocked = self.api("admin/active", payload, self.admin, status=409)
        self.assertIn("نتیجهٔ ثبت‌شده", blocked["error"])
        unchanged = self.api("admin/active", token=self.admin, method="GET")["stage"]
        self.assertEqual((unchanged["auto"], unchanged["start_at"], unchanged["end_at"]), (0, 0, 0))
        payload["confirm_progress_change"] = True
        confirmed = self.api("admin/active", payload, self.admin)["stage"]
        self.assertEqual((confirmed["auto"], confirmed["start_at"], confirmed["end_at"]),
                         (1, start_at, start_at + 86400))

    def test_admin_saves_return_the_server_canonical_stage_and_settings(self):
        title = "مرحله" * 25
        self.api("admin/active", {
            "title": title, "stage": 0, "games": ["sort", "predict", "flash", "graph"], "mode": "sort", "lang": "js",
            "level": 3, "time": 120, "shields": 3, "bonus": 6, "open": 1,
        }, self.admin, status=400)
        stage = self.api("admin/active", {
            "title": title, "stage": 0, "games": ["sort", "predict", "flash", "graph"], "mode": "sort", "lang": "js",
            "level": 3, "time": 60, "shields": 3, "bonus": 6, "open": 1,
        }, self.admin)["stage"]
        self.assertEqual(stage["title"], title[:60])
        self.assertEqual(stage["stage"], 1)
        self.assertEqual(stage["games"], ["sort", "predict", "flash", "graph"])
        self.assertEqual((stage["time"], stage["shields"], stage["bonus"]), (60, 3, 6))

        partial = self.api("admin/active", {"title": "ویرایش جزئی"}, self.admin)["stage"]
        self.assertEqual(partial["state"], "open")
        self.assertEqual((partial["time"], partial["shields"], partial["bonus"]), (60, 3, 6))
        closed = self.api("admin/close", {}, self.admin)["stage"]
        self.assertEqual(closed["state"], "closed")
        saved_closed = self.api("admin/active", {"title": "ذخیره بدون بازکردن"}, self.admin)["stage"]
        self.assertEqual(saved_closed["state"], "closed")

        majors = [f"رشتهٔ {index}" for index in range(22)] + ["رشتهٔ ۰"]
        saved = self.api("admin/settings", {
            "site_title": "T" * 90, "site_subtitle": "S" * 180,
            "registration_open": "0", "majors": majors,
        }, self.admin)["settings"]
        self.assertEqual(saved["site_title"], "T" * 80)
        self.assertEqual(saved["site_subtitle"], "S" * 160)
        self.assertEqual(saved["registration_open"], "0")
        self.assertEqual(json.loads(saved["majors"]), majors[:20])

    def test_admin_password_change_removes_the_temporary_plaintext_file(self):
        password_file = Path(self.data.name) / "admin-password.txt"
        password_file.write_text("temporary-password", encoding="utf-8")
        new_password = secrets.token_urlsafe(14) + "A1"
        result = self.api("admin/password", {
            "old_password": self.admin_password, "new_password": new_password,
        }, self.admin)
        self.assertTrue(result["ok"])
        self.assertFalse(password_file.exists())
        self.api("admin/overview", token=self.admin, method="GET", status=403)
        refreshed_admin = self.api("login", {"username": "admin", "password": new_password})
        self.api("admin/overview", token=refreshed_admin["token"], method="GET")

    def test_feedback_requires_login_and_admin_can_manage_the_inbox(self):
        message = {"kind": "idea", "message": "لطفاً راهنمای بازی‌ها را هم اضافه کنید.", "name": "نام جعلی"}
        self.api("feedback", message, status=401)
        self.api("feedback", {"kind": "unknown", "message": "این یک پیام آزمایشی است"}, self.player, 400)
        self.api("feedback", {"kind": "bug", "message": "کوتاه"}, self.player, 400)
        created = self.api("feedback", message, self.player)
        self.assertTrue(created["ok"])
        self.assertGreater(created["id"], 0)
        self.api("admin/feedback", method="GET", status=403)

        inbox = self.api("admin/feedback?status=new", token=self.admin, method="GET")
        self.assertEqual((inbox["total"], len(inbox["rows"])), (1, 1))
        row = inbox["rows"][0]
        self.assertEqual((row["kind"], row["message"], row["status"]), ("idea", message["message"], "new"))
        self.assertNotEqual(row["sender_name"], message["name"])
        self.assertIsNotNone(row["player_id"])
        self.assertEqual(self.api("admin/overview", token=self.admin, method="GET")["stats"]["new_feedback"], 1)

        self.api("admin/feedback", {"feedback_id": created["id"], "action": "status", "status": "done"}, self.admin)
        self.assertEqual(self.api("admin/feedback?status=new", token=self.admin, method="GET")["total"], 0)
        self.assertEqual(self.api("admin/feedback?status=done", token=self.admin, method="GET")["rows"][0]["status"], "done")
        self.api("admin/feedback", {"feedback_id": created["id"], "action": "delete"}, self.admin)
        self.assertEqual(self.api("admin/feedback", token=self.admin, method="GET")["total"], 0)
        self.api("admin/feedback", {"feedback_id": created["id"], "action": "status", "status": "new"}, self.admin, 404)

        panel, _ = self.request("admin/panel", token=self.admin, method="GET")
        self.assertIn("بازخوردها".encode(), panel)
        self.assertIn(b'id="tab-feedback"', panel)

    def test_all_time_speed_and_precision_medals_are_ranked_per_game(self):
        now = int(time.time())
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            player_id = con.execute("SELECT id FROM players WHERE username='quizplayer'").fetchone()[0]
            ids = {"current": player_id}
            for name in ("badgefast", "badgequick", "badgeflagged"):
                cursor = con.execute(
                    "INSERT INTO players(name,username,recover_token,created_at) VALUES (?,?,?,?)",
                    (name, name, secrets.token_urlsafe(18), now),
                )
                ids[name] = cursor.lastrowid

            def add_result(owner, mode, duration_ms, mistakes, *, win=1, flagged=False):
                round_cursor = con.execute(
                    """INSERT INTO rounds(player_id,puzzle_key,puzzle_title,mode,lang,level,lines,issued_at,
                                             finished_at,status,mistakes,game_data)
                       VALUES (?,?,?,?,?,?,?, ?,?,'done',?,'{}')""",
                    (ids[owner], "seed", "seed", mode, "js", 2, 1, now, now, mistakes),
                )
                round_id = round_cursor.lastrowid
                score_cursor = con.execute(
                    """INSERT INTO scores(player_id,name,mode,lang,level,lines,score,win,created_at,duration_ms,round_id)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (ids[owner], owner, mode, "js", 2, "1/1", 1000, win, now, duration_ms, round_id),
                )
                if flagged:
                    con.execute(
                        "INSERT INTO flags(round_id,player_id,reason,score_id,created_at) VALUES (?,?,?,?,?)",
                        (round_id, ids[owner], "test flag", score_cursor.lastrowid, now),
                    )

            # A duplicate slower result must not earn the same player another podium place.
            add_result("badgefast", "sort", 300, 1)
            add_result("badgefast", "sort", 1200, 0)
            add_result("badgequick", "sort", 500, 2)
            add_result("current", "sort", 700, 0)
            # This apparent fastest player is flagged and must not displace valid records.
            add_result("badgeflagged", "sort", 5, 0, flagged=True)
            # A loss is not eligible for the speed medal.
            add_result("current", "sort", 1, 0, win=0)

            add_result("badgequick", "predict", 400, 2)
            add_result("current", "predict", 500, 1)
            add_result("badgefast", "predict", 600, 0)

        profile = self.api("profile", token=self.player, method="GET")
        sort = profile["badges"]["sort"]
        predict = profile["badges"]["predict"]
        self.assertEqual((sort["speed_rank"], sort["precision_rank"], sort["fewest_mistakes"], sort["flawless"]),
                         (3, 1, 0, True))
        self.assertEqual((predict["speed_rank"], predict["precision_rank"], predict["fewest_mistakes"]),
                         (2, 2, 1))

    def test_stage_scoped_result_reset_preserves_other_stages_and_active_rounds(self):
        def finish_sort(stage):
            self.set_stage("sort", stage)
            game = self.api("begin-round", {}, self.player)
            self.api("round-start", {"round_token": game["round_token"]}, self.player)
            private = self.private_for(game["round_id"])["private"]
            self.assertTrue(self.api("finish-round", {
                "round_token": game["round_token"], "response": {"order": private["order"]},
            }, self.player)["win"])

        finish_sort(132)
        finish_sort(133)
        other = self.api("register", {
            "username": "resetscope", "first_name": "مرحله", "last_name": "دوم",
            "student_id": "40999132", "phone": "09120001332", "education_level": "کارشناسی",
            "major": "علوم کامپیوتر",
            "password": secrets.token_urlsafe(15) + "aA1",
        })["player_token"]
        active = self.api("begin-round", {}, other)
        self.assertEqual(active["mode"], "sort")

        metadata = self.api("admin/results?page=1&page_size=1", token=self.admin, method="GET")
        self.assertEqual((metadata["reset_total"], metadata["all_total"]), (2, 2))
        self.assertEqual(metadata["stages"], [133, 132])
        filtered = self.api("admin/results?stage=132&search=not-a-player", token=self.admin, method="GET")
        self.assertEqual((filtered["total"], filtered["reset_total"], filtered["all_total"]), (0, 1, 2))
        self.api("admin/results/reset", {"stage": 132}, self.admin, status=400)
        self.api("admin/results/reset", {
            "confirmation": "wrong", "stage": 132,
        }, self.admin, status=400)
        self.assertEqual(self.api("admin/results?stage=132", token=self.admin, method="GET")["total"], 1)

        reset = self.api("admin/results/reset", {
            "confirmation": "حذف نتایج", "stage": 132,
        }, self.admin)
        self.assertEqual(reset["deleted"], 1)
        self.assertEqual(self.api("admin/results?stage=132", token=self.admin, method="GET")["total"], 0)
        self.assertEqual(self.api("admin/results?stage=133", token=self.admin, method="GET")["total"], 1)

        reset = self.api("admin/results/reset", {
            "confirmation": "حذف نتایج", "stage": 133,
        }, self.admin)
        self.assertEqual(reset["deleted"], 1)
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            self.assertEqual(con.execute(
                "SELECT COUNT(*) FROM rounds WHERE status IN ('issued','playing') AND player_id=?",
                (self.api("profile", token=other, method="GET")["id"],),
            ).fetchone()[0], 1)


    def test_reset_clears_results_rounds_and_contest_progress(self):
        self.set_stage("predict", 90)
        round_data = self.api("begin-round", {}, self.player)
        private = self.private_for(round_data["round_id"])["private"]
        response = correct_response("predict", private)
        self.api("finish-round", {"round_token": round_data["round_token"], "response": response}, self.player)
        before = self.api("my-stage", token=self.player, method="GET")
        self.assertEqual(before["games_played"], 1)
        active_token = self.api("register", {
            "username": "resetactive", "first_name": "فعال", "last_name": "آزمایش",
            "student_id": "40999090", "phone": "09120000990", "education_level": "کارشناسی",
            "major": "علوم کامپیوتر",
            "password": secrets.token_urlsafe(15) + "aA1",
        })["player_token"]
        active_round = self.api("begin-round", {}, active_token)
        self.api("scores/reset", {}, self.admin, status=400)
        reset = self.api("scores/reset", {"confirmation": "حذف نتایج"}, self.admin)
        self.assertGreaterEqual(reset["deleted"], 1)
        after = self.api("my-stage", token=self.player, method="GET")
        self.assertEqual(after["games_played"], 0)
        resumed = self.api("current-round", token=active_token, method="GET")
        self.assertTrue(resumed["active"])
        self.assertEqual(resumed["round_id"], active_round["round_id"])
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM rounds").fetchone()[0], 1)
            self.assertEqual(con.execute("SELECT status FROM rounds").fetchone()[0], "issued")
            self.assertEqual(con.execute("SELECT COUNT(*) FROM scores").fetchone()[0], 0)

    def test_participant_reset_is_confirmed_atomic_and_preserves_admin_settings(self):
        self.set_stage("predict", 92)
        round_data = self.api("begin-round", {}, self.player)
        private = self.private_for(round_data["round_id"])["private"]
        self.api("finish-round", {
            "round_token": round_data["round_token"],
            "response": correct_response("predict", private),
        }, self.player)
        player_id = self.api("profile", token=self.player, method="GET")["id"]
        self.api("admin/player-reward", {
            "player_id": player_id, "title": "جایزهٔ آزمایشی", "message": "برای آزمون پاک‌سازی",
        }, self.admin)
        self.api("feedback", {"kind": "idea", "message": "پیشنهاد آزمایشی برای پاک‌سازی"}, self.player)
        database = Path(self.data.name) / "ptg.sqlite3"
        with sqlite3.connect(database) as con:
            score_id = con.execute("SELECT id FROM scores WHERE player_id=?", (player_id,)).fetchone()[0]
            con.execute("INSERT INTO flags(round_id,player_id,reason,detail,score_id,created_at) VALUES (?,?,?,?,?,?)",
                        (round_data["round_id"], player_id, "test flag", "test only", score_id, int(time.time())))
            con.execute("INSERT OR REPLACE INTO settings(key,value,updated_at) VALUES (?,?,?)",
                        ("site_title", "Contest Test", int(time.time())))

        self.api("admin/participants/reset", {"confirmation": "حذف همه"}, self.player, 403)
        self.api("admin/participants/reset", {"confirmation": "نه"}, self.admin, 400)
        self.api("admin/participants/reset", {"confirmation": "حذف همه"}, self.admin, 409)
        with sqlite3.connect(database) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM players").fetchone()[0], 1)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM scores").fetchone()[0], 1)

        self.api("admin/close", {}, self.admin)
        cleared = self.api("admin/participants/reset", {"confirmation": "حذف همه"}, self.admin)
        self.assertEqual(cleared["deleted"], {
            "players": 1, "scores": 1, "rounds": 1, "practice_sessions": 0,
            "practice_results": 0, "flags": 1, "player_rewards": 1, "feedback": 1,
        })
        self.api("profile", token=self.player, method="GET", status=401)
        settings = self.api("admin/settings", token=self.admin, method="GET")["settings"]
        self.assertEqual(settings["site_title"], "Contest Test")
        self.api("login", {"username": "admin", "password": self.admin_password})
        with sqlite3.connect(database) as con:
            for table in ("players", "scores", "rounds", "flags", "player_rewards", "feedback"):
                self.assertEqual(con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0], 0, table)
            active = json.loads(con.execute("SELECT value FROM settings WHERE key='active'").fetchone()[0])
            self.assertEqual((active["stage"], active["open"]), (92, 0))

    def test_participant_reset_blocks_an_auto_open_stage_without_an_end_time(self):
        self.set_stage("sort", 193, auto=1, start_at=int(time.time()) - 60, end_at=0, open=0)
        self.assertEqual(self.api("admin/active", token=self.admin, method="GET")["stage"]["state"], "open")
        self.api("admin/participants/reset", {"confirmation": "حذف همه"}, self.admin, status=409)
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM players").fetchone()[0], 1)
        self.api("admin/close", {}, self.admin)
        cleared = self.api("admin/participants/reset", {"confirmation": "حذف همه"}, self.admin)
        self.assertEqual(cleared["deleted"]["players"], 1)

    def test_admin_lists_are_paginated_and_csv_is_complete(self):
        now = int(time.time())
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            player_ids = []
            for index in range(105):
                cursor = con.execute(
                    "INSERT INTO players(name,username,student_id,recover_token,created_at) VALUES (?,?,?,?,?)",
                    (f"Seed {index}", f"seed{index:03d}", f"409990{index:03d}",
                     secrets.token_urlsafe(18), now),
                )
                player_ids.append(cursor.lastrowid)
                con.execute("""INSERT INTO scores(player_id,name,mode,lang,level,lines,score,win,time_left,created_at)
                                VALUES (?,?,?,?,?,?,?,?,?,?)""",
                             (cursor.lastrowid, f"Seed {index}", "sort", "js", 1, "1/1", index, 1, 10, now))
        first = self.api("admin/players?page=1&page_size=50", token=self.admin, method="GET")
        second = self.api("admin/players?page=2&page_size=50", token=self.admin, method="GET")
        self.assertEqual((first["total"], len(first["players"])), (106, 50))
        self.assertEqual((second["page"], len(second["players"])), (2, 50))
        rows = self.api("admin/results?page=3&page_size=50", token=self.admin, method="GET")
        self.assertEqual((rows["total"], rows["page"], len(rows["rows"])), (105, 3, 5))
        by_username = self.api("admin/results?search=seed104", token=self.admin, method="GET")
        self.assertEqual((by_username["total"], by_username["rows"][0]["username"]), (1, "seed104"))
        by_student_id = self.api("admin/results?search=409990104", token=self.admin, method="GET")
        self.assertEqual((by_student_id["total"], by_student_id["rows"][0]["student_id"]),
                         (1, "409990104"))
        raw, ctype = self.request("admin/export.csv", token=self.admin, method="GET")
        self.assertIn("text/csv", ctype)
        csv_lines = raw.decode("utf-8-sig").splitlines()
        self.assertEqual(len(csv_lines), 106)
        headers = csv_lines[0].split(",")
        self.assertEqual(headers[0], "id")
        self.assertIn("outcome", headers)
        self.assertIn("time_left_seconds", headers)
        self.assertIn("duration_ms", headers)

    def test_admin_player_and_result_search_matches_persian_and_latin_names(self):
        profile = self.api("profile", token=self.player, method="GET")
        player_id = profile["id"]
        now = int(time.time())
        persian_name = "نازنین حمداوی"
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            con.execute(
                "UPDATE players SET name=?,first_name=?,last_name=?,education_level=?,major=? WHERE id=?",
                (persian_name, "نازنین", "حمداوی", "کارشناسی ارشد", "علوم داده", player_id),
            )
            con.execute(
                """INSERT INTO scores(player_id,name,student_id,mode,lang,level,lines,score,win,outcome,
                                      time_left,duration_ms,created_at,stage)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (player_id, persian_name, "40123456", "sort", "js", 2, "1/4", 321, 0,
                 "partial", 11, 2340, now, 188),
            )

        for term in ("نازنین", "نازنین حمداوی", "Nazanin Hamdavi", "nAzAnIn hAmDaVi"):
            encoded = quote(term)
            players = self.api(f"admin/players?search={encoded}", token=self.admin, method="GET")
            self.assertEqual((players["total"], players["players"][0]["id"]), (1, player_id), term)
            results = self.api(f"admin/results?search={encoded}", token=self.admin, method="GET")
            self.assertEqual((results["total"], results["rows"][0]["name"]), (1, persian_name), term)
        degree_match = self.api(
            f"admin/players?search={quote('کارشناسی ارشد')}", token=self.admin, method="GET",
        )
        self.assertEqual((degree_match["total"], degree_match["players"][0]["education_level"],
                          degree_match["players"][0]["major"]), (1, "کارشناسی ارشد", "علوم داده"))
        major_match = self.api(
            f"admin/players?search={quote('علوم داده')}", token=self.admin, method="GET",
        )
        self.assertEqual((major_match["total"], major_match["players"][0]["education_level"]),
                         (1, "کارشناسی ارشد"))
        nonstudent_profile = self.api("profile", {
            "player_token": self.player, "education_level": "دانشجو نیستم", "major": "",
        })
        nonstudent_match = self.api(
            f"admin/players?search={quote('دانشجو نیستم')}", token=self.admin, method="GET",
        )
        self.assertEqual((nonstudent_match["total"], nonstudent_match["players"][0]["id"],
                          nonstudent_match["players"][0]["education_level"],
                          nonstudent_match["players"][0]["major"]),
                         (1, nonstudent_profile["id"], "دانشجو نیستم", ""))
        arabic_yeh = self.api(
            f"admin/players?search={quote('نازنين')}", token=self.admin, method="GET",
        )
        self.assertEqual(arabic_yeh["total"], 1)
        result = self.api("admin/results?stage=188", token=self.admin, method="GET")["rows"][0]
        self.assertEqual((result["time_left"], result["duration_ms"]), (11, 2340))

    def test_admin_result_search_edit_and_audit_reason(self):
        player_id = self.api("profile", token=self.player, method="GET")["id"]
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            cursor = con.execute(
                """INSERT INTO scores(player_id,name,student_id,mode,lang,level,lines,score,win,outcome,created_at,stage)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (player_id, "Searchable QA Result", "QA-SNAPSHOT-409", "sort", "js", 2,
                 "4/4", 420, 1, "win", int(time.time()), 91),
            )
            score_id = cursor.lastrowid

        filtered = self.api("admin/results?search=Searchable%20QA%20Result&page=1&page_size=10",
                            token=self.admin, method="GET")
        self.assertEqual((filtered["total"], filtered["rows"][0]["id"], filtered["rows"][0]["name"]),
                         (1, score_id, "Searchable QA Result"))
        snapshot_search = self.api("admin/results?search=QA-SNAPSHOT-409", token=self.admin, method="GET")
        self.assertEqual((snapshot_search["total"], snapshot_search["rows"][0]["id"]), (1, score_id))
        self.api("admin/result", {
            "action": "update", "score_id": score_id, "score": 9876, "win": 0,
            "outcome": "win", "reason": "مغایرت وضعیت پایان",
        }, self.admin, status=400)
        self.api("admin/result", {
            "action": "update", "score_id": score_id, "score": 9876, "win": 0,
            "outcome": "loss", "reason": "کوت",
        }, self.admin, status=400)
        changed = self.api("admin/result", {
            "action": "update", "score_id": score_id, "score": 9876, "win": 0,
            "outcome": "loss", "reason": "اصلاح با درخواست برگزارکننده",
        }, self.admin)
        self.assertEqual((changed["score"], changed["win"], changed["outcome"]),
                         (9876, 0, "loss"))
        audit = self.api("admin/overview", token=self.admin, method="GET")["audit"]
        update = next(event for event in audit if event["action"] == "result_update")
        self.assertIn("اصلاح با درخواست برگزارکننده", update["detail_summary"])
        revised = self.api("admin/results?search=Searchable%20QA%20Result&page=1&page_size=10",
                           token=self.admin, method="GET")["rows"][0]
        self.assertEqual((revised["score"], revised["win"], revised["outcome"]), (9876, 0, "loss"))


class SharedIpRateLimitTest(unittest.TestCase):
    def test_per_player_buckets_allow_many_players_behind_one_ip(self):
        with tempfile.TemporaryDirectory() as data_dir:
            env = dict(os.environ, DATA_DIR=data_dir, SECRET_KEY=secrets.token_hex(32), ADMIN_PASSWORD=secrets.token_urlsafe(20))
            script = """
from src import server
server._rate.clear()
server.RATE.update(per_min=30, per_player_min=2)
assert all(server.rate_ok('campus-nat', f'p{i}') for i in range(10) for _ in range(2))
assert not server.rate_ok('campus-nat', 'p0')
assert server.rate_ok('different-ip', 'p0') is False
print('rate buckets ok')
"""
            result = subprocess.run([sys.executable, "-c", script], cwd=ROOT, env=env,
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("rate buckets ok", result.stdout)


if __name__ == "__main__":
    unittest.main()
