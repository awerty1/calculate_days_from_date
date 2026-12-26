import contextlib
import io
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from calcdays import domain
from calcdays import input_utils


class TestInputStartDate(unittest.TestCase):
    def test_invalid_date_reprompts_then_returns_valid_dates(self):
        output = io.StringIO()
        with patch(
            "builtins.input",
            side_effect=["2025/01/01", "2025-01-01, 2025-01-02"],
        ):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_start_date()

        self.assertEqual(result, ["2025-01-01", "2025-01-02"])
        printed = output.getvalue()
        self.assertIn("Invalid date format: ", printed)
        self.assertIn("2025/01/01", printed)
        self.assertIn("(YYYY-MM-DD)", printed)

    def test_many_invalid_inputs_do_not_exhaust_recursion(self):
        # Old implementation called itself on every error and would raise
        # RecursionError well before 1200 attempts; the loop must not.
        attempts = ["2025/01/01"] * 1200 + ["2025-01-01"]
        with patch("builtins.input", side_effect=attempts):
            with contextlib.redirect_stdout(io.StringIO()):
                result = input_utils.input_start_date()

        self.assertEqual(result, ["2025-01-01"])

    def test_empty_input_is_rejected_and_reprompts(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=["", "2025-01-01"]):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_start_date()

        self.assertEqual(result, ["2025-01-01"])
        self.assertIn("Invalid date format", output.getvalue())

    def test_unpadded_date_is_normalized_to_iso_format(self):
        with patch("builtins.input", return_value="2025-1-1"):
            with contextlib.redirect_stdout(io.StringIO()):
                result = input_utils.input_start_date()

        self.assertEqual(result, ["2025-01-01"])


class TestInputNumDays(unittest.TestCase):
    def test_invalid_num_days_reprompts_then_returns_valid_numbers(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=["abc", "1, x", "5, 10"]):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_num_days()

        self.assertEqual(result, [5, 10])
        printed = output.getvalue()
        self.assertEqual(printed.count("Invalid input format"), 2)
        self.assertIn("invalid literal for int()", printed)

    def test_empty_input_is_rejected_and_reprompts(self):
        with patch("builtins.input", side_effect=["", "5"]):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                result = input_utils.input_num_days()

        self.assertEqual(result, [5])
        self.assertIn("Invalid input format", output.getvalue())


class TestInputTitles(unittest.TestCase):
    def test_invalid_titles_reprompts_then_returns_valid_titles(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=["", "Title 1, ", "Title 1, Title 2"]):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_titles()

        self.assertEqual(result, ["Title 1", "Title 2"])
        printed = output.getvalue()
        self.assertEqual(printed.count("Invalid input"), 2)
        self.assertIn("non-empty titles", printed)

    def test_empty_input_is_rejected_and_reprompts(self):
        with patch("builtins.input", side_effect=["", "Title 1"]):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                result = input_utils.input_titles()

        self.assertEqual(result, ["Title 1"])
        self.assertIn("Invalid input", output.getvalue())


class TestInputDescriptions(unittest.TestCase):
    def test_empty_descriptions_are_allowed(self):
        with patch("builtins.input", return_value="Desc 1, , Desc 3"):
            with contextlib.redirect_stdout(io.StringIO()):
                result = input_utils.input_descriptions()

        self.assertEqual(result, ["Desc 1", "", "Desc 3"])

    def test_empty_input_returns_single_empty_description(self):
        with patch("builtins.input", return_value=""):
            with contextlib.redirect_stdout(io.StringIO()):
                result = input_utils.input_descriptions()

        self.assertEqual(result, [""])


class TestQuitVariants(unittest.TestCase):
    def test_quit_with_whitespace_and_lowercase_returns_none(self):
        functions = [
            input_utils.input_start_date,
            input_utils.input_num_days,
            input_utils.input_titles,
            input_utils.input_descriptions,
        ]
        for function in functions:
            for answer in ("q", " q ", "  Q  "):
                with self.subTest(function=function.__name__, answer=answer):
                    with patch("builtins.input", return_value=answer):
                        with contextlib.redirect_stdout(io.StringIO()):
                            self.assertIsNone(function())


