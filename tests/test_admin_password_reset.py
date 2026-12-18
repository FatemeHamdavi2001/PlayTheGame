"""Password recovery writes a new hash without touching other settings."""
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from src.passwords import verify_password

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


if __name__ == "__main__":
    unittest.main()
