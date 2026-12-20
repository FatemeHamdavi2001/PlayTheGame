"""The local launcher supplies only per-run random secrets, never a fixed fallback."""
import os
from pathlib import Path
import secrets
import tempfile
import unittest

from run import prepare_server_env


class LocalLauncherSecretTest(unittest.TestCase):
    def test_missing_secret_gets_a_fresh_ephemeral_random_value(self):
        previous_directory = os.getcwd()
        try:
            with tempfile.TemporaryDirectory() as directory:
                os.chdir(directory)
                first, generated_first, error_first = prepare_server_env({})
                second, generated_second, error_second = prepare_server_env({})

                self.assertIsNone(error_first)
                self.assertIsNone(error_second)
                self.assertTrue(generated_first)
                self.assertTrue(generated_second)
                self.assertEqual(len(first["SECRET_KEY"].encode("utf-8")), 64)
                self.assertNotEqual(first["SECRET_KEY"], second["SECRET_KEY"])
                self.assertEqual(list(Path(directory).iterdir()), [])
        finally:
            os.chdir(previous_directory)

    def test_operator_key_is_passed_through_without_replacement(self):
        configured = secrets.token_hex(32)
        env, generated, error = prepare_server_env({"SECRET_KEY": configured, "OTHER": "value"})
        self.assertIsNone(error)
        self.assertFalse(generated)
        self.assertEqual(env["SECRET_KEY"], configured)
        self.assertEqual(env["OTHER"], "value")

    def test_invalid_configured_key_fails_instead_of_being_silently_replaced(self):
        for value in ("short", "local-dev-secret-change-me", "ptg-local-secret-change-me", "change-me"):
            with self.subTest(value=value):
                env, generated, error = prepare_server_env({"SECRET_KEY": value})
                self.assertFalse(generated)
                self.assertIsNotNone(error)
                self.assertEqual(env["SECRET_KEY"], value)


if __name__ == "__main__":
    unittest.main()
