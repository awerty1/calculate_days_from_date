import contextlib
import io
import json
import os
import re
import tempfile
import textwrap
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from colorama import Fore, Style

from calcdays import config_loader
from calcdays import domain
from calcdays import logging_config
from calcdays import main as main_module


YELLOW = Fore.YELLOW
RED = Fore.RED
GREEN = Fore.GREEN
BLUE = Fore.BLUE
RESET = Fore.RESET
RESET_ALL = Style.RESET_ALL
STYLED_HASH = Style.BRIGHT + Fore.WHITE + "#"
REMINDER = "Don't forget to pay, otherwise you'll become poorer"


# Expected output is built explicitly here rather than by calling MessageFormatter.
# These helpers are an independent characterization baseline for the refactoring:
# if production formatting changes, the assertion fails instead of silently matching.
def warning_text():
    return (
        f"{YELLOW}\n"
        "============================================================================\n"
        " CalcDays quick start:\n"
        "  M - enter events manually (no config file needed).\n"
        "  F - load events from date_calculation.json (or legacy\n"
        "      date_calculation.py) in the program/current folder; or pass\n"
        "      --config PATH, e.g. --config date_calculation_example.json.\n"
        " IMPORTANT: Manual input data is NOT saved to the source file automatically!\n"
        " You can optionally save it to a JSON config after manual input.\n"
        "============================================================================\n"
        f"{RESET_ALL}"
    )


def notice_text():
    return (
        f"{YELLOW}\n"
        "------------------------------------------------\n"
        " Notice: Manual input mode selected.\n"
        " Results will only be written to the report file.\n"
        " After input you can save events to a JSON config.\n"
        " Use file mode (F) to load that config next time.\n"
        "------------------------------------------------\n"
        f"{RESET_ALL}"
    )


BLOCK_WIDTH = 80


def hash_parts(title):
    hash_count = BLOCK_WIDTH - len(title) - 2
    left = hash_count // 2
    right = hash_count - left
    return left, right


def console_hash_top(title):
    left, right = hash_parts(title)
    return (
        STYLED_HASH * left + RESET_ALL,
        STYLED_HASH * right + RESET_ALL,
    )


def console_hash_bottom():
    return STYLED_HASH * BLOCK_WIDTH + RESET_ALL


def file_hash_top(title):
    left, right = hash_parts(title)
    return "#" * left, "#" * right


def file_hash_bottom():
    return "#" * BLOCK_WIDTH


def _description_lines(text):
    if not text or not text.strip():
        return []
    available = BLOCK_WIDTH - len("Description: ")
    lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            if lines and lines[-1] != "":
                lines.append("")
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", line):
            sentence = sentence.strip()
            if sentence:
                lines.extend(
                    textwrap.wrap(
                        sentence,
                        width=available,
                        break_long_words=False,
                        break_on_hyphens=False,
                    )
                )
    while lines and lines[-1] == "":
        lines.pop()
    return lines


def console_description(text):
    lines = _description_lines(text)
    if not lines:
        return f"{YELLOW}Description: NONE{RESET}"
    result = f"{YELLOW}Description: {RESET}{lines[0]}"
    indent = " " * len("Description: ")
    for line in lines[1:]:
        result += f"\n{indent}{line}" if line else "\n"
    return result


def file_description(text):
    lines = _description_lines(text)
    if not lines:
        return "Description: NONE"
    result = f"Description: {lines[0]}"
    indent = " " * len("Description: ")
    for line in lines[1:]:
        result += f"\n{indent}{line}" if line else "\n"
    return result


def console_details(num_day, start_date, target_date, days_passed):
    return (
        f"You selected {RED}{num_day}{RESET} days from the date "
        f"{GREEN}{start_date}{RESET}\n"
        f"Next payment date {RED}{target_date}{RESET}, "
        f"{RED}{days_passed}{RESET} days have passed!"
    )


def soon_console(target_date, days_left):
    return (
        f"Until the date {RED}{target_date}{RESET} left "
        f"{RED}{days_left}{RESET} days!!!"
    )


def soon_file(target_date, days_left):
    return f"Until the date {target_date} left {days_left} days!!!"


def passed_console(target_date, days_passed):
    return (
        f"After the date {RED}{target_date}{RESET} has passed "
        f"{RED}{days_passed}{RESET} days!!!"
    )


def passed_file(target_date, days_passed):
    return f"After the date {target_date} has passed {days_passed} days!!!"


def event_label(title, index=None, total=None):
    if index is None or total is None or total <= 1:
        return title
    return f"[{index}/{total}] {title}"


def console_event_label(title, index=None, total=None):
    if index is None or total is None or total <= 1:
        return title
    return f"{YELLOW}[{index}/{total}]{RESET} {title}"


def expected_console_event(
    title,
    description,
    num_day,
    start_date,
    target_date,
    days_passed,
    status_console,
    index=None,
    total=None,
):
    plain_label = event_label(title, index, total)
    left, right = console_hash_top(plain_label)
    bottom = console_hash_bottom()
    label = console_event_label(title, index, total)
    return (
        f"\n{left} {label} {right}\n"
        f"{console_description(description)}\n"
        f"{console_details(num_day, start_date, target_date, days_passed)}\n"
        f"{status_console}\n"
        f"{REMINDER}\n"
        f"{bottom}\n\n"
    )


def expected_file_event(
    title,
    description,
    num_day,
    start_date,
    target_date,
    days_passed,
    status_file,
    index=None,
    total=None,
):
    label = event_label(title, index, total)
    left, right = file_hash_top(label)
    bottom = file_hash_bottom()
    return (
        f"\n{left} {label} {right}\n"
        f"{file_description(description)}\n"
        f"You selected {num_day} days from the date {start_date}\n"
        f"Next payment date {target_date}, {days_passed} days have passed!\n"
        f"{status_file}\n"
        f"{REMINDER}\n"
        f"{bottom}\n"
    )


def expected_console_target_event(
    title,
    description,
    target_date,
    status_console,
    index=None,
    total=None,
):
    plain_label = event_label(title, index, total)
    left, right = console_hash_top(plain_label)
    bottom = console_hash_bottom()
    label = console_event_label(title, index, total)
    return (
        f"\n{left} {label} {right}\n"
        f"{console_description(description)}\n"
        f"Target date {RED}{target_date}{RESET}\n"
        f"{status_console}\n"
        f"{REMINDER}\n"
        f"{bottom}\n\n"
    )


