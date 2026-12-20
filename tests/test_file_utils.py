import os
import tempfile
import unittest
from datetime import date
from unittest.mock import patch

import file_utils


class FixedDate(date):
    @classmethod
    def today(cls):
        return cls(2026, 6, 15)


class TestCreateOutputFilename(unittest.TestCase):
    def setUp(self):
        # create_output_filename() writes relative to the current working directory,
        # so run each test in an isolated temp directory.
        self._old_cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        os.chdir(self._tmp.name)

    def tearDown(self):
        os.chdir(self._old_cwd)
        self._tmp.cleanup()

    def test_creates_directory_and_returns_date_based_path(self):
        with patch("file_utils.date", FixedDate):
            filename = file_utils.create_output_filename()

        self.assertEqual(
            filename,
            "Dates_from_history/2026-06-15/output_2026-06-15.txt",
        )
        self.assertTrue(
            os.path.isdir(os.path.join("Dates_from_history", "2026-06-15"))
        )
        self.assertFalse(os.path.exists(filename))

    def test_adds_suffixes_for_existing_files(self):
        # The function returns the next free name; it does not create the file itself,
        # so each returned path must be created explicitly to force the next suffix.
        with patch("file_utils.date", FixedDate):
            first = file_utils.create_output_filename()
            with open(first, "w", encoding="utf-8"):
                pass

            second = file_utils.create_output_filename()
            self.assertEqual(
                second,
                "Dates_from_history/2026-06-15/output_2026-06-15_1.txt",
            )
            with open(second, "w", encoding="utf-8"):
                pass

            third = file_utils.create_output_filename()
            self.assertEqual(
                third,
                "Dates_from_history/2026-06-15/output_2026-06-15_2.txt",
            )


if __name__ == "__main__":
    unittest.main()
