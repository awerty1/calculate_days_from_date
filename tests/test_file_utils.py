import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from calcdays import file_utils


FIXED_TODAY = date(2026, 6, 15)


class TestCreateOutputFilename(unittest.TestCase):
    def setUp(self):
        # Paths are relative to the working directory by default, so run each
        # test in an isolated temp directory instead of the real project.
        self._old_cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        os.chdir(self._tmp.name)

    def tearDown(self):
        os.chdir(self._old_cwd)
        self._tmp.cleanup()

    def test_creates_directory_and_returns_date_based_path(self):
        filename = file_utils.create_output_filename(FIXED_TODAY)

        self.assertEqual(
            filename,
            os.path.join(
                "Dates_from_history", "2026-06-15", "output_2026-06-15.txt"
            ),
        )
        self.assertTrue(
            os.path.isdir(os.path.join("Dates_from_history", "2026-06-15"))
        )
        self.assertFalse(os.path.exists(filename))

    def test_adds_suffixes_for_existing_files(self):
        # The function returns the next free name; it does not create the file
        # itself, so each returned path must be created to force the next suffix.
        first = file_utils.create_output_filename(FIXED_TODAY)
        with open(first, "w", encoding="utf-8"):
            pass

        second = file_utils.create_output_filename(FIXED_TODAY)
        self.assertEqual(
            second,
            os.path.join(
                "Dates_from_history",
                "2026-06-15",
                "output_2026-06-15_1.txt",
            ),
        )
        with open(second, "w", encoding="utf-8"):
            pass

        third = file_utils.create_output_filename(FIXED_TODAY)
        self.assertEqual(
            third,
            os.path.join(
                "Dates_from_history",
                "2026-06-15",
                "output_2026-06-15_2.txt",
            ),
        )

    def test_custom_base_dir(self):
        custom_dir = Path(self._tmp.name) / "custom_reports"

        filename = file_utils.create_output_filename(FIXED_TODAY, custom_dir)

        self.assertEqual(
            filename,
            os.path.join(
                str(custom_dir),
                "2026-06-15",
                "output_2026-06-15.txt",
            ),
        )
        self.assertTrue(os.path.isdir(os.path.join(str(custom_dir), "2026-06-15")))


class TestWriteReport(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.report_path = os.path.join(self._tmp.name, "report.txt")

    def tearDown(self):
        self._tmp.cleanup()

    def test_writes_utf8_content_without_modification(self):
        content = "Отчёт\nLine 2\n\nLast line"

        file_utils.write_report(self.report_path, content)

        with open(self.report_path, "rb") as report_file:
            raw = report_file.read()
        # Text mode on Windows translates "\n" to os.linesep, same as before.
        self.assertEqual(
            raw.decode("utf-8"),
            content.replace("\n", os.linesep),
        )

    def test_overwrites_existing_file(self):
        file_utils.write_report(self.report_path, "old content")
        file_utils.write_report(self.report_path, "new")

        with open(self.report_path, encoding="utf-8") as report_file:
            self.assertEqual(report_file.read(), "new")

    def test_failed_write_leaves_no_partial_file(self):
        with patch("calcdays.file_utils.os.replace", side_effect=OSError("replace failed")):
            with self.assertRaises(OSError):
                file_utils.write_report(self.report_path, "content")

        self.assertFalse(os.path.exists(self.report_path))
        self.assertEqual(os.listdir(self._tmp.name), [])


if __name__ == "__main__":
    unittest.main()
