import contextlib
import io
import unittest
from datetime import date
from unittest.mock import patch

import domain
import input_utils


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
        with patch(
            "input_utils.input_start_date",
            return_value=["2025-01-01", "2025-02-01"],
        ), patch(
            "input_utils.input_num_days", return_value=[5, 10]
        ), patch(
            "input_utils.input_titles", return_value=["Title 1", "Title 2"]
        ), patch(
            "input_utils.input_descriptions", return_value=["Desc 1", "Desc 2"]
        ):
            with contextlib.redirect_stdout(io.StringIO()):
                result = input_utils.input_manual()

        self.assertEqual(
            result,
            [
                domain.Event("Title 1", "Desc 1", date(2025, 1, 1), 5),
                domain.Event("Title 2", "Desc 2", date(2025, 2, 1), 10),
            ],
        )

    def test_returns_none_when_quitting_on_any_prompt(self):
        steps = ["start_date", "num_days", "titles", "descriptions"]
        for quit_step in steps:
            with self.subTest(quit_step=quit_step):
                with patch(
                    "input_utils.input_start_date",
                    return_value=None if quit_step == "start_date" else ["2025-01-01"],
                ), patch(
                    "input_utils.input_num_days",
                    return_value=None if quit_step == "num_days" else [5],
                ), patch(
                    "input_utils.input_titles",
                    return_value=None if quit_step == "titles" else ["Title 1"],
                ), patch(
                    "input_utils.input_descriptions",
                    return_value=None if quit_step == "descriptions" else ["Desc 1"],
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

    def test_length_mismatch_reprompts_full_cycle_then_returns_events(self):
        # First pass: two dates but one value in every other list -> mismatch.
        # The loop then repeats all four prompts and returns a single event.
        output = io.StringIO()
        with patch(
            "input_utils.input_start_date",
            side_effect=[["2025-01-01", "2025-01-02"], ["2025-01-01"]],
        ), patch(
            "input_utils.input_num_days",
            side_effect=[[5], [5]],
        ), patch(
            "input_utils.input_titles",
            side_effect=[["Title 1"], ["Title 1"]],
        ), patch(
            "input_utils.input_descriptions",
            side_effect=[["Desc 1"], ["Desc 1"]],
        ):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_manual()

        self.assertEqual(
            result,
            [domain.Event("Title 1", "Desc 1", date(2025, 1, 1), 5)],
        )
        printed = output.getvalue()
        self.assertIn("Number of elements in each list must be equal.", printed)
        self.assertIn("start_dates:", printed)
        self.assertIn("2", printed)
        self.assertEqual(
            printed.count("Enter 'Q' at any time to quit."),
            2,
        )


if __name__ == "__main__":
    unittest.main()
