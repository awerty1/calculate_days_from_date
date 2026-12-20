import unittest
from datetime import date
from types import SimpleNamespace

import config_loader
import domain


class TestLoadEventsFromModule(unittest.TestCase):
    def test_valid_module_returns_events(self):
        module = SimpleNamespace(
            start_dates=["2026-06-10", "2026-06-01"],
            num_days_list=[8, 5],
            titles=["alpha", "beta"],
            descriptions=["Alpha desc", "Beta desc"],
        )

        events = config_loader.load_events_from_module(module)

        self.assertEqual(
            events,
            [
                domain.Event("alpha", "Alpha desc", date(2026, 6, 10), 8),
                domain.Event("beta", "Beta desc", date(2026, 6, 1), 5),
            ],
        )

    def test_empty_lists_return_empty_events(self):
        module = SimpleNamespace(
            start_dates=[],
            num_days_list=[],
            titles=[],
            descriptions=[],
        )

        self.assertEqual(config_loader.load_events_from_module(module), [])

    def test_empty_title_and_description_are_allowed(self):
        module = SimpleNamespace(
            start_dates=["2026-06-10"],
            num_days_list=[8],
            titles=[""],
            descriptions=[""],
        )

        events = config_loader.load_events_from_module(module)

        self.assertEqual(
            events, [domain.Event("", "", date(2026, 6, 10), 8)]
        )

    def test_length_mismatch_raises_config_error(self):
        module = SimpleNamespace(
            start_dates=["2026-06-10", "2026-06-01"],
            num_days_list=[8],
            titles=["alpha"],
            descriptions=["Alpha desc"],
        )

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_module(module)

        message = str(context.exception)
        self.assertIn("equal length", message)
        self.assertIn("start_dates=2", message)
        self.assertIn("num_days_list=1", message)

    def test_missing_attribute_raises_config_error(self):
        module = SimpleNamespace(
            start_dates=["2026-06-10"],
            num_days_list=[8],
            titles=["alpha"],
        )

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_module(module)

        self.assertIn("descriptions", str(context.exception))
        self.assertIn("Missing required config attributes", str(context.exception))

    def test_non_list_value_raises_config_error(self):
        module = SimpleNamespace(
            start_dates=["2026-06-10"],
            num_days_list=8,
            titles=["alpha"],
            descriptions=["Alpha desc"],
        )

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_module(module)

        self.assertIn("must be lists", str(context.exception))

    def test_invalid_date_raises_invalid_date_error(self):
        module = SimpleNamespace(
            start_dates=["2026/06/10"],
            num_days_list=[8],
            titles=["alpha"],
            descriptions=["Alpha desc"],
        )

        with self.assertRaises(domain.InvalidDateError) as context:
            config_loader.load_events_from_module(module)

        self.assertEqual(context.exception.date_str, "2026/06/10")


if __name__ == "__main__":
    unittest.main()
