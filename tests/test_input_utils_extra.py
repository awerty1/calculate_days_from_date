import contextlib
import io
import unittest
from unittest.mock import patch

import input_utils


# Characterization tests for the current re-prompt implementation.
# It re-prompts recursively, so side_effect lists contain answers for the first
# attempt and for the nested retry. Task 3 replaces recursion with loops.
class TestInputUtilsCharacterization(unittest.TestCase):
    def test_invalid_start_date_reprompts_then_returns_valid_dates(self):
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

    def test_invalid_num_days_reprompts_then_returns_valid_numbers(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=["abc", "5, 10"]):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_num_days()

        self.assertEqual(result, [5, 10])
        self.assertIn("Invalid input format", output.getvalue())

    def test_invalid_titles_reprompts_then_returns_valid_titles(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=["", "Title 1, Title 2"]):
            with contextlib.redirect_stdout(output):
                result = input_utils.input_titles()

        self.assertEqual(result, ["Title 1", "Title 2"])
        self.assertIn("Invalid input", output.getvalue())
        self.assertIn("non-empty titles", output.getvalue())

    def test_lowercase_q_quits_every_prompt(self):
        functions = [
            input_utils.input_start_date,
            input_utils.input_num_days,
            input_utils.input_titles,
            input_utils.input_descriptions,
        ]
        for function in functions:
            with self.subTest(function=function.__name__):
                with patch("builtins.input", return_value="q"):
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertIsNone(function())

    def test_input_manual_length_mismatch_reprompts(self):
        # First pass: two dates but one value in every other list -> mismatch.
        # The recursive retry then returns a consistent single event.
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
            (["2025-01-01"], [5], ["Title 1"], ["Desc 1"]),
        )
        printed = output.getvalue()
        self.assertIn("Number of elements in each list must be equal.", printed)
        self.assertIn(
            "start_dates:",
            printed,
        )
        self.assertEqual(
            printed.count("Enter 'Q' at any time to quit."),
            2,
        )


if __name__ == "__main__":
    unittest.main()