class TestInputManual(unittest.TestCase):
    def test_returns_events_from_entered_lists(self):
        with patch("builtins.input", return_value="I"), patch(
            "calcdays.input_utils.input_start_date",
            return_value=["2025-01-01", "2025-02-01"],
        ), patch(
            "calcdays.input_utils.input_num_days", return_value=[5, 10]
        ), patch(
            "calcdays.input_utils.input_titles", return_value=["Title 1", "Title 2"]
        ), patch(
            "calcdays.input_utils.input_descriptions", return_value=["Desc 1", "Desc 2"]
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                result = input_utils.input_manual()

        self.assertEqual(
            result,
            [
                domain.Event.interval("Title 1", "Desc 1", date(2025, 1, 1), 5),
                domain.Event.interval("Title 2", "Desc 2", date(2025, 2, 1), 10),
            ],
        )

    def test_returns_target_events_from_entered_lists(self):
        with patch("builtins.input", return_value="T"), patch(
            "calcdays.input_utils.input_target_dates",
            return_value=["2027-01-15", "2026-12-31"],
        ), patch(
            "calcdays.input_utils.input_titles", return_value=["Meter", "Card"]
        ), patch(
            "calcdays.input_utils.input_descriptions",
            return_value=["Meter check", "Card expires"],
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                result = input_utils.input_manual()

        self.assertEqual(
            result,
            [
                domain.Event.target("Meter", "Meter check", date(2027, 1, 15)),
                domain.Event.target("Card", "Card expires", date(2026, 12, 31)),
            ],
        )

    def test_returns_none_when_quitting_on_any_prompt(self):
        steps = ["start_date", "num_days", "titles", "descriptions"]
        for quit_step in steps:
            with self.subTest(quit_step=quit_step):
                with patch("builtins.input", return_value="I"), patch(
                    "calcdays.input_utils.input_start_date",
                    return_value=None if quit_step == "start_date" else ["2025-01-01"],
                ), patch(
                    "calcdays.input_utils.input_num_days",
                    return_value=None if quit_step == "num_days" else [5],
                ), patch(
                    "calcdays.input_utils.input_titles",
                    return_value=None if quit_step == "titles" else ["Title 1"],
                ), patch(
                    "calcdays.input_utils.input_descriptions",
                    return_value=None if quit_step == "descriptions" else ["Desc 1"],
                ):
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertIsNone(input_utils.input_manual())

    def test_returns_none_when_quitting_on_any_target_prompt(self):
        steps = ["target_dates", "titles", "descriptions"]
        for quit_step in steps:
            with self.subTest(quit_step=quit_step):
                with patch("builtins.input", return_value="T"), patch(
                    "calcdays.input_utils.input_target_dates",
                    return_value=None if quit_step == "target_dates" else ["2027-01-15"],
                ), patch(
                    "calcdays.input_utils.input_titles",
                    return_value=None if quit_step == "titles" else ["Meter"],
                ), patch(
                    "calcdays.input_utils.input_descriptions",
                    return_value=None if quit_step == "descriptions" else ["Meter check"],
                ):
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertIsNone(input_utils.input_manual())

    def test_manual_quit_with_real_input_prints_hint(self):
        output = io.StringIO()
        with patch("builtins.input", return_value=" q "):
            with contextlib.redirect_stdout(output):
                self.assertIsNone(input_utils.input_manual())

        printed = output.getvalue()
        self.assertIn("Enter 'Q' at any time to quit.", printed)

    def test_invalid_kind_reprompts_then_accepts_choice(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=["xY", "i"]), patch(
            "calcdays.input_utils.input_start_date", return_value=["2025-01-01"]
        ), patch("calcdays.input_utils.input_num_days", return_value=[5]), patch(
            "calcdays.input_utils.input_titles", return_value=["Title 1"]
        ), patch("calcdays.input_utils.input_descriptions", return_value=["Desc 1"]):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_manual()

        self.assertEqual(
            result,
            [domain.Event.interval("Title 1", "Desc 1", date(2025, 1, 1), 5)],
        )
        self.assertIn("Invalid choice:", output.getvalue())
        self.assertIn("xY", output.getvalue())
        self.assertNotIn("XY", output.getvalue())
        self.assertIn("Please enter I, T or Q.", output.getvalue())

    def test_manual_quit_at_kind_prompt(self):
        output = io.StringIO()
        with patch("builtins.input", return_value="Q"):
            with contextlib.redirect_stdout(output):
                self.assertIsNone(input_utils.input_manual())
        self.assertIn("Enter 'Q' at any time to quit.", output.getvalue())

    def test_length_mismatch_reprompts_full_cycle_then_returns_events(self):
        # First pass: two dates but one value in every other list -> mismatch.
        # The loop then repeats all four prompts and returns a single event.
        output = io.StringIO()
        with patch("builtins.input", return_value="I"), patch(
            "calcdays.input_utils.input_start_date",
            side_effect=[["2025-01-01", "2025-01-02"], ["2025-01-01"]],
        ), patch(
            "calcdays.input_utils.input_num_days",
            side_effect=[[5], [5]],
        ), patch(
            "calcdays.input_utils.input_titles",
            side_effect=[["Title 1"], ["Title 1"]],
        ), patch(
            "calcdays.input_utils.input_descriptions",
            side_effect=[["Desc 1"], ["Desc 1"]],
        ):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_manual()

        self.assertEqual(
            result,
            [domain.Event.interval("Title 1", "Desc 1", date(2025, 1, 1), 5)],
        )
        printed = output.getvalue()
        self.assertIn("Number of elements in each list must be equal.", printed)
        self.assertIn("start_dates:", printed)
        self.assertIn("2", printed)
        self.assertEqual(
            printed.count("Enter 'Q' at any time to quit."),
            2,
        )

    def test_target_length_mismatch_reprompts_then_returns_events(self):
        output = io.StringIO()
        with patch("builtins.input", return_value="T"), patch(
            "calcdays.input_utils.input_target_dates",
            side_effect=[["2027-01-15", "2026-12-31"], ["2027-01-15"]],
        ), patch(
            "calcdays.input_utils.input_titles",
            side_effect=[["Meter"], ["Meter"]],
        ), patch(
            "calcdays.input_utils.input_descriptions",
            side_effect=[["Meter check"], ["Meter check"]],
        ):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_manual()

        self.assertEqual(
            result,
            [domain.Event.target("Meter", "Meter check", date(2027, 1, 15))],
        )
        printed = output.getvalue()
        self.assertIn("length of target_dates:", printed)
        self.assertIn("Number of elements in each list must be equal.", printed)
        self.assertEqual(
            printed.count("Enter 'Q' at any time to quit."),
            2,
        )


class TestInputTargetDates(unittest.TestCase):
    def test_valid_target_dates_are_normalized(self):
        with patch("builtins.input", return_value="2027-1-5, 2026-12-31"):
            with contextlib.redirect_stdout(io.StringIO()):
                result = input_utils.input_target_dates()

        self.assertEqual(result, ["2027-01-05", "2026-12-31"])

    def test_invalid_target_date_reprompts(self):
        output = io.StringIO()
        with patch(
            "builtins.input", side_effect=["2027/01/15", "2027-01-15"]
        ):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_target_dates()

        self.assertEqual(result, ["2027-01-15"])
        self.assertIn("Invalid date format: ", output.getvalue())
        self.assertIn("2027/01/15", output.getvalue())

    def test_quit_returns_none(self):
        with patch("builtins.input", return_value=" Q "):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertIsNone(input_utils.input_target_dates())


class TestManualConfigSavePrompts(unittest.TestCase):
    def test_save_choice_accepts_y_n_and_empty_defaults_to_n(self):
        with patch("builtins.input", side_effect=["y"]):
            self.assertEqual(input_utils.input_save_manual_config(), "Y")
        with patch("builtins.input", side_effect=[" N "]):
            self.assertEqual(input_utils.input_save_manual_config(), "N")
        with patch("builtins.input", side_effect=[""]):
            self.assertEqual(input_utils.input_save_manual_config(), "N")

    def test_save_choice_reprompts_invalid_preserving_case(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=["xY", "yes", " Y "]):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_save_manual_config()

        self.assertEqual(result, "Y")
        self.assertIn("Invalid input choice(xY). Please enter Y or N.", output.getvalue())
        self.assertIn("Invalid input choice(yes).", output.getvalue())

    def test_create_template_choice_accepts_y_n_and_empty_defaults_to_n(self):
        with patch("builtins.input", side_effect=["y"]):
            self.assertEqual(
                input_utils.input_create_template_config("C:/app"), "Y"
            )
        with patch("builtins.input", side_effect=[" N "]):
            self.assertEqual(
                input_utils.input_create_template_config("C:/app"), "N"
            )
        with patch("builtins.input", side_effect=[""]):
            self.assertEqual(
                input_utils.input_create_template_config("C:/app"), "N"
            )

    def test_create_template_choice_reprompts_invalid_preserving_case(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=["xY", "yes", " Y "]):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_create_template_config("C:/app")

        self.assertEqual(result, "Y")
        printed = output.getvalue()
        self.assertEqual(
            printed.count("Invalid input choice("), 2
        )
        self.assertIn("Invalid input choice(xY). Please enter Y or N.", printed)
        self.assertIn("Invalid input choice(yes).", printed)

    def test_config_path_empty_uses_default_and_q_skips(self):
        default_path = "C:/app/date_calculation.json"
        with patch("builtins.input", return_value=""):
            self.assertEqual(
                input_utils.input_config_path(default_path),
                Path(default_path),
            )
        with patch("builtins.input", return_value=" q "):
            self.assertIsNone(input_utils.input_config_path(default_path))
        with patch("builtins.input", return_value="custom.json"):
            self.assertEqual(
                input_utils.input_config_path(default_path),
                Path("custom.json"),
            )

    def test_config_path_without_suffix_gets_json_appended(self):
        default_path = "C:/app/date_calculation.json"
        with patch("builtins.input", return_value="gdgfgdf"):
            self.assertEqual(
                input_utils.input_config_path(default_path),
                Path("gdgfgdf.json"),
            )
        with patch("builtins.input", return_value="nested/custom"):
            self.assertEqual(
                input_utils.input_config_path(default_path),
                Path("nested/custom.json"),
            )

    def test_config_path_rejects_non_json_suffix_and_reprompts(self):
        default_path = "C:/app/date_calculation.json"
        output = io.StringIO()
        with patch("builtins.input", side_effect=["foo.py", "foo.txt", "ok.JSON"]):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_config_path(default_path)

        self.assertEqual(result, Path("ok.JSON"))
        printed = output.getvalue()
        self.assertEqual(
            printed.count("Config path must use the .json extension:"),
            2,
        )
        self.assertIn("foo.py", printed)
        self.assertIn("foo.txt", printed)

    def test_existing_config_action_reprompts_and_returns_choice(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=["x", "a"]):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_existing_config_action("config.json")

        self.assertEqual(result, "A")
        self.assertIn("Invalid choice:", output.getvalue())
        self.assertIn("x", output.getvalue())
        self.assertIn("Please enter A, O or Q.", output.getvalue())
        for answer, expected in (("o", "O"), (" q ", "Q")):
            with self.subTest(answer=answer), patch(
                "builtins.input", return_value=answer
            ):
                self.assertEqual(
                    input_utils.input_existing_config_action("config.json"),
                    expected,
                )


class TestIcsExportPrompts(unittest.TestCase):
    def test_export_choice_accepts_y_n_and_empty_defaults_to_n(self):
        with patch("builtins.input", side_effect=["y"]):
            self.assertEqual(input_utils.input_export_ics(), "Y")
        with patch("builtins.input", side_effect=[" N "]):
            self.assertEqual(input_utils.input_export_ics(), "N")
        with patch("builtins.input", side_effect=[""]):
            self.assertEqual(input_utils.input_export_ics(), "N")

    def test_export_choice_reprompts_invalid(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=["maybe", " Y "]):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_export_ics()

        self.assertEqual(result, "Y")
        self.assertIn("Invalid input choice(maybe).", output.getvalue())

    def test_ics_path_empty_uses_default_and_q_skips(self):
        default_path = Path("app") / "ics" / "calendar.ics"
        with patch("builtins.input", return_value=""):
            self.assertEqual(
                input_utils.input_ics_path(default_path),
                default_path,
            )
        with patch("builtins.input", return_value=" q "):
            self.assertIsNone(input_utils.input_ics_path(default_path))
        with patch("builtins.input", return_value="custom.ics"):
            self.assertEqual(
                input_utils.input_ics_path(default_path),
                default_path.parent / "custom.ics",
            )

    def test_ics_path_without_suffix_or_directory_gets_ics_filename(self):
        default_path = Path("app") / "ics" / "calendar.ics"
        default_dir = default_path.parent
        with patch("builtins.input", return_value="calendar"):
            self.assertEqual(
                input_utils.input_ics_path(default_path),
                default_dir / "calendar.ics",
            )
        with patch("builtins.input", return_value="reports/"):
            self.assertEqual(
                input_utils.input_ics_path(default_path),
                default_dir / "reports" / "calendar.ics",
            )
        with patch("builtins.input", return_value="."):
            self.assertEqual(
                input_utils.input_ics_path(default_path),
                default_dir / "calendar.ics",
            )

    def test_ics_path_accepts_absolute_path(self):
        default_path = Path("app") / "ics" / "calendar.ics"
        absolute = Path("absolute").resolve() / "other.ics"
        with patch("builtins.input", return_value=str(absolute)):
            self.assertEqual(
                input_utils.input_ics_path(default_path),
                absolute,
            )

    def test_ics_path_rejects_non_ics_suffix_and_reprompts(self):
        default_path = Path("app") / "ics" / "calendar.ics"
        default_dir = default_path.parent
        output = io.StringIO()
        with patch(
            "builtins.input", side_effect=["foo.json", "foo.txt", "ok.ICS"]
        ):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_ics_path(default_path)

        self.assertEqual(result, default_dir / "ok.ICS")
        printed = output.getvalue()
        self.assertEqual(
            printed.count("ICS path must use the .ics extension:"), 2
        )
        self.assertIn(str(default_dir / "foo.json"), printed)
        self.assertIn(str(default_dir / "foo.txt"), printed)

    def test_existing_ics_action_reprompts_and_returns_choice(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=["x", "o"]):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_existing_ics_action(
                    "calendar.ics"
                )

        self.assertEqual(result, "O")
        self.assertIn("Invalid choice:", output.getvalue())
        self.assertIn("Please enter O or Q.", output.getvalue())
        with patch("builtins.input", return_value=" q "):
            self.assertEqual(
                input_utils.input_existing_ics_action("calendar.ics"), "Q"
            )


if __name__ == "__main__":
    unittest.main()
