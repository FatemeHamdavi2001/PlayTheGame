"""Password recovery writes a new hash without touching other settings."""
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from src.admin_password import bootstrap_admin_password
from src.passwords import hash_password, verify_password

ROOT = Path(__file__).resolve().parents[1]


class AdminPasswordResetTest(unittest.TestCase):
    def test_reset_script_generates_a_new_password_and_preserves_site_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "ptg.sqlite3"
            old_hash = "not-a-recoverable-password-hash"
            with sqlite3.connect(db) as con:
                con.execute("CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at INTEGER NOT NULL)")
                con.executemany(
                    "INSERT INTO settings(key,value,updated_at) VALUES (?,?,0)",
                    [("admin_password_hash", old_hash), ("site_title", "Test site")],
                )

            env = dict(os.environ, DATA_DIR=directory)
            env.pop("ADMIN_PASSWORD", None)
            result = subprocess.run(
                [sys.executable, str(ROOT / "reset-admin-password.py")],
                cwd=ROOT, env=env, input="", text=True, capture_output=True, timeout=15,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            match = re.search(r"رمز تازه: ([A-Za-z0-9]+)", result.stdout)
            self.assertIsNotNone(match, result.stdout)
            new_password = match.group(1)
            with sqlite3.connect(db) as con:
                values = dict(con.execute("SELECT key, value FROM settings"))

            self.assertNotEqual(values["admin_password_hash"], old_hash)
            self.assertTrue(verify_password(new_password, values["admin_password_hash"]))
            self.assertEqual(values["site_title"], "Test site")
            password_file = Path(directory) / "admin-password.txt"
            self.assertEqual(password_file.read_text(encoding="utf-8").strip(), new_password)
            if os.name == "posix":
                self.assertEqual(password_file.stat().st_mode & 0o777, 0o600)

    def test_first_start_saves_generated_password_beside_the_database(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "ptg.sqlite3"
            with sqlite3.connect(db) as con:
                con.row_factory = sqlite3.Row
                con.execute("CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at INTEGER NOT NULL)")
                con.execute("INSERT INTO settings(key,value,updated_at) VALUES ('site_title','Test site',0)")
                env = dict(os.environ, ADMIN_PASSWORD="")
                with patch.dict(os.environ, env, clear=True):
                    source, warning = bootstrap_admin_password(con, hash_password, directory)
                self.assertEqual(source, "generated")
                match = re.search(r"رمز ادمین ساخته شد: ([A-Za-z0-9]+)", warning)
                self.assertIsNotNone(match, warning)
                password = match.group(1)
                saved = Path(directory) / "admin-password.txt"
                self.assertEqual(saved.read_text(encoding="utf-8").strip(), password)
                values = dict(con.execute("SELECT key, value FROM settings"))
                self.assertTrue(verify_password(password, values["admin_password_hash"]))
                if os.name == "posix":
                    self.assertEqual(saved.stat().st_mode & 0o777, 0o600)
                with patch.dict(os.environ, env, clear=True):
                    source, warning = bootstrap_admin_password(con, hash_password, directory)
                self.assertEqual((source, warning), ("db", ""))
                self.assertEqual(saved.read_text(encoding="utf-8").strip(), password)


if __name__ == "__main__":
    unittest.main()
