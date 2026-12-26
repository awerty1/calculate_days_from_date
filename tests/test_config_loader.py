import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from calcdays import config_loader
from calcdays import domain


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


class TestLoadJsonConfig(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self._tmp.cleanup()

    def _write_json(self, content, name="events.json"):
        path = os.path.join(self._tmp.name, name)
        with open(path, "w", encoding="utf-8") as config_file:
            if isinstance(content, str):
                config_file.write(content)
            else:
                json.dump(content, config_file, ensure_ascii=False)
        return path

    def test_valid_mixed_json_returns_events(self):
        path = self._write_json(
            {
                "events": [
                    {
                        "kind": "interval",
                        "start_date": "2026-11-12",
                        "num_days": 88,
                        "title": "phone 1 my",
                        "description": "Payment for my phone.",
                    },
                    {
                        "kind": "target",
                        "target_date": "2027-01-15",
                        "title": "Meter verification",
                        "description": "Time before meter verification",
                    },
                ]
            }
        )

        events = config_loader.load_events_from_json(path)

        self.assertEqual(
            events,
            [
                domain.Event.interval(
                    "phone 1 my",
                    "Payment for my phone.",
                    date(2026, 11, 12),
                    88,
                ),
                domain.Event.target(
                    "Meter verification",
                    "Time before meter verification",
                    date(2027, 1, 15),
                ),
            ],
        )

    def test_description_defaults_to_empty_string(self):
        path = self._write_json(
            {
                "events": [
                    {
                        "kind": "interval",
                        "start_date": "2026-11-12",
                        "num_days": 1,
                        "title": "alpha",
                    },
                    {
                        "kind": "target",
                        "target_date": "2027-01-15",
                        "title": "beta",
                    },
                ]
            }
        )

        events = config_loader.load_events_from_json(path)

        self.assertEqual([event.description for event in events], ["", ""])

    def test_empty_events_list(self):
        path = self._write_json({"events": []})

        self.assertEqual(config_loader.load_events_from_json(path), [])

    def test_unicode_text_is_loaded_from_utf8(self):
        path = self._write_json(
            {
                "events": [
                    {
                        "kind": "target",
                        "target_date": "2027-01-15",
                        "title": "проверка счётчика",
                        "description": "описание",
                    }
                ]
            }
        )

        events = config_loader.load_events_from_json(path)

        self.assertEqual(events[0].title, "проверка счётчика")
        self.assertEqual(events[0].description, "описание")

    def test_invalid_json_reports_location_and_path(self):
        path = self._write_json('{"events": [')

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        message = str(context.exception)
        self.assertIn("Invalid JSON", message)
        self.assertIn(path, message)
        self.assertIn("line", message)
        self.assertIn("column", message)

    def test_invalid_utf8_raises_config_error(self):
        path = os.path.join(self._tmp.name, "broken.json")
        with open(path, "wb") as config_file:
            config_file.write(b'{"events": ["\xff"]}')

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        self.assertIn("Cannot read JSON config", str(context.exception))

    def test_non_object_root_is_rejected(self):
        path = self._write_json([])

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        self.assertIn("root must be a JSON object", str(context.exception))

    def test_missing_events_is_rejected(self):
        path = self._write_json({})

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        self.assertIn("must contain an 'events' list", str(context.exception))

    def test_unknown_root_key_is_rejected(self):
        path = self._write_json({"events": [], "extra": 1})

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        message = str(context.exception)
        self.assertIn("Unknown top-level config keys", message)
        self.assertIn("extra", message)

    def test_events_must_be_list(self):
        path = self._write_json({"events": {}})

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        self.assertIn("'events' must be a list", str(context.exception))

    def test_event_must_be_object(self):
        path = self._write_json({"events": ["bad"]})

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        self.assertIn("events[0] must be an object", str(context.exception))

    def test_missing_kind(self):
        path = self._write_json({"events": [{"title": "alpha"}]})

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        message = str(context.exception)
        self.assertIn("events[0]", message)
        self.assertIn("kind", message)

    def test_non_string_kind(self):
        path = self._write_json({"events": [{"kind": 1}]})

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        self.assertIn("events[0].kind must be a string", str(context.exception))

    def test_unknown_kind(self):
        path = self._write_json({"events": [{"kind": "other"}]})

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        message = str(context.exception)
        self.assertIn("events[0].kind must be 'interval' or 'target'", message)
        self.assertIn("'other'", message)

    def test_missing_required_interval_fields(self):
        path = self._write_json({"events": [{"kind": "interval"}]})

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        message = str(context.exception)
        self.assertIn("events[0] missing required fields", message)
        for field in ("start_date", "num_days", "title"):
            self.assertIn(field, message)

    def test_missing_required_target_fields(self):
        path = self._write_json({"events": [{"kind": "target"}]})

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        message = str(context.exception)
        self.assertIn("events[0] missing required fields", message)
        self.assertIn("target_date", message)
        self.assertIn("title", message)

    def test_unknown_event_field_is_rejected(self):
        path = self._write_json(
            {
                "events": [
                    {
                        "kind": "target",
                        "target_date": "2027-01-15",
                        "title": "alpha",
                        "start_date": "2026-01-01",
                    }
                ]
            }
        )

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        message = str(context.exception)
        self.assertIn("events[0] has unknown fields", message)
        self.assertIn("start_date", message)

    def test_invalid_interval_field_types(self):
        base = {
            "kind": "interval",
            "start_date": "2026-11-12",
            "num_days": 8,
            "title": "alpha",
        }
        cases = [
            ("start_date", 20261112, "start_date must be a string"),
            ("num_days", "8", "num_days must be an integer"),
            ("num_days", True, "num_days must be an integer"),
            ("num_days", 8.0, "num_days must be an integer"),
            ("title", 123, "title must be a string"),
            ("description", 123, "description must be a string"),
        ]
        for field, value, expected in cases:
            with self.subTest(field=field, value=value):
                event = dict(base, **{field: value})
                path = self._write_json({"events": [event]})
                with self.assertRaises(config_loader.ConfigError) as context:
                    config_loader.load_events_from_json(path)
                self.assertIn("events[0]", str(context.exception))
                self.assertIn(expected, str(context.exception))

    def test_invalid_target_field_types(self):
        base = {
            "kind": "target",
            "target_date": "2027-01-15",
            "title": "alpha",
        }
        cases = [
            ("target_date", 20270115, "target_date must be a string"),
            ("title", 123, "title must be a string"),
            ("description", 123, "description must be a string"),
        ]
        for field, value, expected in cases:
            with self.subTest(field=field, value=value):
                event = dict(base, **{field: value})
                path = self._write_json({"events": [event]})
                with self.assertRaises(config_loader.ConfigError) as context:
                    config_loader.load_events_from_json(path)
                self.assertIn("events[0]", str(context.exception))
                self.assertIn(expected, str(context.exception))

    def test_invalid_dates_are_reported_with_event_and_field(self):
        cases = [
            (
                {
                    "kind": "interval",
                    "start_date": "2026/11/12",
                    "num_days": 8,
                    "title": "alpha",
                },
                "events[0].start_date",
            ),
            (
                {
                    "kind": "target",
                    "target_date": "20270115",
                    "title": "alpha",
                },
                "events[0].target_date",
            ),
        ]
        for event, field_path in cases:
            with self.subTest(field_path=field_path):
                path = self._write_json({"events": [event]})
                with self.assertRaises(config_loader.ConfigError) as context:
                    config_loader.load_events_from_json(path)
                message = str(context.exception)
                self.assertIn(field_path, message)
                self.assertIn("invalid date", message)
                self.assertIn("YYYY-MM-DD", message)


class TestLoadEventsFromFile(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self._tmp.cleanup()

    def _write(self, name, content):
        path = os.path.join(self._tmp.name, name)
        with open(path, "w", encoding="utf-8") as config_file:
            config_file.write(content)
        return path

    def test_loads_json_by_extension(self):
        path = self._write(
            "events.JSON",
            json.dumps(
                {
                    "events": [
                        {
                            "kind": "target",
                            "target_date": "2027-01-15",
                            "title": "alpha",
                        }
                    ]
                }
            ),
        )

        events = config_loader.load_events_from_file(path)

        self.assertEqual(
            events,
            [domain.Event.target("alpha", "", date(2027, 1, 15))],
        )

    def test_loads_legacy_python_file_by_path(self):
        path = self._write(
            "legacy.py",
            "start_dates = ['2026-06-10']\n"
            "num_days_list = [8]\n"
            "titles = ['alpha']\n"
            "descriptions = ['Alpha desc']\n",
        )

        events = config_loader.load_events_from_file(path)

        self.assertEqual(
            events,
            [
                domain.Event.interval(
                    "alpha", "Alpha desc", date(2026, 6, 10), 8
                )
            ],
        )

    def test_loads_python_file_with_target_events(self):
        path = self._write(
            "mixed.py",
            "start_dates = ['2026-06-10']\n"
            "num_days_list = [8]\n"
            "titles = ['alpha']\n"
            "descriptions = ['Alpha desc']\n"
            "target_events = ["
            "{'target_date': '2027-01-15', 'title': 'beta'}, "
            "{'target_date': '2027-02-15', 'title': 'gamma', 'description': 'G'}"
            "]\n",
        )

        events = config_loader.load_events_from_file(path)

        self.assertEqual(len(events), 3)
        self.assertEqual(events[0].kind, domain.EventKind.INTERVAL)
        self.assertEqual(
            events[1],
            domain.Event.target("beta", "", date(2027, 1, 15)),
        )
        self.assertEqual(
            events[2],
            domain.Event.target("gamma", "G", date(2027, 2, 15)),
        )

    def test_python_file_invalid_date_raises_invalid_date_error(self):
        path = self._write(
            "bad_date.py",
            "target_events = [{'target_date': '2027/01/15', 'title': 'a'}]\n",
        )

        with self.assertRaises(domain.InvalidDateError) as context:
            config_loader.load_events_from_file(path)

        self.assertEqual(context.exception.date_str, "2027/01/15")

    def test_python_file_syntax_error_raises_config_error(self):
        path = self._write("broken.py", "start_dates = [\n")

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_file(path)

        message = str(context.exception)
        self.assertIn("Failed to load Python config", message)
        self.assertIn(path, message)

    def test_python_file_runtime_error_raises_config_error(self):
        path = self._write("raises.py", "raise RuntimeError('boom')\n")

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_file(path)

        self.assertIn("boom", str(context.exception))

    def test_missing_file_raises_config_error(self):
        path = os.path.join(self._tmp.name, "missing.json")

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_file(path)

        message = str(context.exception)
        self.assertIn("Config file not found", message)
        self.assertIn(path, message)

    def test_missing_python_file_direct_call_raises_config_error(self):
        path = os.path.join(self._tmp.name, "missing.py")

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_py(path)

        self.assertIn("Config file not found", str(context.exception))

    def test_unsupported_extension_raises_config_error(self):
        path = self._write("events.txt", "{}")

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_file(path)

        message = str(context.exception)
        self.assertIn("Unsupported config file extension", message)
        self.assertIn(".json or .py", message)


class TestSaveEventsToJson(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_events_to_json_data_serializes_both_kinds(self):
        events = [
            domain.Event.interval("alpha", "Alpha desc", date(2026, 6, 10), 8),
            domain.Event.target("beta", "", date(2027, 1, 15)),
        ]

        self.assertEqual(
            config_loader.events_to_json_data(events),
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
                        "target_date": "2027-01-15",
                        "title": "beta",
                        "description": "",
                    },
                ]
            },
        )

    def test_save_events_to_json_roundtrip_unicode_and_creates_dirs(self):
        path = self.tmp_path / "nested" / "config.json"
        events = [
            domain.Event.interval(
                "Платёж", "Описание", date(2026, 6, 10), -3
            ),
            domain.Event.target("Meter", "", date(2027, 1, 15)),
        ]

        config_loader.save_events_to_json(path, events)

        self.assertEqual(config_loader.load_events_from_json(path), events)
        text = path.read_text(encoding="utf-8")
        self.assertIn('"title": "Платёж"', text)
        self.assertTrue(text.endswith("\n"))

    def test_save_events_to_json_overwrites_by_default(self):
        path = self.tmp_path / "config.json"
        first = domain.Event.target("first", "", date(2026, 6, 20))
        second = domain.Event.target("second", "", date(2026, 6, 21))
        config_loader.save_events_to_json(path, [first])

        config_loader.save_events_to_json(path, [second])

        self.assertEqual(
            config_loader.load_events_from_json(path), [second]
        )

    def test_save_events_to_json_append_keeps_existing_events_first(self):
        path = self.tmp_path / "config.json"
        existing = domain.Event.target("existing", "", date(2026, 6, 20))
        added = [
            domain.Event.interval("alpha", "A", date(2026, 6, 10), 8),
            domain.Event.target("beta", "B", date(2027, 1, 15)),
        ]
        config_loader.save_events_to_json(path, [existing])

        config_loader.save_events_to_json(path, added, append=True)

        self.assertEqual(
            config_loader.load_events_from_json(path),
            [existing, *added],
        )

    def test_save_events_to_json_append_missing_file_creates_it(self):
        path = self.tmp_path / "config.json"
        events = [domain.Event.target("beta", "", date(2027, 1, 15))]

        config_loader.save_events_to_json(path, events, append=True)

        self.assertEqual(config_loader.load_events_from_json(path), events)

    def test_save_events_to_json_append_invalid_existing_keeps_file(self):
        path = self.tmp_path / "config.json"
        path.write_text("{broken", encoding="utf-8")

        with self.assertRaises(config_loader.ConfigError):
            config_loader.save_events_to_json(
                path,
                [domain.Event.target("beta", "", date(2027, 1, 15))],
                append=True,
            )

        self.assertEqual(path.read_text(encoding="utf-8"), "{broken")
        self.assertEqual(list(self.tmp_path.iterdir()), [path])


