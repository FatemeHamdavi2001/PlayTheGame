"""Required signing configuration must fail closed instead of minting a fallback."""
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RequiredSecurityConfigTest(unittest.TestCase):
    def run_auth_import(self, directory, extra=None):
        env = dict(os.environ, DATA_DIR=directory)
        env.pop("SECRET_KEY", None)
        env.update(extra or {})
        return subprocess.run(
            [sys.executable, "-c", "import src.auth"], cwd=ROOT, env=env,
            text=True, capture_output=True, timeout=10,
        )

    def test_missing_secret_key_fails_without_creating_a_fallback_file(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_auth_import(directory)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("SECRET_KEY is required", result.stderr)
            self.assertFalse((Path(directory) / ".session_key").exists())

    def test_short_and_known_placeholder_secrets_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            short = self.run_auth_import(directory, {"SECRET_KEY": "too-short"})
            placeholder = self.run_auth_import(directory, {"SECRET_KEY": "local-dev-secret-change-me"})
            self.assertNotEqual(short.returncode, 0)
            self.assertNotEqual(placeholder.returncode, 0)
            self.assertIn("SECRET_KEY", short.stderr)
            self.assertIn("placeholder", placeholder.stderr)

    def test_configured_secret_is_used_without_local_secret_file(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_auth_import(directory, {"SECRET_KEY": secrets.token_hex(32)})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((Path(directory) / ".session_key").exists())


if __name__ == "__main__":
    unittest.main()
