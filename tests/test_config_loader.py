import unittest
from datetime import date
from types import SimpleNamespace

import config_loader
import domain


def interval_module(**overrides):
    values = {
        "start_dates": ["2026-06-10", "2026-06-01"],
        "num_days_list": [8, 5],
        "titles": ["alpha", "beta"],
        "descriptions": ["Alpha desc", "Beta desc"],
    }
    values.update(overrides)
    return SimpleNamespace(**values)


class TestLoadIntervalEvents(unittest.TestCase):
    def test_valid_module_returns_events(self):
        events = config_loader.load_events_from_module(interval_module())

        self.assertEqual(
            events,
            [
                domain.Event.interval(
                    "alpha", "Alpha desc", date(2026, 6, 10), 8
                ),
                domain.Event.interval("beta", "Beta desc", date(2026, 6, 1), 5),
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
        module = interval_module(
            start_dates=["2026-06-10"],
            num_days_list=[8],
            titles=[""],
            descriptions=[""],
        )

        events = config_loader.load_events_from_module(module)

        self.assertEqual(
            events,
            [domain.Event.interval("", "", date(2026, 6, 10), 8)],
        )

    def test_length_mismatch_raises_config_error(self):
        module = interval_module(num_days_list=[8], titles=["alpha"], descriptions=["Alpha desc"])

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
        module = interval_module(
            start_dates=["2026-06-10"],
            num_days_list=8,
            titles=["alpha"],
            descriptions=["Alpha desc"],
        )

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_module(module)

        self.assertIn("must be lists", str(context.exception))

    def test_invalid_date_raises_invalid_date_error(self):
        module = interval_module(
            start_dates=["2026/06/10"],
            num_days_list=[8],
            titles=["alpha"],
            descriptions=["Alpha desc"],
        )

        with self.assertRaises(domain.InvalidDateError) as context:
            config_loader.load_events_from_module(module)

        self.assertEqual(context.exception.date_str, "2026/06/10")

    def test_invalid_num_days_raises_config_error(self):
        module = interval_module(
            start_dates=["2026-06-10"],
            num_days_list=["eight"],
            titles=["alpha"],
            descriptions=["Alpha desc"],
        )

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_module(module)

        self.assertIn("Invalid interval event at index 0", str(context.exception))


class TestLoadTargetEvents(unittest.TestCase):
    def test_target_only_module(self):
        module = SimpleNamespace(
            target_events=[
                {
                    "target_date": "2027-01-15",
                    "title": "Meter verification",
                    "description": "Time before meter verification",
                }
            ]
        )

        events = config_loader.load_events_from_module(module)

        self.assertEqual(
            events,
            [
                domain.Event.target(
                    "Meter verification",
                    "Time before meter verification",
                    date(2027, 1, 15),
                )
            ],
        )

    def test_missing_description_defaults_to_empty_string(self):
        module = SimpleNamespace(
            target_events=[
                {"target_date": "2027-01-15", "title": "Meter verification"}
            ]
        )

        events = config_loader.load_events_from_module(module)

        self.assertEqual(
            events,
            [domain.Event.target("Meter verification", "", date(2027, 1, 15))],
        )

    def test_empty_target_events_alone_is_valid(self):
        module = SimpleNamespace(target_events=[])

        self.assertEqual(config_loader.load_events_from_module(module), [])

    def test_length_mismatch_in_target_events_is_not_applicable_but_checks_each(self):
        module = SimpleNamespace(
            target_events=[
                {"target_date": "2027-01-15", "title": "one"},
                {"target_date": "2027-02-15", "title": "two"},
            ]
        )

        events = config_loader.load_events_from_module(module)

        self.assertEqual(len(events), 2)
        self.assertEqual(
            [event.title for event in events], ["one", "two"]
        )


class TestLoadMixedEvents(unittest.TestCase):
    def test_interval_events_come_before_target_events(self):
        module = interval_module(
            target_events=[
                {
                    "target_date": "2027-01-15",
                    "title": "Meter verification",
                    "description": "Time before meter verification",
                }
            ]
        )

        events = config_loader.load_events_from_module(module)

        self.assertEqual(len(events), 3)
        self.assertEqual(
            [event.kind for event in events],
            [
                domain.EventKind.INTERVAL,
                domain.EventKind.INTERVAL,
                domain.EventKind.TARGET,
            ],
        )
        self.assertEqual(
            [event.title for event in events],
            ["alpha", "beta", "Meter verification"],
        )
        self.assertEqual(events[2].target_date, date(2027, 1, 15))

    def test_partial_interval_lists_still_fail_with_target_events(self):
        module = SimpleNamespace(
            start_dates=["2026-06-10"],
            target_events=[
                {"target_date": "2027-01-15", "title": "Meter verification"}
            ],
        )

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_module(module)

        message = str(context.exception)
        self.assertIn("Missing required config attributes", message)
        self.assertIn("num_days_list", message)
        self.assertIn("titles", message)
        self.assertIn("descriptions", message)

    def test_module_without_any_config_raises_config_error(self):
        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_module(SimpleNamespace())

        message = str(context.exception)
        self.assertIn("Missing required config attributes", message)
        self.assertIn("target_events", message)


class TestLoadTargetEventsValidation(unittest.TestCase):
    def _load(self, target_events):
        module = SimpleNamespace(target_events=target_events)
        return config_loader.load_events_from_module(module)

    def test_target_events_must_be_list(self):
        with self.assertRaises(config_loader.ConfigError) as context:
            self._load("not a list")
        self.assertIn("must be a list", str(context.exception))

    def test_target_event_must_be_dict(self):
        with self.assertRaises(config_loader.ConfigError) as context:
            self._load(["not a dict"])
        self.assertIn("target_events[0] must be a dict", str(context.exception))

    def test_missing_target_date_key(self):
        with self.assertRaises(config_loader.ConfigError) as context:
            self._load([{"title": "Meter verification"}])
        message = str(context.exception)
        self.assertIn("target_events[0] missing required keys", message)
        self.assertIn("target_date", message)

    def test_missing_title_key(self):
        with self.assertRaises(config_loader.ConfigError) as context:
            self._load([{"target_date": "2027-01-15"}])
        message = str(context.exception)
        self.assertIn("target_events[0] missing required keys", message)
        self.assertIn("title", message)

    def test_unknown_key(self):
        with self.assertRaises(config_loader.ConfigError) as context:
            self._load(
                [
                    {
                        "target_date": "2027-01-15",
                        "title": "Meter verification",
                        "unknown": "x",
                    }
                ]
            )
        message = str(context.exception)
        self.assertIn("target_events[0] has unknown keys", message)
        self.assertIn("unknown", message)

    def test_invalid_date_raises_invalid_date_error(self):
        with self.assertRaises(domain.InvalidDateError) as context:
            self._load(
                [{"target_date": "2027/01/15", "title": "Meter verification"}]
            )
        self.assertEqual(context.exception.date_str, "2027/01/15")

    def test_non_string_title_is_rejected(self):
        with self.assertRaises(config_loader.ConfigError) as context:
            self._load([{"target_date": "2027-01-15", "title": 123}])
        self.assertIn("title must be a string", str(context.exception))

    def test_non_string_description_is_rejected(self):
        with self.assertRaises(config_loader.ConfigError) as context:
            self._load(
                [
                    {
                        "target_date": "2027-01-15",
                        "title": "Meter verification",
                        "description": 123,
                    }
                ]
            )
        self.assertIn("description must be a string", str(context.exception))

    def test_non_string_target_date_is_rejected(self):
        with self.assertRaises(config_loader.ConfigError) as context:
            self._load(
                [{"target_date": date(2027, 1, 15), "title": "Meter verification"}]
            )
        self.assertIn("target_date must be a string", str(context.exception))


if __name__ == "__main__":
    unittest.main()
