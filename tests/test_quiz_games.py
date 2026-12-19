"""Coverage for all independent quiz mechanics and their HTTP contract."""
from __future__ import annotations

from itertools import combinations
import csv
import io
import json
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from src import quiz_games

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
    def test_every_mode_builds_and_grades_for_every_language_and_level(self):
        total = 0
        for language in quiz_games.LANG_NAMES:
            for level in (1, 2, 3):
                for mode in quiz_games.MODE_KINDS:
                    public, private = quiz_games.build(mode, language, level)
                    result = quiz_games.grade(mode, private, correct_response(mode, private))
                    self.assertTrue(result["full"], (mode, language, level, result))
                    self.assertEqual(result["correct_units"], result["total_units"])
                    self.assertNotIn("private", public)
                    self.assertNotIn("answer", public)
                    self.assertNotIn("correct_order", public)
                    total += 1
        self.assertEqual(total, 15 * 4 * 3)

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


class QuizApiTest(unittest.TestCase):
    def setUp(self):
        self.data = tempfile.TemporaryDirectory()
        self.addCleanup(self.data.cleanup)
        self.admin_password = secrets.token_urlsafe(20)
        env = dict(os.environ, DATA_DIR=self.data.name, ADMIN_PASSWORD=self.admin_password,
                   SECRET_KEY=secrets.token_hex(32))
        self.app = subprocess.Popen(
            [sys.executable, "-u", "-c", "from src.server import ThreadingHTTPServer, H; s=ThreadingHTTPServer(('127.0.0.1',0),H); print('listen:',s.server_port,flush=True); s.serve_forever()"],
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
            "major": "علوم کامپیوتر", "password": self.player_password,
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

        avatar = "data:image/webp;base64," + ("A" * 40_000)
        photo = self.api("profile", {"player_token": self.player, "avatar": avatar})
        self.assertEqual(photo["avatar"], avatar)

        self.api("profile", {"player_token": self.player, "theme": "not-a-theme"}, status=400)
        self.assertEqual(self.api("profile", token=self.player, method="GET")["theme"], "ocean")

    def test_released_student_id_can_be_replaced_and_play_continues(self):
        profile = self.api("profile", token=self.player, method="GET")
        player_id = profile["id"]
        self.api("admin/player", {"player_id": player_id, "action": "release_sid"}, self.admin)
        self.assertEqual(self.api("profile", token=self.player, method="GET")["student_id"], "")

        second = {
            "username": "secondplayer", "first_name": "بازیکن", "last_name": "دوم",
            "student_id": "40123457", "phone": "09120000002", "major": "علوم کامپیوتر",
            "password": secrets.token_urlsafe(15) + "aA1",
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
            con.execute("""INSERT INTO scores(player_id,name,mode,lang,level,lines,score,win,created_at)
                            VALUES (?,?,?,?,?,?,?,?,?)""",
                         (profile["id"], "=1+1", "sort", "js", 2, "3", 100, 0, int(time.time())))
        raw, content_type = self.request("admin/export.csv", token=self.admin, method="GET")
        self.assertIn("text/csv", content_type)
        rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
        self.assertEqual(rows[0]["name"], "'=1+1")
        self.assertEqual(rows[0]["username"], "'=HYPERLINK(1)")
        self.assertEqual(rows[0]["major"], "'\t+1+1")

    def test_player_rewards_api_pages_beyond_the_first_hundred(self):
        profile = self.api("profile", token=self.player, method="GET")
        player_id = profile["id"]
        database = Path(self.data.name) / "ptg.sqlite3"
        now = int(time.time())
        with sqlite3.connect(database) as con:
            con.executemany(
                "INSERT INTO player_rewards(player_id,kind,title,message,emoji,created_at,created_by) VALUES (?,?,?,?,?,?,?)",
                [(player_id, "gift", f"جایزه {i}", "", "🎁", now + i, "admin") for i in range(125)],
            )
        first = self.api(f"admin/player-rewards?player_id={player_id}&page=1&page_size=50", token=self.admin, method="GET")
        third = self.api(f"admin/player-rewards?player_id={player_id}&page=3&page_size=50", token=self.admin, method="GET")
        self.assertEqual((first["total"], len(first["rewards"])), (125, 50))
        self.assertEqual((third["page"], len(third["rewards"])), (3, 25))
        self.assertEqual(first["rewards"][0]["title"], "جایزه 124")
        self.assertEqual(third["rewards"][-1]["title"], "جایزه 0")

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
            "player_id": player_id, "kind": "occasion", "emoji": "🎂",
            "title": "جایزهٔ تولد", "message": "از طرف برگزارکننده، با آرزوی موفقیت!",
        }, self.admin)
        self.assertGreater(gift["reward_id"], 0)
        listed = self.api(f"admin/player-rewards?player_id={player_id}", token=self.admin, method="GET")
        self.assertEqual(listed["rewards"][0]["title"], "جایزهٔ تولد")
        profile = self.api("profile", token=self.player, method="GET")
        self.assertEqual(profile["rewards"][0]["emoji"], "🎂")
        self.api("admin/player-reward", {
            "action": "delete", "player_id": player_id, "reward_id": gift["reward_id"],
        }, self.admin)
        self.assertEqual(self.api("profile", token=self.player, method="GET")["rewards"], [])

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
        profile = self.api("profile", token=self.player, method="GET")
        self.assertEqual(set(profile["badges"]), {"predict"})
        self.assertEqual(profile["badge_names"], {"predict": "حدس خروجی"})
        self.assertEqual(self.api("topics", token=self.player, method="GET")["topics"], profile["badge_names"])

    def set_stage(self, mode, stage, **extra):
        body = {"games": [mode], "mode": mode, "stage": stage, "lang": "js", "level": 2,
                "time": 30, "shields": 2, "bonus": 1, "open": 1}
        body.update(extra)
        self.api("admin/active", body, self.admin)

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
                self.assertIn("prompt", public)
                self.assertNotIn("private", public)
                self.assertNotIn("answer", public)
                self.assertNotIn("correct_order", public)
                private = self.private_for(round_data["round_id"])["private"]
                self.api("round-start", {"round_token": round_data["round_token"]}, self.player)
                response = correct_response(mode, private)
                progress = self.api("round-progress", {"round_token": round_data["round_token"], "response": response}, self.player)
                self.assertTrue(progress["full"], mode)
                self.assertNotIn("explanation", progress)
                self.assertEqual(progress["response_units"], progress["total_units"])
                result = self.api("finish-round", {"round_token": round_data["round_token"], "response": response,
                                                     "seconds_left": 999999, "duration_ms": 0}, self.player)
                self.assertTrue(result["win"], mode)
                self.assertTrue(result["server_trusted"])
                self.assertEqual(result["score"], 1000 + result["time_left"] * 10 + round_data["line_count"] * 25)
                self.api("finish-round", {"round_token": round_data["round_token"], "response": response}, self.player, 409)
        profile = self.api("profile", token=self.player, method="GET")
        self.assertEqual((profile["rank"], profile["ranked_players"]), (1, 1))

    def test_server_clock_ignores_client_time_and_rejects_a_late_win(self):
        self.set_stage("sort", 80, time=10, bonus=0)
        round_data = self.api("begin-round", {}, self.player)
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            self.assertIsNone(con.execute("SELECT seen_at FROM rounds WHERE id=?", (round_data["round_id"],)).fetchone()[0])
        self.api("round-start", {"round_token": round_data["round_token"]}, self.player)
        private = self.private_for(round_data["round_id"])["private"]
        response = correct_response("sort", private)
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            forced_start = int(time.time()) - 120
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
                   "student_id": "40999999", "phone": "09120000002", "major": "طراحی بازی",
                   "password": secrets.token_urlsafe(15) + "aA1"}
        self.api("register", account)
        self.api("admin/settings", {"registration_open": "0"}, self.admin)
        self.assertFalse(self.api("site", method="GET")["registration_open"])
        account.update(username="signupclosed", student_id="40999998")
        self.api("register", account, status=403)

    def test_admin_saves_return_the_server_canonical_stage_and_settings(self):
        title = "مرحله" * 25
        stage = self.api("admin/active", {
            "title": title, "stage": 0, "games": ["sort"], "mode": "sort", "lang": "js",
            "level": 3, "time": 120, "shields": 3, "bonus": 6, "open": 1,
        }, self.admin)["stage"]
        self.assertEqual(stage["title"], title[:60])
        self.assertEqual(stage["stage"], 1)
        self.assertEqual((stage["time"], stage["shields"], stage["bonus"]), (120, 3, 6))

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

    def test_reset_clears_results_rounds_and_contest_progress(self):
        self.set_stage("predict", 90)
        round_data = self.api("begin-round", {}, self.player)
        private = self.private_for(round_data["round_id"])["private"]
        response = correct_response("predict", private)
        self.api("finish-round", {"round_token": round_data["round_token"], "response": response}, self.player)
        before = self.api("my-stage", token=self.player, method="GET")
        self.assertEqual(before["games_played"], 1)
        reset = self.api("scores/reset", {}, self.admin)
        self.assertGreaterEqual(reset["deleted"], 1)
        after = self.api("my-stage", token=self.player, method="GET")
        self.assertEqual(after["games_played"], 0)
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM rounds").fetchone()[0], 0)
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
            "players": 1, "scores": 1, "rounds": 1, "flags": 1,
            "player_rewards": 1, "feedback": 1,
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

    def test_admin_lists_are_paginated_and_csv_is_complete(self):
        now = int(time.time())
        with sqlite3.connect(Path(self.data.name) / "ptg.sqlite3") as con:
            player_ids = []
            for index in range(105):
                cursor = con.execute("INSERT INTO players(name,recover_token,created_at) VALUES (?,?,?)",
                                     (f"Seed {index}", secrets.token_urlsafe(18), now))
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
        raw, ctype = self.request("admin/export.csv", token=self.admin, method="GET")
        self.assertIn("text/csv", ctype)
        csv_lines = raw.decode("utf-8-sig").splitlines()
        self.assertEqual(len(csv_lines), 106)
        self.assertIn("outcome", csv_lines[0].split(","))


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
