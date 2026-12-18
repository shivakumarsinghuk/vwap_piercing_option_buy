import tempfile
from pathlib import Path
from unittest import TestCase

from executor import validate_arguments


class TestExecutorOptions(TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.login_yaml = Path(self.temp_dir.name) / "login.yml"
        self.login_yaml.write_text(
            "broker: kite\nuser_id: yaml-user\n",
            encoding="utf-8",
        )

    def test_sheets_and_logging_are_disabled_by_default(self):
        args = validate_arguments(["--login-yaml", str(self.login_yaml)])

        self.assertFalse(args.userinterface)
        self.assertFalse(args.log_to_gsheet)
        self.assertIsNone(args.key)
        self.assertIsNone(args.interval)

    def test_interval_override_is_available_for_two_reverse_candle(self):
        args = validate_arguments([
            "--login-yaml", str(self.login_yaml),
            "--logic", "two_reverse_candle",
            "--interval", "10",
        ])

        self.assertEqual(args.interval, 10)

    def test_interval_override_requires_two_reverse_candle_logic(self):
        with self.assertRaises(SystemExit):
            validate_arguments([
                "--login-yaml", str(self.login_yaml),
                "--logic", "example",
                "--interval", "10",
            ])

    def test_logging_requires_key(self):
        with self.assertRaises(SystemExit):
            validate_arguments([
                "--login-yaml", str(self.login_yaml),
                "--log-to-gsheet", "true",
            ])

    def test_logging_with_key_is_enabled(self):
        args = validate_arguments([
            "--login-yaml", str(self.login_yaml),
            "--key", "service-account.json",
            "--log-to-gsheet", "true",
        ])

        self.assertTrue(args.log_to_gsheet)
        self.assertEqual(args.key, "service-account.json")

    def test_explicit_sheets_interface_requires_key(self):
        with self.assertRaises(SystemExit):
            validate_arguments([
                "--login-yaml", str(self.login_yaml),
                "--userinterface", "gsheet",
            ])
