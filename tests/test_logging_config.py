import logging
import os
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from calcdays import logging_config


class TestLoggingConfig(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self):
        logging_config.close_logging()
        self._tmp.cleanup()

    def test_default_log_dir_uses_app_dir(self):
        app_dir = self.tmp_path / "app"
        with patch.object(
            logging_config.cli, "default_app_dir", return_value=app_dir
        ):
            self.assertEqual(
                logging_config.default_log_dir(), app_dir / "logs"
            )

    def test_log_path_includes_report_date(self):
        self.assertEqual(
            logging_config.log_path(date(2026, 6, 15), self.tmp_path),
            self.tmp_path / "calc_days_2026-06-15.log",
        )

    def test_configure_logging_writes_utf8_messages(self):
        log_dir = self.tmp_path / "logs"
        logger = logging_config.configure_logging(
            date(2026, 6, 15), log_dir=log_dir
        )
        logger.info("Привет, мир")

        path = log_dir / "calc_days_2026-06-15.log"
        text = path.read_text(encoding="utf-8")
        self.assertIn("INFO Привет, мир", text)
        self.assertRegex(
            text,
            re.compile(
                r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} INFO Привет, мир\n$"
            ),
        )

    def test_env_level_override_enables_debug(self):
        with patch.dict(os.environ, {"CALCDAYS_LOG_LEVEL": "DEBUG"}):
            logger = logging_config.configure_logging(
                date(2026, 6, 15), log_dir=self.tmp_path
            )
            logger.debug("debug entry")

        text = (
            self.tmp_path / "calc_days_2026-06-15.log"
        ).read_text(encoding="utf-8")
        self.assertIn("DEBUG debug entry", text)

    def test_explicit_level_overrides_env(self):
        with patch.dict(os.environ, {"CALCDAYS_LOG_LEVEL": "DEBUG"}):
            self.assertEqual(
                logging_config.resolve_log_level("WARNING"),
                logging.WARNING,
            )

    def test_invalid_env_level_falls_back_to_info(self):
        with patch.dict(os.environ, {"CALCDAYS_LOG_LEVEL": "NOPE"}):
            self.assertEqual(
                logging_config.resolve_log_level(), logging.INFO
            )

    def test_close_logging_removes_handlers(self):
        logger = logging_config.configure_logging(
            date(2026, 6, 15), log_dir=self.tmp_path
        )
        self.assertTrue(logger.handlers)

        logging_config.close_logging()

        self.assertEqual(logger.handlers, [])


if __name__ == "__main__":
    unittest.main()
