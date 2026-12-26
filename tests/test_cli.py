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
        self.assertIsNone(args.ics)
        self.assertEqual(args.remind_days, (5, 0))

    def test_parses_config_and_history_dir_as_paths(self):
        args = cli.parse_args(
            ["--config", "events.json", "--history-dir", "reports"]
        )

        self.assertEqual(args.config, Path("events.json"))
        self.assertEqual(args.history_dir, Path("reports"))

    def test_parses_ics_and_remind_days(self):
        args = cli.parse_args(
            ["--ics", "calendar.ics", "--remind-days", " 7, 3,1,0 "]
        )

        self.assertEqual(args.ics, Path("calendar.ics"))
        self.assertEqual(args.remind_days, (7, 3, 1, 0))

    def test_invalid_remind_days_exits_with_usage_error(self):
        for value in ("abc", "-1", "", "5,,0", "1.5"):
            with self.subTest(value=value):
                stderr = io.StringIO()
                with contextlib.redirect_stderr(stderr):
                    with self.assertRaises(SystemExit) as context:
                        cli.parse_args(["--remind-days", value])

                self.assertEqual(context.exception.code, 2)
                text = stderr.getvalue()
                self.assertIn("--remind-days", text)
                self.assertIn(
                    "expected comma-separated non-negative integers", text
                )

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
        self.assertIn("--ics", text)
        self.assertIn("--remind-days", text)
        self.assertIn("First run:", text)
        self.assertIn("date_calculation_example.json", text)
        self.assertIn("date_calculation.json", text)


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

    def test_default_ics_path_uses_default_app_dir(self):
        with patch.object(
            cli, "default_app_dir", return_value=self.tmp_path
        ) as default_app_dir:
            self.assertEqual(
                cli.default_ics_path(),
                self.tmp_path / "ics" / "calendar.ics",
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
        with self.assertRaises(cli.MissingDefaultConfigError) as context:
            cli.find_default_config(self.tmp_path)

        message = str(context.exception)
        self.assertEqual(context.exception.base, self.tmp_path)
        self.assertIn(cli.DEFAULT_CONFIG_JSON, message)
        self.assertIn(cli.LEGACY_CONFIG_PY, message)
        self.assertIn("--config", message)
        self.assertIn(f"Create {cli.DEFAULT_CONFIG_JSON} there", message)
        self.assertIn(cli.EXAMPLE_CONFIG_JSON, message)
        self.assertIn("choose M", message)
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
                    "--ics",
                    "calendar.ics",
                    "--remind-days",
                    "7,0",
                ],
                today=today,
            )

        self.assertEqual(result, 0)
        run_cli.assert_called_once_with(
            today=today,
            config_path=Path("events.json"),
            history_dir=Path("reports"),
            ics_path=Path("calendar.ics"),
            remind_days=(7, 0),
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

        with patch("builtins.input", side_effect=["F", "N", ""]):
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
        ), patch("builtins.input", side_effect=["F", "N", ""]):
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
        ), patch("builtins.input", side_effect=["F", "N"]):
            with contextlib.redirect_stdout(output):
                exit_code = cli.run([], today=date(2026, 6, 15))

        self.assertEqual(exit_code, 1)
        text = output.getvalue()
        self.assertIn("Config error: Config file not found", text)
        self.assertIn("--config", text)
        self.assertNotIn("Traceback", text)
        self.assertFalse((empty_app_dir / cli.DEFAULT_CONFIG_JSON).exists())
        self.assertFalse(
            (empty_app_dir / "Dates_from_history" / "2026-06-15").exists()
        )

    def test_run_creates_template_config_from_default_prompt(self):
        empty_app_dir = self.tmp_path / "empty"
        empty_app_dir.mkdir()
        output = io.StringIO()

        with patch.object(
            cli, "default_app_dir", return_value=empty_app_dir
        ), patch("builtins.input", side_effect=["F", "Y", ""]):
            with contextlib.redirect_stdout(output):
                exit_code = cli.run([], today=date(2026, 6, 15))

        self.assertEqual(exit_code, 0)
        config_path = empty_app_dir / cli.DEFAULT_CONFIG_JSON
        self.assertTrue(config_path.is_file())
        self.assertEqual(len(config_loader.load_events_from_json(config_path)), 2)
        text = output.getvalue()
        self.assertIn(f"Config template created: {config_path}", text)
        self.assertIn("start CalcDays again and choose F", text)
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

        with patch("builtins.input", side_effect=["F", "N", ""]):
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

    def test_run_end_to_end_with_ics_export(self):
        config_path = self.tmp_path / "events.json"
        config_path.write_text(
            json.dumps(
                {
                    "events": [
                        {
                            "kind": "target",
                            "target_date": "2026-06-10",
                            "title": "passed event",
                        },
                        {
                            "kind": "target",
                            "target_date": "2026-01-31",
                            "title": "monthly rent",
                            "description": "Monthly rent, flat.",
                            "repeat": "monthly",
                            "repeat_until": "2027-12-31",
                        },
                        {
                            "kind": "target",
                            "target_date": "2026-06-20",
                            "title": "future event",
                        },
                    ]
                }
            ),
            encoding="utf-8",
        )
        history_dir = self.tmp_path / "reports"
        ics_path = self.tmp_path / "exports" / "calendar.ics"
        output = io.StringIO()

        with patch("builtins.input", side_effect=["F", ""]):
            with contextlib.redirect_stdout(output):
                exit_code = cli.run(
                    [
                        "--config",
                        str(config_path),
                        "--history-dir",
                        str(history_dir),
                        "--ics",
                        str(ics_path),
                        "--remind-days",
                        "7,0",
                    ],
                    today=date(2026, 6, 15),
                )

        self.assertEqual(exit_code, 0)
        self.assertTrue(
            (history_dir / "2026-06-15" / "output_2026-06-15.txt").is_file()
        )
        self.assertTrue(ics_path.is_file())
        content = ics_path.read_bytes().decode("utf-8")
        self.assertTrue(content.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertEqual(content.count("BEGIN:VEVENT"), 2)
        self.assertNotIn("passed event", content)
        self.assertIn("SUMMARY:monthly rent\r\n", content)
        self.assertIn(
            "RRULE:FREQ=MONTHLY;BYMONTHDAY=-1;UNTIL=20271231\r\n", content
        )
        self.assertIn("SUMMARY:future event\r\n", content)
        self.assertIn("TRIGGER:-P7D\r\n", content)
        self.assertIn("TRIGGER:PT0S\r\n", content)
        self.assertNotIn("-P5D", content)
        self.assertIn("ICS calendar saved:", output.getvalue())
        self.assertIn(str(ics_path), output.getvalue())

    def test_run_interactive_ics_export_uses_default_app_path(self):
        config_path = self.tmp_path / "events.json"
        config_path.write_text(
            json.dumps(
                {
                    "events": [
                        {
                            "kind": "target",
                            "target_date": "2026-06-20",
                            "title": "future event",
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        app_dir = self.tmp_path / "app"
        app_dir.mkdir()
        history_dir = self.tmp_path / "reports"
        output = io.StringIO()

        with patch.object(
            cli, "default_app_dir", return_value=app_dir
        ), patch(
            "builtins.input", side_effect=["F", "Y", "", ""]
        ):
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
        ics_path = app_dir / "ics" / "calendar.ics"
        self.assertTrue(ics_path.is_file())
        content = ics_path.read_bytes().decode("utf-8")
        self.assertIn("SUMMARY:future event\r\n", content)
        self.assertIn("ICS calendar saved:", output.getvalue())
        self.assertIn(str(ics_path), output.getvalue())


if __name__ == "__main__":
    unittest.main()