class TestCreateTemplateConfig(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_create_template_config_writes_valid_example_and_creates_dirs(self):
        path = self.tmp_path / "nested" / "date_calculation.json"

        result = config_loader.create_template_config(path)

        self.assertEqual(result, path)
        self.assertTrue(path.is_file())
        events = config_loader.load_events_from_json(path)
        self.assertEqual(
            events,
            [
                domain.Event.interval(
                    "phone",
                    "Payment for my phone.",
                    date(2026, 11, 12),
                    88,
                ),
                domain.Event.target(
                    "Meter verification",
                    "Time before meter verification",
                    date(2027, 1, 15),
                ),
            ],
        )
        root_example = (
            Path(__file__).resolve().parent.parent
            / "date_calculation_example.json"
        )
        self.assertEqual(
            json.loads(path.read_text(encoding="utf-8")),
            json.loads(root_example.read_text(encoding="utf-8")),
        )

    def test_create_template_config_refuses_existing_file(self):
        path = self.tmp_path / "date_calculation.json"
        path.write_text("keep me", encoding="utf-8")

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.create_template_config(path)

        self.assertIn("Config file already exists", str(context.exception))
        self.assertEqual(path.read_text(encoding="utf-8"), "keep me")


class TestJsonRepeatConfig(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _write_json(self, events, name="events.json"):
        path = self.tmp_path / name
        path.write_text(
            json.dumps({"events": events}, ensure_ascii=False),
            encoding="utf-8",
        )
        return path

    def test_loads_repeating_interval_and_target_events(self):
        path = self._write_json(
            [
                {
                    "kind": "interval",
                    "start_date": "2026-11-12",
                    "num_days": 88,
                    "title": "phone",
                    "description": "Phone payment.",
                    "repeat": "quarterly",
                    "repeat_interval": 2,
                    "repeat_until": "2027-12-31",
                },
                {
                    "kind": "target",
                    "target_date": "2026-01-31",
                    "title": "rent",
                    "repeat": "monthly",
                },
            ]
        )

        events = config_loader.load_events_from_json(path)

        self.assertEqual(
            events,
            [
                domain.Event.interval(
                    "phone",
                    "Phone payment.",
                    date(2026, 11, 12),
                    88,
                    repeat=domain.RepeatPeriod.QUARTERLY,
                    repeat_interval=2,
                    repeat_until=date(2027, 12, 31),
                ),
                domain.Event.target(
                    "rent",
                    "",
                    date(2026, 1, 31),
                    repeat=domain.RepeatPeriod.MONTHLY,
                ),
            ],
        )

    def test_serializes_repeat_fields_only_when_needed(self):
        events = [
            domain.Event.interval(
                "phone",
                "Phone",
                date(2026, 11, 12),
                88,
                repeat=domain.RepeatPeriod.MONTHLY,
                repeat_interval=2,
                repeat_until=date(2027, 12, 31),
            ),
            domain.Event.target(
                "rent",
                "Rent",
                date(2026, 1, 31),
                repeat=domain.RepeatPeriod.MONTHLY,
            ),
            domain.Event.target("one-time", "", date(2027, 1, 15)),
        ]

        data = config_loader.events_to_json_data(events)

        self.assertEqual(
            data,
            {
                "events": [
                    {
                        "kind": "interval",
                        "start_date": "2026-11-12",
                        "num_days": 88,
                        "title": "phone",
                        "description": "Phone",
                        "repeat": "monthly",
                        "repeat_interval": 2,
                        "repeat_until": "2027-12-31",
                    },
                    {
                        "kind": "target",
                        "target_date": "2026-01-31",
                        "title": "rent",
                        "description": "Rent",
                        "repeat": "monthly",
                    },
                    {
                        "kind": "target",
                        "target_date": "2027-01-15",
                        "title": "one-time",
                        "description": "",
                    },
                ]
            },
        )

    def test_save_and_load_roundtrip_repeating_events(self):
        path = self.tmp_path / "nested" / "config.json"
        events = [
            domain.Event.interval(
                "Платёж",
                "Описание",
                date(2026, 1, 1),
                10,
                repeat=domain.RepeatPeriod.WEEKLY,
                repeat_interval=2,
                repeat_until=date(2026, 12, 31),
            ),
            domain.Event.target(
                "Проверка",
                "",
                date(2026, 1, 31),
                repeat=domain.RepeatPeriod.MONTHLY,
            ),
        ]

        config_loader.save_events_to_json(path, events)

        self.assertEqual(config_loader.load_events_from_json(path), events)

    def test_invalid_repeat_value_is_rejected(self):
        path = self._write_json(
            [
                {
                    "kind": "target",
                    "target_date": "2026-01-31",
                    "title": "rent",
                    "repeat": "hourly",
                }
            ]
        )

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        message = str(context.exception)
        self.assertIn("events[0].repeat", message)
        self.assertIn("'hourly'", message)
        for period in ("daily", "weekly", "monthly", "quarterly", "yearly"):
            self.assertIn(period, message)

    def test_non_string_repeat_is_rejected(self):
        path = self._write_json(
            [
                {
                    "kind": "target",
                    "target_date": "2026-01-31",
                    "title": "rent",
                    "repeat": 1,
                }
            ]
        )

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        self.assertIn("events[0].repeat must be a string", str(context.exception))

    def test_repeat_interval_without_repeat_is_rejected(self):
        path = self._write_json(
            [
                {
                    "kind": "target",
                    "target_date": "2026-01-31",
                    "title": "rent",
                    "repeat_interval": 2,
                }
            ]
        )

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        self.assertIn(
            "events[0].repeat_interval requires 'repeat'",
            str(context.exception),
        )

    def test_repeat_until_without_repeat_is_rejected(self):
        path = self._write_json(
            [
                {
                    "kind": "target",
                    "target_date": "2026-01-31",
                    "title": "rent",
                    "repeat_until": "2026-12-31",
                }
            ]
        )

        with self.assertRaises(config_loader.ConfigError) as context:
            config_loader.load_events_from_json(path)

        self.assertIn(
            "events[0].repeat_until requires 'repeat'",
            str(context.exception),
        )

    def test_invalid_repeat_interval_values_are_rejected(self):
        for value in (0, -2, True, 1.0, "2"):
            with self.subTest(value=value):
                path = self._write_json(
                    [
                        {
                            "kind": "target",
                            "target_date": "2026-01-31",
                            "title": "rent",
                            "repeat": "monthly",
                            "repeat_interval": value,
                        }
                    ]
                )
                with self.assertRaises(config_loader.ConfigError) as context:
                    config_loader.load_events_from_json(path)
                self.assertIn(
                    "events[0].repeat_interval must be a positive integer",
                    str(context.exception),
                )

    def test_invalid_repeat_until_values_are_rejected(self):
        cases = [
            (20261231, "repeat_until must be a string"),
            ("2026/12/31", "events[0].repeat_until: invalid date"),
        ]
        for value, expected in cases:
            with self.subTest(value=value):
                path = self._write_json(
                    [
                        {
                            "kind": "target",
                            "target_date": "2026-01-31",
                            "title": "rent",
                            "repeat": "monthly",
                            "repeat_until": value,
                        }
                    ]
                )
                with self.assertRaises(config_loader.ConfigError) as context:
                    config_loader.load_events_from_json(path)
                self.assertIn(expected, str(context.exception))

    def test_repeat_until_before_anchor_is_rejected(self):
        cases = [
            {
                "kind": "target",
                "target_date": "2026-01-31",
                "title": "rent",
                "repeat": "monthly",
                "repeat_until": "2026-01-30",
            },
            {
                "kind": "interval",
                "start_date": "2026-01-01",
                "num_days": 10,
                "title": "phone",
                "repeat": "weekly",
                "repeat_until": "2026-01-10",
            },
        ]
        for event in cases:
            with self.subTest(kind=event["kind"]):
                path = self._write_json([event])
                with self.assertRaises(config_loader.ConfigError) as context:
                    config_loader.load_events_from_json(path)
                message = str(context.exception)
                self.assertIn("events[0]", message)
                self.assertIn(
                    "repeat_until must not be before the first event date",
                    message,
                )

    def test_repeat_until_equal_to_anchor_is_allowed(self):
        path = self._write_json(
            [
                {
                    "kind": "target",
                    "target_date": "2026-01-31",
                    "title": "rent",
                    "repeat": "monthly",
                    "repeat_until": "2026-01-31",
                }
            ]
        )

        events = config_loader.load_events_from_json(path)

        self.assertEqual(events[0].repeat_until, date(2026, 1, 31))


if __name__ == "__main__":
    unittest.main()
