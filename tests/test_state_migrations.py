"""Additive schema migration checks using a disposable legacy database."""
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PracticeSchemaMigrationTest(unittest.TestCase):
    def test_migration_preserves_admin_selected_games_and_order(self):
        import json
        with tempfile.TemporaryDirectory() as data_dir:
            database = Path(data_dir) / "ptg.sqlite3"
            with sqlite3.connect(database) as con:
                con.execute("CREATE TABLE settings(key TEXT PRIMARY KEY,value TEXT NOT NULL,updated_at INTEGER NOT NULL)")
                con.execute("INSERT INTO settings VALUES('active',?,?)", (
                    json.dumps({"mode": "graph", "games": ["graph", "sort"], "open": 1}), 1700000000,
                ))
            subprocess.run(
                [sys.executable, "-c", "from src import state; state.init()"],
                cwd=ROOT, env=dict(os.environ, DATA_DIR=data_dir), check=True, timeout=15,
            )
            with sqlite3.connect(database) as con:
                active = json.loads(con.execute("SELECT value FROM settings WHERE key='active'").fetchone()[0])
            self.assertEqual(active["games"], ["graph", "sort"])
            self.assertEqual(active["mode"], "graph")
            self.assertEqual(active["open"], 1)

    def test_practice_tables_are_added_without_removing_existing_accounts_or_results(self):
        with tempfile.TemporaryDirectory() as data_dir:
            database = Path(data_dir) / "ptg.sqlite3"
            with sqlite3.connect(database) as con:
                con.executescript("""
                    CREATE TABLE players (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        major TEXT NOT NULL DEFAULT '',
                        recover_token TEXT NOT NULL,
                        created_at INTEGER NOT NULL,
                        ip TEXT
                    );
                    CREATE TABLE rounds (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        player_id INTEGER NOT NULL,
                        puzzle_key TEXT NOT NULL,
                        mode TEXT NOT NULL,
                        lang TEXT NOT NULL,
                        level INTEGER NOT NULL,
                        lines INTEGER NOT NULL,
                        issued_at INTEGER NOT NULL,
                        seen_at INTEGER,
                        status TEXT NOT NULL DEFAULT 'issued'
                    );
                    CREATE TABLE scores (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        player_id INTEGER,
                        name TEXT NOT NULL,
                        mode TEXT NOT NULL,
                        lang TEXT NOT NULL,
                        level INTEGER NOT NULL,
                        lines TEXT NOT NULL,
                        score INTEGER NOT NULL,
                        win INTEGER NOT NULL,
                        created_at INTEGER NOT NULL,
                        duration_ms INTEGER,
                        round_id INTEGER
                    );
                    INSERT INTO players(name,major,recover_token,created_at,ip)
                        VALUES ('بازیکن قدیمی','علوم کامپیوتر','legacy-recover-token',1700000000,'127.0.0.1');
                    INSERT INTO rounds(player_id,puzzle_key,mode,lang,level,lines,issued_at,status)
                        VALUES (1,'legacy-puzzle','sort','js',2,4,1700000001,'done');
                    INSERT INTO scores(player_id,name,mode,lang,level,lines,score,win,created_at,duration_ms,round_id)
                        VALUES (1,'بازیکن قدیمی','sort','js',2,'4/4',4321,1,1700000002,2300,1);
                """)

            env = dict(os.environ, DATA_DIR=data_dir)
            subprocess.run(
                [sys.executable, "-c", "from src import state; state.init()"],
                cwd=ROOT, env=env, check=True, timeout=15,
            )

            with sqlite3.connect(database) as con:
                self.assertEqual(
                    con.execute("SELECT id,name,recover_token FROM players").fetchall(),
                    [(1, "بازیکن قدیمی", "legacy-recover-token")],
                )
                self.assertEqual(
                    con.execute("SELECT major,education_level FROM players WHERE id=1").fetchone(),
                    ("علوم کامپیوتر", ""),
                )
                self.assertEqual(
                    con.execute("SELECT id,player_id,puzzle_key,status FROM rounds").fetchall(),
                    [(1, 1, "legacy-puzzle", "done")],
                )
                self.assertEqual(
                    con.execute("SELECT id,player_id,name,score,win,round_id FROM scores").fetchall(),
                    [(1, 1, "بازیکن قدیمی", 4321, 1, 1)],
                )
                tables = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                self.assertTrue({"practice_sessions", "practice_results"}.issubset(tables))
                self.assertEqual(
                    con.execute("SELECT outcome FROM scores WHERE id=1").fetchone()[0], "win",
                )
                self.assertEqual(
                    con.execute("SELECT timed_out FROM scores WHERE id=1").fetchone()[0], 0,
                )


if __name__ == "__main__":
    unittest.main()