def expected_file_target_event(
    title,
    description,
    target_date,
    status_file,
    index=None,
    total=None,
):
    label = event_label(title, index, total)
    left, right = file_hash_top(label)
    bottom = file_hash_bottom()
    return (
        f"\n{left} {label} {right}\n"
        f"{file_description(description)}\n"
        f"Target date {target_date}\n"
        f"{status_file}\n"
        f"{REMINDER}\n"
        f"{bottom}\n"
    )


class TestMainFlowCharacterization(unittest.TestCase):
    def setUp(self):
        self._old_cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        os.chdir(self._tmp.name)
        self._log_dir = os.path.join(self._tmp.name, "logs")
        self._log_dir_patch = patch(
            "calcdays.logging_config.default_log_dir", return_value=self._log_dir
        )
        self._log_dir_patch.start()

    def tearDown(self):
        logging_config.close_logging()
        self._log_dir_patch.stop()
        os.chdir(self._old_cwd)
        self._tmp.cleanup()

    def _write_config(self, **values):
        path = os.path.join(self._tmp.name, "test_config.py")
        content = "".join(f"{name} = {value!r}\n" for name, value in values.items())
        with open(path, "w", encoding="utf-8") as config_file:
            config_file.write(content)
        return path

    def _write_json_config(self, events, name="events.json"):
        path = os.path.join(self._tmp.name, name)
        with open(path, "w", encoding="utf-8") as config_file:
            json.dump({"events": events}, config_file, ensure_ascii=False)
        return path

    def _run_main(self, inputs, today=date(2026, 6, 15), config_path=None):
        stdout, _ = self._run_main_result(
            inputs, today=today, config_path=config_path
        )
        return stdout

    def _history_dir(self):
        return os.path.join(self._tmp.name, "Dates_from_history")

    def _run_main_result(
        self, inputs, today=date(2026, 6, 15), config_path=None
    ):
        # main() is called directly, so the final "Press Enter" input from
        # the __main__ block must not run. Any extra input() call fails the test.
        # Passing today keeps dates deterministic without touching date.today().
        # The extra "N" declines the interactive .ics export prompt; an unused
        # trailing item is harmless for tests that never reach that prompt.
        iterator = iter([*inputs, "N"])

        def fake_input(prompt=""):
            try:
                return next(iterator)
            except StopIteration:
                raise AssertionError(f"Unexpected input() call with prompt: {prompt!r}")

        output = io.StringIO()
        with patch("builtins.input", side_effect=fake_input):
            with contextlib.redirect_stdout(output):
                result = main_module.main(
                    today=today,
                    config_path=config_path,
                    history_dir=self._history_dir(),
                )
        return output.getvalue(), result

    def _run_cli_result(
        self, inputs, today=date(2026, 6, 15), config_path=None
    ):
        iterator = iter(inputs)
        prompts = []

        def fake_input(prompt=""):
            prompts.append(prompt)
            try:
                return next(iterator)
            except StopIteration:
                raise AssertionError(f"Unexpected input() call with prompt: {prompt!r}")

        output = io.StringIO()
        with patch("builtins.input", side_effect=fake_input):
            with contextlib.redirect_stdout(output):
                exit_code = main_module.run_cli(
                    today=today,
                    config_path=config_path,
                    history_dir=self._history_dir(),
                )
        return output.getvalue(), exit_code, prompts

    def _report_path(self):
        return os.path.join(
            os.getcwd(),
            "Dates_from_history",
            "2026-06-15",
            "output_2026-06-15.txt",
        )

    def _log_path(self, report_date=date(2026, 6, 15)):
        return os.path.join(
            self._log_dir, f"calc_days_{report_date.isoformat()}.log"
        )

    def _read_log(self, report_date=date(2026, 6, 15)):
        with open(self._log_path(report_date), encoding="utf-8") as log_file:
            return log_file.read()

    def test_manual_mode_console_and_file_report(self):
        # Four events cover SOON with 0 and 5 days left, LONG (>5),
        # PASSED (<0), and a multi-sentence description.
        events = [
            {
                "title": "today payment",
                "description": "First sentence. Second sentence.",
                "start": "2026-06-10",
                "num": 5,
                "target": "2026-06-15",
                "passed": 5,
                "status_console": soon_console("2026-06-15", 0),
                "status_file": soon_file("2026-06-15", 0),
            },
            {
                "title": "soon payment",
                "description": "Soon desc",
                "start": "2026-06-05",
                "num": 15,
                "target": "2026-06-20",
                "passed": 10,
                "status_console": soon_console("2026-06-20", 5),
                "status_file": soon_file("2026-06-20", 5),
            },
            {
                "title": "long payment",
                "description": "Long desc",
                "start": "2026-05-01",
                "num": 100,
                "target": "2026-08-09",
                "passed": 45,
                "status_console": "More than 5 days left before the date",
                "status_file": "More than 5 days left before the date",
            },
            {
                "title": "passed payment",
                "description": "Passed desc",
                "start": "2026-06-01",
                "num": 5,
                "target": "2026-06-06",
                "passed": 14,
                "status_console": passed_console("2026-06-06", 9),
                "status_file": passed_file("2026-06-06", 9),
            },
        ]

        inputs = [
            "M",
            "I",
            ", ".join(event["start"] for event in events),
            ", ".join(str(event["num"]) for event in events),
            ", ".join(event["title"] for event in events),
            ", ".join(event["description"] for event in events),
            "N",
        ]

        stdout = self._run_main(inputs)

        expected_stdout = (
            warning_text()
            + "\n"
            + notice_text()
            + "\n"
            + f"{YELLOW}Enter 'Q' at any time to quit.{RESET}\n"
        )
        expected_report = ""
        total = len(events)
        for index, event in enumerate(events, start=1):
            expected_stdout += expected_console_event(
                event["title"],
                event["description"],
                event["num"],
                event["start"],
                event["target"],
                event["passed"],
                event["status_console"],
                index=index,
                total=total,
            )
            expected_report += expected_file_event(
                event["title"],
                event["description"],
                event["num"],
                event["start"],
                event["target"],
                event["passed"],
                event["status_file"],
                index=index,
                total=total,
            )

        self.assertEqual(stdout, expected_stdout)
        report_path = self._report_path()
        self.assertTrue(os.path.isfile(report_path))
        with open(report_path, encoding="utf-8") as report_file:
            self.assertEqual(report_file.read(), expected_report)

    def test_file_mode_console_and_file_report(self):
        # Use a temporary legacy config file so tests never touch the user's
        # gitignored personal data file.
        config_path = self._write_config(
            start_dates=["2026-06-10", "2026-06-01"],
            num_days_list=[8, 5],
            titles=["alpha", "beta"],
            descriptions=["Alpha desc", "Beta desc"],
        )

        stdout = self._run_main(
            ["F"], today=date(2026, 6, 15), config_path=config_path
        )

        expected_stdout = warning_text() + "\n"
        expected_stdout += expected_console_event(
            "alpha",
            "Alpha desc",
            8,
            "2026-06-10",
            "2026-06-18",
            5,
            soon_console("2026-06-18", 3),
            index=1,
            total=2,
        )
        expected_stdout += expected_console_event(
            "beta",
            "Beta desc",
            5,
            "2026-06-01",
            "2026-06-06",
            14,
            passed_console("2026-06-06", 9),
            index=2,
            total=2,
        )

        expected_report = expected_file_event(
            "alpha",
            "Alpha desc",
            8,
            "2026-06-10",
            "2026-06-18",
            5,
            soon_file("2026-06-18", 3),
            index=1,
            total=2,
        )
        expected_report += expected_file_event(
            "beta",
            "Beta desc",
            5,
            "2026-06-01",
            "2026-06-06",
            14,
            passed_file("2026-06-06", 9),
            index=2,
            total=2,
        )

        self.assertEqual(stdout, expected_stdout)
        report_path = self._report_path()
        self.assertTrue(os.path.isfile(report_path))
        with open(report_path, encoding="utf-8") as report_file:
            self.assertEqual(report_file.read(), expected_report)

    def test_invalid_date_prints_message_without_traceback(self):
        # A bad date must be reported through MessageFormatter and end the run,
        # like the previous implementation returned None after printing an error.
        config_path = self._write_config(
            start_dates=["2026/06/10"],
            num_days_list=[8],
            titles=["alpha"],
            descriptions=["Alpha desc"],
        )
        stdout, result = self._run_main_result(["F"], config_path=config_path)

        expected_stdout = warning_text() + "\n"
        expected_stdout += (
            f"{RED}Invalid date format: {BLUE}2026/06/10{RED}.{RESET} "
            f"{RED}Please provide a date in the format "
            f"'{BLUE}YYYY-MM-DD{RED}'{RESET}\n"
        )

        self.assertEqual(stdout, expected_stdout)
        self.assertEqual(result, (1, False))
        # Validation fails before a report filename/file is created.
        self.assertFalse(os.path.exists(self._report_path()))

    def test_date_overflow_prints_message_without_traceback(self):
        config_path = self._write_config(
            start_dates=["9999-12-31"],
            num_days_list=[1],
            titles=["alpha"],
            descriptions=["Alpha desc"],
        )
        stdout, result = self._run_main_result(["F"], config_path=config_path)

        expected_stdout = warning_text() + "\n"
        expected_stdout += (
            f"{RED}The result exceeds the maximum or minimum date value "
            f"that can be represented {BLUE}9999-12-31{RESET}\n"
        )

        self.assertEqual(stdout, expected_stdout)
        self.assertEqual(result, (1, False))
        # Overflow is detected during calculation, before the report is written.
        self.assertFalse(os.path.exists(self._report_path()))

    def test_config_error_prints_message_without_traceback(self):
        config_path = self._write_config(
            start_dates=["2026-06-10"],
            num_days_list=[8],
            titles=["alpha"],
        )
        stdout, result = self._run_main_result(["F"], config_path=config_path)

        expected_stdout = warning_text() + "\n"
        expected_stdout += (
            f"{RED}Config error: Missing required config attributes: "
            f"descriptions{RESET}\n"
        )
        self.assertEqual(stdout, expected_stdout)
        self.assertEqual(result, (1, False))
        self.assertFalse(os.path.exists(self._report_path()))

    def test_config_length_mismatch_prints_message(self):
        config_path = self._write_config(
            start_dates=["2026-06-10", "2026-06-01"],
            num_days_list=[8],
            titles=["alpha"],
            descriptions=["Alpha desc"],
        )
        stdout, result = self._run_main_result(["F"], config_path=config_path)

        expected_stdout = warning_text() + "\n"
        expected_stdout += (
            f"{RED}Config error: Config lists must have equal length: "
            f"start_dates=2, num_days_list=1, titles=1, descriptions=1"
            f"{RESET}\n"
        )
        self.assertEqual(stdout, expected_stdout)
        self.assertEqual(result, (1, False))
        self.assertFalse(os.path.exists(self._report_path()))

    def test_file_write_error_prints_message_and_returns_error_code(self):
        config_path = self._write_config(
            start_dates=["2026-06-10"],
            num_days_list=[8],
            titles=["alpha"],
            descriptions=["Alpha desc"],
        )
        with patch.object(
            main_module.file_utils,
            "write_report",
            side_effect=OSError("disk full"),
        ):
            stdout, result = self._run_main_result(
                ["F"], config_path=config_path
            )

        expected_stdout = warning_text() + "\n"
        expected_stdout += f"{RED}File error: disk full{RESET}\n"
        self.assertEqual(stdout, expected_stdout)
        self.assertEqual(result, (1, False))
        self.assertFalse(os.path.exists(self._report_path()))

    def test_missing_explicit_config_prints_config_error(self):
        missing_path = os.path.join(self._tmp.name, "missing.json")
        stdout, result = self._run_main_result(
            ["F"], config_path=missing_path
        )

        self.assertIn("Config error: Config file not found:", stdout)
        self.assertEqual(result, (1, False))
        self.assertFalse(os.path.exists(self._report_path()))

    def test_missing_explicit_config_does_not_offer_template_creation(self):
        missing_path = os.path.join(self._tmp.name, "missing.json")

        stdout, exit_code, prompts = self._run_cli_result(
            ["F"], config_path=missing_path
        )

        self.assertEqual(exit_code, 1)
        self.assertEqual(len(prompts), 1)
        self.assertIn("Config error: Config file not found:", stdout)
        self.assertNotIn("example template", stdout)
        self.assertFalse(os.path.exists(missing_path))

    def test_missing_default_config_creates_template_on_confirm(self):
        app_dir = Path(self._tmp.name) / "app"
        app_dir.mkdir()

        with patch.object(
            main_module.cli, "default_app_dir", return_value=app_dir
        ):
            stdout, result = self._run_main_result(["F", "Y"])

        self.assertEqual(result, (0, True))
        config_path = app_dir / "date_calculation.json"
        self.assertTrue(config_path.is_file())
        self.assertEqual(
            len(config_loader.load_events_from_json(config_path)), 2
        )
        self.assertIn(f"Config template created: {config_path}", stdout)
        self.assertIn(
            "Edit the events in this file, then start CalcDays again and choose F.",
            stdout,
        )
        self.assertIn(
            f"Config template created: {config_path}", self._read_log()
        )
        self.assertFalse(os.path.exists(self._report_path()))

    def test_missing_default_config_declined_prints_config_error(self):
        app_dir = Path(self._tmp.name) / "app"
        app_dir.mkdir()

        with patch.object(
            main_module.cli, "default_app_dir", return_value=app_dir
        ):
            stdout, exit_code, prompts = self._run_cli_result(["F", "n"])

        self.assertEqual(exit_code, 1)
        self.assertEqual(len(prompts), 2)
        self.assertEqual(
            prompts[1],
            main_module.MessageFormatter().create_template_config_prompt(
                app_dir
            ),
        )
        self.assertFalse((app_dir / "date_calculation.json").exists())
        self.assertIn(
            f"Config file not found in {app_dir}", stdout
        )
        self.assertIn("Config error: Config file not found", stdout)
        self.assertNotIn("Config template created:", stdout)
        self.assertFalse(os.path.exists(self._report_path()))

    def test_missing_default_config_template_error_is_reported(self):
        app_dir = Path(self._tmp.name) / "app"
        app_dir.mkdir()

        with patch.object(
            main_module.cli, "default_app_dir", return_value=app_dir
        ), patch.object(
            main_module.config_loader,
            "create_template_config",
            side_effect=OSError("disk full"),
        ):
            stdout, result = self._run_main_result(["F", "Y"])

        self.assertEqual(result, (1, False))
        self.assertIn("Config template error: disk full", stdout)
        self.assertNotIn("Traceback", stdout)
        self.assertIn(
            "Config template error: disk full", self._read_log()
        )
        self.assertFalse((app_dir / "date_calculation.json").exists())

    def test_run_cli_waits_for_enter_after_template_creation(self):
        app_dir = Path(self._tmp.name) / "app"
        app_dir.mkdir()

        with patch.object(
            main_module.cli, "default_app_dir", return_value=app_dir
        ):
            stdout, exit_code, prompts = self._run_cli_result(
                ["F", "Y", ""]
            )

        self.assertEqual(exit_code, 0)
        self.assertEqual(len(prompts), 3)
        self.assertEqual(
            prompts[1],
            main_module.MessageFormatter().create_template_config_prompt(
                app_dir
            ),
        )
        self.assertEqual(
            prompts[2], main_module.MessageFormatter().exit_prompt()
        )
        self.assertTrue((app_dir / "date_calculation.json").is_file())
        self.assertIn("Config template created:", stdout)

    def test_quit_at_mode_selection(self):
        stdout = self._run_main(["Q"])

        expected_stdout = (
            warning_text() + "\n" + f"{YELLOW}Exiting program...{RESET}\n"
        )
        self.assertEqual(stdout, expected_stdout)
        self.assertFalse(os.path.exists(self._report_path()))

    def test_invalid_mode_reprompts_with_warning(self):
        stdout, result = self._run_main_result(["X", "Q"])

        expected_stdout = (
            warning_text() + "\n"
            + f"{RED}Invalid input choice(X). Please enter M, F or Q.{RESET_ALL}\n"
            + f"{YELLOW}Exiting program...{RESET}\n"
        )
        self.assertEqual(stdout, expected_stdout)
        self.assertEqual(result, (0, False))
        self.assertFalse(os.path.exists(self._report_path()))

    def test_mode_input_is_stripped_and_case_insensitive(self):
        stdout, result = self._run_main_result([" q "])

        expected_stdout = (
            warning_text() + "\n" + f"{YELLOW}Exiting program...{RESET}\n"
        )
        self.assertEqual(stdout, expected_stdout)
        self.assertEqual(result, (0, False))

    def test_invalid_mode_preserves_typed_case(self):
        stdout, _ = self._run_main_result([" gG ", "Q"])

        self.assertIn("Invalid input choice(gG).", stdout)

    def test_manual_target_mode_console_and_file_report(self):
        events = [
            {
                "title": "today target",
                "description": "First sentence. Second sentence.",
                "target": "2026-06-15",
                "status_console": soon_console("2026-06-15", 0),
                "status_file": soon_file("2026-06-15", 0),
            },
            {
                "title": "soon target",
                "description": "Soon target desc",
                "target": "2026-06-20",
                "status_console": soon_console("2026-06-20", 5),
                "status_file": soon_file("2026-06-20", 5),
            },
            {
                "title": "long target",
                "description": "",
                "target": "2027-01-15",
                "status_console": soon_console("2027-01-15", 214),
                "status_file": soon_file("2027-01-15", 214),
            },
            {
                "title": "passed target",
                "description": "Passed target desc",
                "target": "2026-06-10",
                "status_console": passed_console("2026-06-10", 5),
                "status_file": passed_file("2026-06-10", 5),
            },
        ]
        inputs = [
            "M",
            "T",
            ", ".join(event["target"] for event in events),
            ", ".join(event["title"] for event in events),
            ", ".join(event["description"] for event in events),
            "N",
        ]

        stdout = self._run_main(inputs)

        expected_stdout = (
            warning_text()
            + "\n"
            + notice_text()
            + "\n"
            + f"{YELLOW}Enter 'Q' at any time to quit.{RESET}\n"
        )
        expected_report = ""
        total = len(events)
        for index, event in enumerate(events, start=1):
            expected_stdout += expected_console_target_event(
                event["title"],
                event["description"],
                event["target"],
                event["status_console"],
                index=index,
                total=total,
            )
            expected_report += expected_file_target_event(
                event["title"],
                event["description"],
                event["target"],
                event["status_file"],
                index=index,
                total=total,
            )

        self.assertEqual(stdout, expected_stdout)
        report_path = self._report_path()
        self.assertTrue(os.path.isfile(report_path))
        with open(report_path, encoding="utf-8") as report_file:
            self.assertEqual(report_file.read(), expected_report)

    @staticmethod
    def _manual_target_inputs(title, description, *save_answers):
        return ["M", "T", "2026-06-20", title, description, *save_answers]

    def _write_existing_json_config(self):
        config_path = Path(self._tmp.name) / "existing.json"
        config_path.write_text(
            json.dumps(
                {
                    "events": [
                        {
                            "kind": "target",
                            "target_date": "2026-06-18",
                            "title": "existing",
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        return config_path

    def test_manual_mode_save_to_default_json_config(self):
        app_dir = Path(self._tmp.name)
        with patch.object(
            main_module.cli, "default_app_dir", return_value=app_dir
        ):
            stdout, result = self._run_main_result(
                self._manual_target_inputs(
                    "saved target", "Saved desc", "Y", ""
                )
            )

        self.assertEqual(result, (0, True))
        config_path = app_dir / "date_calculation.json"
        self.assertTrue(config_path.is_file())
        self.assertEqual(
            config_loader.load_events_from_json(config_path),
            [
                domain.Event.target(
                    "saved target", "Saved desc", date(2026, 6, 20)
                )
            ],
        )
        self.assertIn("Events saved to JSON config:", stdout)
        self.assertIn(str(config_path), stdout)
        self.assertTrue(os.path.isfile(self._report_path()))
        self.assertIn(
            f"Manual events saved to config: {config_path}",
            self._read_log(),
        )

    def test_manual_mode_skip_save_keeps_config_absent(self):
        app_dir = Path(self._tmp.name)
        with patch.object(
            main_module.cli, "default_app_dir", return_value=app_dir
        ):
            stdout, result = self._run_main_result(
                self._manual_target_inputs("skip target", "", "N")
            )

        self.assertEqual(result, (0, True))
        self.assertFalse((app_dir / "date_calculation.json").exists())
        self.assertNotIn("Events saved to JSON config:", stdout)
        self.assertTrue(os.path.isfile(self._report_path()))
        self.assertIn("Manual config save skipped", self._read_log())

    def test_manual_mode_save_appends_to_existing_config(self):
        config_path = self._write_existing_json_config()

        stdout, result = self._run_main_result(
            self._manual_target_inputs(
                "new target", "New desc", "Y", "existing.json", "A"
            )
        )

        self.assertEqual(result, (0, True))
        self.assertEqual(
            config_loader.load_events_from_json(config_path),
            [
                domain.Event.target("existing", "", date(2026, 6, 18)),
                domain.Event.target(
                    "new target", "New desc", date(2026, 6, 20)
                ),
            ],
        )
        self.assertIn("Events saved to JSON config:", stdout)

    def test_manual_mode_save_adds_json_extension_to_custom_path(self):
        _, result = self._run_main_result(
            self._manual_target_inputs(
                "new target", "New desc", "Y", "gdgfgdf"
            )
        )

        self.assertEqual(result, (0, True))
        config_path = Path(self._tmp.name) / "gdgfgdf.json"
        self.assertTrue(config_path.is_file())
        self.assertFalse((Path(self._tmp.name) / "gdgfgdf").exists())
        self.assertEqual(
            config_loader.load_events_from_file(config_path),
            [
                domain.Event.target(
                    "new target", "New desc", date(2026, 6, 20)
                )
            ],
        )

    def test_manual_mode_save_overwrites_existing_config(self):
        config_path = self._write_existing_json_config()

        _, result = self._run_main_result(
            self._manual_target_inputs(
                "new target", "New desc", "Y", "existing.json", "O"
            )
        )

        self.assertEqual(result, (0, True))
        self.assertEqual(
            config_loader.load_events_from_json(config_path),
            [
                domain.Event.target(
                    "new target", "New desc", date(2026, 6, 20)
                )
            ],
        )

    def test_manual_mode_save_cancel_at_existing_config_keeps_it(self):
        config_path = self._write_existing_json_config()
        original = config_path.read_text(encoding="utf-8")

        _, result = self._run_main_result(
            self._manual_target_inputs(
                "new target", "New desc", "Y", "existing.json", "Q"
            )
        )

        self.assertEqual(result, (0, True))
        self.assertEqual(config_path.read_text(encoding="utf-8"), original)
        self.assertTrue(os.path.isfile(self._report_path()))
        self.assertIn("Manual config save cancelled:", self._read_log())

    def test_manual_mode_save_error_still_generates_report(self):
        config_path = Path(self._tmp.name) / "existing.json"
        config_path.write_text("{broken", encoding="utf-8")

        stdout, result = self._run_main_result(
            self._manual_target_inputs(
                "new target", "New desc", "Y", "existing.json", "A"
            )
        )

        self.assertEqual(result, (1, True))
        self.assertIn(f"{RED}Config save error:", stdout)
        self.assertEqual(config_path.read_text(encoding="utf-8"), "{broken")
        self.assertTrue(os.path.isfile(self._report_path()))
        self.assertIn("Config save error:", self._read_log())

    def test_file_mode_mixed_interval_and_target_events(self):
        config_path = self._write_config(
            start_dates=["2026-06-10"],
            num_days_list=[8],
            titles=["alpha"],
            descriptions=["Alpha desc"],
            target_events=[
                {
                    "target_date": "2026-06-20",
                    "title": "beta",
                    "description": "Beta desc",
                },
                {
                    "target_date": "2027-01-15",
                    "title": "gamma",
                },
            ],
        )

        stdout = self._run_main(["F"], config_path=config_path)

        expected_stdout = warning_text() + "\n"
        expected_stdout += expected_console_event(
            "alpha",
            "Alpha desc",
            8,
            "2026-06-10",
            "2026-06-18",
            5,
            soon_console("2026-06-18", 3),
            index=1,
            total=3,
        )
        expected_stdout += expected_console_target_event(
            "beta",
            "Beta desc",
            "2026-06-20",
            soon_console("2026-06-20", 5),
            index=2,
            total=3,
        )
        expected_stdout += expected_console_target_event(
            "gamma",
            "",
            "2027-01-15",
            soon_console("2027-01-15", 214),
            index=3,
            total=3,
        )

        expected_report = expected_file_event(
            "alpha",
            "Alpha desc",
            8,
            "2026-06-10",
            "2026-06-18",
            5,
            soon_file("2026-06-18", 3),
            index=1,
            total=3,
        )
        expected_report += expected_file_target_event(
            "beta",
            "Beta desc",
            "2026-06-20",
            soon_file("2026-06-20", 5),
            index=2,
            total=3,
        )
        expected_report += expected_file_target_event(
            "gamma",
            "",
            "2027-01-15",
            soon_file("2027-01-15", 214),
            index=3,
            total=3,
        )

        self.assertEqual(stdout, expected_stdout)
        report_path = self._report_path()
        self.assertTrue(os.path.isfile(report_path))
        with open(report_path, encoding="utf-8") as report_file:
            self.assertEqual(report_file.read(), expected_report)

    def test_file_mode_json_config_console_and_file_report(self):
        config_path = os.path.join(self._tmp.name, "events.json")
        with open(config_path, "w", encoding="utf-8") as config_file:
            config_file.write(
                '{"events": ['
                '{"kind": "interval", "start_date": "2026-06-10", '
                '"num_days": 8, "title": "alpha", "description": "Alpha desc"}, '
                '{"kind": "target", "target_date": "2026-06-20", '
                '"title": "beta"}'
                "]}"
            )

        stdout = self._run_main(["F"], config_path=config_path)

        expected_stdout = warning_text() + "\n"
        expected_stdout += expected_console_event(
            "alpha",
            "Alpha desc",
            8,
            "2026-06-10",
            "2026-06-18",
            5,
            soon_console("2026-06-18", 3),
            index=1,
            total=2,
        )
        expected_stdout += expected_console_target_event(
            "beta",
            "",
            "2026-06-20",
            soon_console("2026-06-20", 5),
            index=2,
            total=2,
        )
        expected_report = expected_file_event(
            "alpha",
            "Alpha desc",
            8,
            "2026-06-10",
            "2026-06-18",
            5,
            soon_file("2026-06-18", 3),
            index=1,
            total=2,
        )
        expected_report += expected_file_target_event(
            "beta",
            "",
            "2026-06-20",
            soon_file("2026-06-20", 5),
            index=2,
            total=2,
        )

        self.assertEqual(stdout, expected_stdout)
        report_path = self._report_path()
        self.assertTrue(os.path.isfile(report_path))
        with open(report_path, encoding="utf-8") as report_file:
            self.assertEqual(report_file.read(), expected_report)

    def test_default_config_and_history_dir_use_app_dir(self):
        config_path = self._write_config(
            start_dates=["2026-06-10"],
            num_days_list=[8],
            titles=["alpha"],
            descriptions=["Alpha desc"],
        )
        # _write_config uses test_config.py; expose it under the default name.
        default_config = os.path.join(self._tmp.name, "date_calculation.py")
        os.replace(config_path, default_config)

        output = io.StringIO()
        with patch.object(
            main_module.cli, "default_app_dir", return_value=self._path(self._tmp.name)
        ), patch("builtins.input", side_effect=["F", "N"]):
            with contextlib.redirect_stdout(output):
                result = main_module.main(today=date(2026, 6, 15))

        self.assertEqual(result, (0, True))
        self.assertTrue(os.path.isfile(self._report_path()))

    @staticmethod
    def _path(value):
        from pathlib import Path

        return Path(value)

    def test_manual_mode_invalid_event_kind_reprompts(self):
        stdout = self._run_main(["M", "X", "Q"])

        expected_stdout = (
            warning_text() + "\n"
            + notice_text() + "\n"
            + f"{YELLOW}Enter 'Q' at any time to quit.{RESET}\n"
            + f"{RED}Invalid choice: {BLUE}X{RESET}"
            + f"{RED}. Please enter I, T or Q.{RESET}\n"
            + f"{YELLOW}Exiting program...{RESET}\n"
        )
        self.assertEqual(stdout, expected_stdout)
        self.assertFalse(os.path.exists(self._report_path()))

    def test_manual_mode_quit_at_first_prompt(self):
        stdout = self._run_main(["M", "Q"])

        expected_stdout = (
            warning_text() + "\n"
            + notice_text() + "\n"
            + f"{YELLOW}Enter 'Q' at any time to quit.{RESET}\n"
            + f"{YELLOW}Exiting program...{RESET}\n"
        )
        self.assertEqual(stdout, expected_stdout)
        self.assertFalse(os.path.exists(self._report_path()))

    def test_keyboard_interrupt_prints_message_without_traceback(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=KeyboardInterrupt):
            with contextlib.redirect_stdout(output):
                result = main_module.main(today=date(2026, 6, 15))

        expected_stdout = (
            warning_text() + "\n"
            + f"{YELLOW}Input interrupted. Exiting program...{RESET}\n"
        )
        self.assertEqual(output.getvalue(), expected_stdout)
        self.assertEqual(result, (1, False))

    def test_eof_error_during_manual_input_prints_message(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=["M", "I", EOFError("eof")]):
            with contextlib.redirect_stdout(output):
                result = main_module.main(today=date(2026, 6, 15))

        expected_stdout = (
            warning_text() + "\n"
            + notice_text() + "\n"
            + f"{YELLOW}Enter 'Q' at any time to quit.{RESET}\n"
            + f"{YELLOW}Input interrupted. Exiting program...{RESET}\n"
        )
        self.assertEqual(output.getvalue(), expected_stdout)
        self.assertEqual(result, (1, False))
        self.assertFalse(os.path.exists(self._report_path()))

    def test_run_cli_does_not_wait_for_enter_after_q(self):
        stdout, exit_code, prompts = self._run_cli_result(["Q"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(len(prompts), 1)
        self.assertEqual(
            stdout,
            warning_text() + "\n" + f"{YELLOW}Exiting program...{RESET}\n",
        )

    def test_run_cli_waits_for_enter_after_successful_report(self):
        config_path = self._write_config(
            start_dates=["2026-06-10"],
            num_days_list=[8],
            titles=["alpha"],
            descriptions=["Alpha desc"],
        )

        stdout, exit_code, prompts = self._run_cli_result(
            ["F", "N", ""], config_path=config_path
        )

        self.assertEqual(exit_code, 0)
        self.assertEqual(len(prompts), 3)
        self.assertEqual(
            prompts[1], main_module.MessageFormatter().export_ics_prompt()
        )
        self.assertEqual(
            prompts[2], main_module.MessageFormatter().exit_prompt()
        )
        self.assertIn("alpha", stdout)
        self.assertTrue(os.path.isfile(self._report_path()))

    def test_run_cli_does_not_wait_for_enter_after_config_error(self):
        config_path = self._write_config(
            start_dates=["2026-06-10"],
            num_days_list=[8],
            titles=["alpha"],
        )

        stdout, exit_code, prompts = self._run_cli_result(
            ["F"], config_path=config_path
        )

        self.assertEqual(exit_code, 1)
        self.assertEqual(len(prompts), 1)
        self.assertIn("Config error:", stdout)
        self.assertFalse(os.path.exists(self._report_path()))

    def test_run_cli_invalid_mode_warns_once_then_exits(self):
        stdout, exit_code, prompts = self._run_cli_result(["bad", " q "])

        self.assertEqual(exit_code, 0)
        self.assertEqual(len(prompts), 2)
        expected_stdout = (
            warning_text() + "\n"
            + f"{RED}Invalid input choice(bad). Please enter M, F or Q.{RESET_ALL}\n"
            + f"{YELLOW}Exiting program...{RESET}\n"
        )
        self.assertEqual(stdout, expected_stdout)
        self.assertEqual(stdout.count("IMPORTANT: Manual input data"), 1)

    def test_logging_records_successful_file_mode_run(self):
        config_path = self._write_config(
            start_dates=["2026-06-10"],
            num_days_list=[8],
            titles=["alpha"],
            descriptions=["Alpha desc"],
        )

        self._run_main(["F"], config_path=config_path)

        log_text = self._read_log()
        self.assertIn("Application start: calculation date 2026-06-15", log_text)
        self.assertIn("Mode selected: F", log_text)
        self.assertIn(f"Config file: {config_path}", log_text)
        self.assertIn("Events collected: 1", log_text)
        self.assertIn("Report saved: ", log_text)
        self.assertIn("output_2026-06-15.txt", log_text)
        self.assertIn("Completed: report generated", log_text)

    def test_logging_records_quit_at_mode_selection(self):
        _, result = self._run_main_result(["Q"])

        self.assertEqual(result, (0, False))
        log_text = self._read_log()
        self.assertIn("Mode selected: Q", log_text)
        self.assertIn("Exit: user chose Q at mode selection", log_text)

    def test_logging_records_quit_during_manual_input(self):
        _, result = self._run_main_result(["M", "Q"])

        self.assertEqual(result, (0, False))
        log_text = self._read_log()
        self.assertIn("Mode selected: M", log_text)
        self.assertIn("Exit: user chose Q during input", log_text)

    def test_logging_records_config_error(self):
        missing_path = os.path.join(self._tmp.name, "missing.json")

        _, result = self._run_main_result(["F"], config_path=missing_path)

        self.assertEqual(result, (1, False))
        log_text = self._read_log()
        self.assertIn("Config error:", log_text)
        self.assertIn("missing.json", log_text)

    def test_logging_records_interrupted_input(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=KeyboardInterrupt):
            with contextlib.redirect_stdout(output):
                result = main_module.main(
                    today=date(2026, 6, 15), history_dir=self._history_dir()
                )

        self.assertEqual(result, (1, False))
        log_text = self._read_log()
        self.assertIn("Input interrupted: KeyboardInterrupt", log_text)

    def test_ics_export_with_repeating_and_passed_events(self):
        config_path = self._write_json_config(
            [
                {
                    "kind": "target",
                    "target_date": "2026-06-10",
                    "title": "passed one-time",
                },
                {
                    "kind": "target",
                    "target_date": "2026-01-31",
                    "title": "monthly rent",
                    "description": "Rent",
                    "repeat": "monthly",
                    "repeat_until": "2027-12-31",
                },
                {
                    "kind": "target",
                    "target_date": "2026-06-20",
                    "title": "future one-time",
                    "description": "Soon",
                },
            ]
        )
        ics_path = os.path.join(self._tmp.name, "exports", "calendar.ics")
        output = io.StringIO()

        with patch("builtins.input", side_effect=["F"]):
            with contextlib.redirect_stdout(output):
                result = main_module.main(
                    today=date(2026, 6, 15),
                    config_path=config_path,
                    history_dir=self._history_dir(),
                    ics_path=ics_path,
                )

        self.assertEqual(result, (0, True))
        self.assertTrue(os.path.isfile(self._report_path()))
        self.assertTrue(os.path.isfile(ics_path))
        with open(ics_path, encoding="utf-8", newline="") as calendar_file:
            content = calendar_file.read()
        self.assertTrue(content.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertEqual(content.count("BEGIN:VEVENT"), 2)
        self.assertNotIn("passed one-time", content)
        self.assertIn("SUMMARY:monthly rent\r\n", content)
        self.assertIn(
            "RRULE:FREQ=MONTHLY;BYMONTHDAY=-1;UNTIL=20271231\r\n", content
        )
        self.assertIn("SUMMARY:future one-time\r\n", content)
        self.assertIn("TRIGGER:-P5D\r\n", content)
        self.assertIn("TRIGGER:PT0S\r\n", content)
        self.assertIn("ICS calendar saved:", output.getvalue())
        self.assertIn(ics_path, output.getvalue())
        log_text = self._read_log()
        self.assertIn(f"ICS calendar saved: {ics_path}", log_text)

    def test_ics_export_in_manual_mode_with_custom_reminders(self):
        ics_path = os.path.join(self._tmp.name, "manual.ics")
        output = io.StringIO()
        inputs = [
            "M",
            "T",
            "2026-06-20",
            "manual event",
            "Manual desc",
            "N",
        ]

        with patch("builtins.input", side_effect=inputs):
            with contextlib.redirect_stdout(output):
                result = main_module.main(
                    today=date(2026, 6, 15),
                    history_dir=self._history_dir(),
                    ics_path=ics_path,
                    remind_days="7,1,0",
                )

        self.assertEqual(result, (0, True))
        self.assertTrue(os.path.isfile(ics_path))
        with open(ics_path, encoding="utf-8", newline="") as calendar_file:
            content = calendar_file.read()
        self.assertIn("SUMMARY:manual event\r\n", content)
        self.assertIn("DTSTART;VALUE=DATE:20260620\r\n", content)
        self.assertIn("TRIGGER:-P7D\r\n", content)
        self.assertIn("TRIGGER:-P1D\r\n", content)
        self.assertIn("TRIGGER:PT0S\r\n", content)
        self.assertNotIn("-P5D", content)

    def test_invalid_remind_days_direct_call_is_reported(self):
        output = io.StringIO()
        ics_path = os.path.join(self._tmp.name, "calendar.ics")

        with patch("builtins.input", side_effect=AssertionError("no prompt")):
            with contextlib.redirect_stdout(output):
                result = main_module.main(
                    today=date(2026, 6, 15),
                    history_dir=self._history_dir(),
                    ics_path=ics_path,
                    remind_days="bad",
                )

        self.assertEqual(result, (1, False))
        self.assertIn("Invalid --remind-days:", output.getvalue())
        self.assertNotIn("Traceback", output.getvalue())
        self.assertFalse(os.path.exists(ics_path))
        self.assertIn(
            "Invalid remind days:", self._read_log()
        )

    def test_ics_write_error_is_reported_without_traceback(self):
        config_path = self._write_json_config(
            [
                {
                    "kind": "target",
                    "target_date": "2026-06-20",
                    "title": "future one-time",
                }
            ]
        )
        ics_dir = os.path.join(self._tmp.name, "ics_is_directory")
        os.mkdir(ics_dir)
        output = io.StringIO()

        with patch("builtins.input", side_effect=["F"]):
            with contextlib.redirect_stdout(output):
                result = main_module.main(
                    today=date(2026, 6, 15),
                    config_path=config_path,
                    history_dir=self._history_dir(),
                    ics_path=ics_dir,
                )

        self.assertEqual(result, (1, False))
        stdout = output.getvalue()
        self.assertIn("future one-time", stdout)
        self.assertIn("File error:", stdout)
        self.assertNotIn("Traceback", stdout)
        self.assertTrue(os.path.isfile(self._report_path()))
        self.assertIn("File error:", self._read_log())

    def test_interactive_ics_relative_path_resolves_in_default_ics_dir(self):
        config_path = self._write_json_config(
            [
                {
                    "kind": "target",
                    "target_date": "2026-06-20",
                    "title": "future one-time",
                }
            ]
        )
        app_dir = Path(self._tmp.name) / "app"
        app_dir.mkdir()
        output = io.StringIO()

        with patch.object(
            main_module.cli, "default_app_dir", return_value=app_dir
        ), patch("builtins.input", side_effect=["F", "Y", "mycal.ics", "N"]):
            with contextlib.redirect_stdout(output):
                result = main_module.main(
                    today=date(2026, 6, 15),
                    config_path=config_path,
                    history_dir=self._history_dir(),
                )

        self.assertEqual(result, (0, True))
        ics_path = app_dir / "ics" / "mycal.ics"
        self.assertTrue(ics_path.is_file())
        self.assertFalse((app_dir / "mycal.ics").exists())
        self.assertFalse((Path(self._tmp.name) / "mycal.ics").exists())
        self.assertIn(f"ICS calendar saved: {ics_path}", output.getvalue())

    def test_interactive_ics_existing_file_cancel_keeps_old_content(self):
        config_path = self._write_json_config(
            [
                {
                    "kind": "target",
                    "target_date": "2026-06-20",
                    "title": "future one-time",
                }
            ]
        )
        app_dir = Path(self._tmp.name) / "app"
        ics_dir = app_dir / "ics"
        ics_dir.mkdir(parents=True)
        ics_path = ics_dir / "calendar.ics"
        ics_path.write_text("old calendar", encoding="utf-8")

        with patch.object(
            main_module.cli, "default_app_dir", return_value=app_dir
        ), patch("builtins.input", side_effect=["F", "Y", "", "Q", "N"]):
            with contextlib.redirect_stdout(io.StringIO()):
                result = main_module.main(
                    today=date(2026, 6, 15),
                    config_path=config_path,
                    history_dir=self._history_dir(),
                )

        self.assertEqual(result, (0, True))
        self.assertEqual(
            ics_path.read_text(encoding="utf-8"), "old calendar"
        )
        self.assertIn(
            f"ICS calendar export cancelled: {ics_path}", self._read_log()
        )

    def test_interactive_ics_existing_file_overwrite(self):
        config_path = self._write_json_config(
            [
                {
                    "kind": "target",
                    "target_date": "2026-06-20",
                    "title": "future one-time",
                }
            ]
        )
        app_dir = Path(self._tmp.name) / "app"
        ics_dir = app_dir / "ics"
        ics_dir.mkdir(parents=True)
        ics_path = ics_dir / "calendar.ics"
        ics_path.write_text("old calendar", encoding="utf-8")
        output = io.StringIO()

        with patch.object(
            main_module.cli, "default_app_dir", return_value=app_dir
        ), patch("builtins.input", side_effect=["F", "Y", "", "O", "N"]):
            with contextlib.redirect_stdout(output):
                result = main_module.main(
                    today=date(2026, 6, 15),
                    config_path=config_path,
                    history_dir=self._history_dir(),
                )

        self.assertEqual(result, (0, True))
        content = ics_path.read_bytes().decode("utf-8")
        self.assertTrue(content.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertIn("SUMMARY:future one-time\r\n", content)
        self.assertIn(
            f"ICS calendar overwritten: {ics_path}", output.getvalue()
        )
        self.assertIn(
            f"ICS calendar overwritten: {ics_path}", self._read_log()
        )

    def test_explicit_ics_existing_file_reports_overwritten(self):
        config_path = self._write_json_config(
            [
                {
                    "kind": "target",
                    "target_date": "2026-06-20",
                    "title": "future one-time",
                }
            ]
        )
        ics_path = Path(self._tmp.name) / "existing.ics"
        ics_path.write_text("old calendar", encoding="utf-8")
        output = io.StringIO()

        with patch("builtins.input", return_value="F"), contextlib.redirect_stdout(
            output
        ):
            result = main_module.main(
                today=date(2026, 6, 15),
                config_path=config_path,
                history_dir=self._history_dir(),
                ics_path=ics_path,
            )

        self.assertEqual(result, (0, True))
        self.assertTrue(
            ics_path.read_bytes().decode("utf-8").startswith(
                "BEGIN:VCALENDAR\r\n"
            )
        )
        self.assertIn(f"ICS calendar overwritten: {ics_path}", output.getvalue())
        self.assertIn(
            f"ICS calendar overwritten: {ics_path}", self._read_log()
        )


if __name__ == "__main__":
    unittest.main()
