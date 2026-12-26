import contextlib
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from calcdays import cli
from calcdays import config_loader
from calcdays import logging_config


class TestCliParser(unittest.TestCase):
    def test_defaults_are_none(self):
        args = cli.parse_args([])

        self.assertIsNone(args.config)
        self.assertIsNone(args.history_dir)

    def test_parses_config_and_history_dir_as_paths(self):
        args = cli.parse_args(
            ["--config", "events.json", "--history-dir", "reports"]
        )

        self.assertEqual(args.config, Path("events.json"))
        self.assertEqual(args.history_dir, Path("reports"))

    def test_unknown_argument_exits_with_usage_error(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            with self.assertRaises(SystemExit):
                cli.parse_args(["--unknown"])

        self.assertIn("unrecognized arguments", stderr.getvalue())

    def test_missing_option_value_exits_with_usage_error(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            with self.assertRaises(SystemExit):
                cli.parse_args(["--config"])

        self.assertIn("expected one argument", stderr.getvalue())

    def test_help_exits_successfully(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            with self.assertRaises(SystemExit) as context:
                cli.parse_args(["--help"])

        self.assertEqual(context.exception.code, 0)
        text = stdout.getvalue()
        self.assertIn("--config", text)
        self.assertIn("--history-dir", text)


class TestCliPaths(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_default_app_dir_is_project_root_when_not_frozen(self):
        with patch.object(cli.sys, "frozen", False, create=True):
            self.assertEqual(
                cli.default_app_dir(), Path(cli.__file__).resolve().parent.parent
            )

    def test_default_app_dir_falls_back_to_cwd_when_installed(self):
        fake_package = self.tmp_path / "site-packages" / "calcdays"
        fake_package.mkdir(parents=True)
        fake_cli = fake_package / "cli.py"
        fake_cli.write_text("", encoding="utf-8")

        with patch.object(cli.sys, "frozen", False, create=True), patch.object(
            cli, "__file__", str(fake_cli)
        ):
            self.assertEqual(cli.default_app_dir(), Path.cwd())

    def test_default_app_dir_is_exe_directory_when_frozen(self):
        exe_dir = self.tmp_path / "dist"
        exe_dir.mkdir()
        fake_exe = exe_dir / "CalcDays.exe"
        fake_exe.write_text("", encoding="utf-8")

        with patch.object(cli.sys, "frozen", True, create=True), patch.object(
            cli.sys, "executable", str(fake_exe)
        ):
            self.assertEqual(cli.default_app_dir(), exe_dir.resolve())

    def test_default_history_dir_uses_default_app_dir(self):
        with patch.object(
            cli, "default_app_dir", return_value=self.tmp_path
        ) as default_app_dir:
            self.assertEqual(
                cli.default_history_dir(),
                self.tmp_path / "Dates_from_history",
            )
        default_app_dir.assert_called_once_with()

    def test_find_default_config_prefers_json(self):
        json_path = self.tmp_path / cli.DEFAULT_CONFIG_JSON
        py_path = self.tmp_path / cli.LEGACY_CONFIG_PY
        json_path.write_text('{"events": []}', encoding="utf-8")
        py_path.write_text("", encoding="utf-8")

        self.assertEqual(cli.find_default_config(self.tmp_path), json_path)

    def test_find_default_config_falls_back_to_legacy_python(self):
        py_path = self.tmp_path / cli.LEGACY_CONFIG_PY
        py_path.write_text("", encoding="utf-8")

        self.assertEqual(cli.find_default_config(self.tmp_path), py_path)

    def test_find_default_config_uses_app_dir_when_not_given(self):
        json_path = self.tmp_path / cli.DEFAULT_CONFIG_JSON
        json_path.write_text('{"events": []}', encoding="utf-8")

        with patch.object(cli, "default_app_dir", return_value=self.tmp_path):
            self.assertEqual(cli.find_default_config(), json_path)

    def test_find_default_config_missing_lists_candidates_and_hint(self):
        with self.assertRaises(config_loader.ConfigError) as context:
            cli.find_default_config(self.tmp_path)

        message = str(context.exception)
        self.assertIn(cli.DEFAULT_CONFIG_JSON, message)
        self.assertIn(cli.LEGACY_CONFIG_PY, message)
        self.assertIn("--config", message)
        self.assertIn(cli.EXAMPLE_CONFIG_JSON, message)
        self.assertIn(str(self.tmp_path), message)


class TestCliRun(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)
        self._log_dir_patch = patch(
            "calcdays.logging_config.default_log_dir",
            return_value=self.tmp_path / "logs",
        )
        self._log_dir_patch.start()

    def tearDown(self):
        logging_config.close_logging()
        self._log_dir_patch.stop()
        self._tmp.cleanup()

    def test_run_forwards_parsed_options_and_today(self):
        today = date(2026, 6, 15)
        with patch("calcdays.main.run_cli", return_value=0) as run_cli:
            result = cli.run(
                [
                    "--config",
                    "events.json",
                    "--history-dir",
                    "reports",
                ],
                today=today,
            )

        self.assertEqual(result, 0)
        run_cli.assert_called_once_with(
            today=today,
            config_path=Path("events.json"),
            history_dir=Path("reports"),
        )

    def test_run_end_to_end_with_json_config_and_history_dir(self):
        config_path = self.tmp_path / "events.json"
        config_path.write_text(
            json.dumps(
                {
                    "events": [
                        {
                            "kind": "interval",
                            "start_date": "2026-06-10",
                            "num_days": 8,
                            "title": "alpha",
                            "description": "Alpha desc",
                        },
                        {
                            "kind": "target",
                            "target_date": "2026-06-20",
                            "title": "beta",
                        },
                    ]
                }
            ),
            encoding="utf-8",
        )
        history_dir = self.tmp_path / "reports"
        output = io.StringIO()

        with patch("builtins.input", side_effect=["F", ""]):
            with contextlib.redirect_stdout(output):
                exit_code = cli.run(
                    [
                        "--config",
                        str(config_path),
                        "--history-dir",
                        str(history_dir),
                    ],
                    today=date(2026, 6, 15),
                )

        self.assertEqual(exit_code, 0)
        report_path = history_dir / "2026-06-15" / "output_2026-06-15.txt"
        self.assertTrue(report_path.is_file())
        report = report_path.read_text(encoding="utf-8")
        self.assertIn("alpha", report)
        self.assertIn("Alpha desc", report)
        self.assertIn("Next payment date 2026-06-18, 5 days have passed!", report)
        self.assertIn("beta", report)
        self.assertIn("Target date 2026-06-20", report)
        stdout = output.getvalue()
        self.assertIn("alpha", stdout)
        self.assertIn("Target date", stdout)

    def test_run_uses_default_json_config_and_default_history_dir(self):
        app_dir = self.tmp_path / "app"
        app_dir.mkdir()
        (app_dir / cli.DEFAULT_CONFIG_JSON).write_text(
            json.dumps(
                {
                    "events": [
                        {
                            "kind": "target",
                            "target_date": "2026-06-20",
                            "title": "json choice",
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        (app_dir / cli.LEGACY_CONFIG_PY).write_text(
            "target_events = [{'target_date': '2026-06-20', "
            "'title': 'python choice'}]\n",
            encoding="utf-8",
        )
        output = io.StringIO()

        with patch.object(
            cli, "default_app_dir", return_value=app_dir
        ), patch("builtins.input", side_effect=["F", ""]):
            with contextlib.redirect_stdout(output):
                exit_code = cli.run([], today=date(2026, 6, 15))

        self.assertEqual(exit_code, 0)
        report_path = (
            app_dir
            / "Dates_from_history"
            / "2026-06-15"
            / "output_2026-06-15.txt"
        )
        self.assertTrue(report_path.is_file())
        report = report_path.read_text(encoding="utf-8")
        self.assertIn("json choice", report)
        self.assertNotIn("python choice", report)
        self.assertIn("json choice", output.getvalue())

    def test_run_reports_missing_default_config_without_traceback(self):
        empty_app_dir = self.tmp_path / "empty"
        empty_app_dir.mkdir()
        output = io.StringIO()

        with patch.object(
            cli, "default_app_dir", return_value=empty_app_dir
        ), patch("builtins.input", side_effect=["F"]):
            with contextlib.redirect_stdout(output):
                exit_code = cli.run([], today=date(2026, 6, 15))

        self.assertEqual(exit_code, 1)
        text = output.getvalue()
        self.assertIn("Config error: Config file not found", text)
        self.assertIn("--config", text)
        self.assertNotIn("Traceback", text)
        self.assertFalse(
            (empty_app_dir / "Dates_from_history" / "2026-06-15").exists()
        )

    def test_run_with_explicit_valid_config_ignores_frozen_defaults(self):
        config_path = self.tmp_path / "events.json"
        config_path.write_text(
            json.dumps(
                {
                    "events": [
                        {
                            "kind": "target",
                            "target_date": "2026-06-20",
                            "title": "alpha",
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        history_dir = self.tmp_path / "history"
        output = io.StringIO()

        with patch("builtins.input", side_effect=["F", ""]):
            with contextlib.redirect_stdout(output):
                exit_code = cli.run(
                    [
                        "--config",
                        str(config_path),
                        "--history-dir",
                        str(history_dir),
                    ],
                    today=date(2026, 6, 15),
                )

        self.assertEqual(exit_code, 0)
        self.assertTrue(
            (history_dir / "2026-06-15" / "output_2026-06-15.txt").is_file()
        )


if __name__ == "__main__":
    unittest.main()
