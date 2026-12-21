"""Admin password bootstrap persists a generated one-time credential securely."""
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from src.admin_password import bootstrap_admin_password
from src.passwords import hash_password, verify_password


class AdminPasswordBootstrapTest(unittest.TestCase):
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
