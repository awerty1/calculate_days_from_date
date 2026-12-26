"""Load and validate event lists from configuration files or modules."""

import importlib.util
import json
import os
import tempfile
from pathlib import Path

from . import domain


INTERVAL_ATTRIBUTES = ("start_dates", "num_days_list", "titles", "descriptions")
TARGET_ATTRIBUTE = "target_events"
TARGET_ALLOWED_KEYS = ("target_date", "title", "description")

REPEAT_FIELDS = ("repeat", "repeat_interval", "repeat_until")
JSON_INTERVAL_FIELDS = (
    "kind",
    "start_date",
    "num_days",
    "title",
    "description",
    *REPEAT_FIELDS,
)
JSON_INTERVAL_REQUIRED = ("start_date", "num_days", "title")
JSON_TARGET_FIELDS = (
    "kind",
    "target_date",
    "title",
    "description",
    *REPEAT_FIELDS,
)
JSON_TARGET_REQUIRED = ("target_date", "title")

TEMPLATE_CONFIG_DATA = {
    "events": [
        {
            "kind": "interval",
            "start_date": "2026-11-12",
            "num_days": 88,
            "title": "phone",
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


class ConfigError(Exception):
    """Raised when file-based event configuration is missing or inconsistent."""


def load_events_from_module(module):
    """Build interval and target domain.Event objects from the module.

    Legacy interval lists must be either all present or all absent.
    target_events is optional. Result order: interval events first, then
    target events. Raises ConfigError for invalid structure and
    domain.InvalidDateError for an invalid date string.
    """
    present = [name for name in INTERVAL_ATTRIBUTES if hasattr(module, name)]
    missing = [name for name in INTERVAL_ATTRIBUTES if name not in present]
    if present and missing:
        raise ConfigError(
            "Missing required config attributes: " + ", ".join(missing)
        )

    has_target_events = hasattr(module, TARGET_ATTRIBUTE)
    if not present and not has_target_events:
        raise ConfigError(
            "Missing required config attributes: "
            + ", ".join(INTERVAL_ATTRIBUTES)
            + f" (or {TARGET_ATTRIBUTE})"
        )

    events = []
    if present:
        events.extend(_load_interval_events(module))
    if has_target_events:
        events.extend(_load_target_events(getattr(module, TARGET_ATTRIBUTE)))
    return events


def _load_interval_events(module):
    lists = {name: getattr(module, name) for name in INTERVAL_ATTRIBUTES}
    try:
        counts = {name: len(values) for name, values in lists.items()}
    except TypeError as error:
        raise ConfigError(f"Config values must be lists: {error}") from None

    if len(set(counts.values())) > 1:
        lengths = ", ".join(
            f"{name}={count}" for name, count in counts.items()
        )
        raise ConfigError(f"Config lists must have equal length: {lengths}")

    events = []
    for index, (
        start_date_str,
        num_days,
        title,
        description,
    ) in enumerate(
        zip(
            lists["start_dates"],
            lists["num_days_list"],
            lists["titles"],
            lists["descriptions"],
        )
    ):
        try:
            events.append(
                domain.Event.interval(
                    title=title,
                    description=description,
                    start_date=domain.parse_date(start_date_str),
                    num_days=num_days,
                )
            )
        except ValueError as error:
            raise ConfigError(
                f"Invalid interval event at index {index}: {error}"
            ) from None
    return events


def load_events_from_file(path):
    """Load events from a ``.json`` or legacy ``.py`` config file."""
    path = Path(path)
    if not path.is_file():
        raise ConfigError(f"Config file not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".json":
        return load_events_from_json(path)
    if suffix == ".py":
        return load_events_from_py(path)

    raise ConfigError(
        f"Unsupported config file extension {suffix!r} for {path}: "
        "expected .json or .py"
    )


def _event_to_json(event):
    """Convert a domain.Event to the external JSON event object."""
    if event.kind == domain.EventKind.INTERVAL:
        data = {
            "kind": "interval",
            "start_date": event.start_date.isoformat(),
            "num_days": event.num_days,
            "title": event.title,
            "description": event.description,
        }
    else:
        data = {
            "kind": "target",
            "target_date": event.target_date.isoformat(),
            "title": event.title,
            "description": event.description,
        }

    if event.repeat is not None:
        data["repeat"] = event.repeat.value
        if event.repeat_interval != 1:
            data["repeat_interval"] = event.repeat_interval
        if event.repeat_until is not None:
            data["repeat_until"] = event.repeat_until.isoformat()
    return data


def events_to_json_data(events):
    """Serialize domain events to the external JSON config structure."""
    return {"events": [_event_to_json(event) for event in events]}


def save_events_to_json(path, events, append=False):
    """Write events to a JSON config file atomically.

    With append=True existing events are loaded and kept before the new
    events; an invalid existing file raises ConfigError and is not changed.
    """
    path = Path(path)
    all_events = []
    if append and path.exists():
        all_events.extend(load_events_from_json(path))
    all_events.extend(events)

    content = json.dumps(
        events_to_json_data(all_events), ensure_ascii=False, indent=2
    ) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    _write_text_atomic(path, content)


def create_template_config(path):
    """Create a JSON config from the built-in example without overwriting."""
    path = Path(path)
    if path.exists():
        raise ConfigError(f"Config file already exists: {path}")
    content = json.dumps(
        TEMPLATE_CONFIG_DATA, ensure_ascii=False, indent=2
    ) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    _write_text_atomic(path, content)
    return path


def _write_text_atomic(path, content):
    """Write UTF-8 text to path via a temporary file in the same directory."""
    directory = os.path.dirname(os.path.abspath(path))
    fd, temp_path = tempfile.mkstemp(
        dir=directory, prefix=".config_", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as config_file:
            config_file.write(content)
        os.replace(temp_path, path)
    except BaseException:
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        raise


def load_events_from_json(path):
    """Load and validate the external JSON config format."""
    path = Path(path)
    try:
        with path.open("r", encoding="utf-8") as config_file:
            data = json.load(config_file)
    except json.JSONDecodeError as error:
        raise ConfigError(
            f"Invalid JSON in {path}: {error.msg} "
            f"(line {error.lineno}, column {error.colno})"
        ) from None
    except (OSError, UnicodeError) as error:
        raise ConfigError(
            f"Cannot read JSON config {path}: {error}"
        ) from None

    if not isinstance(data, dict):
        raise ConfigError("Config root must be a JSON object")
    if "events" not in data:
        raise ConfigError("Config must contain an 'events' list")

    unknown_root_keys = sorted(set(data) - {"events"})
    if unknown_root_keys:
        raise ConfigError(
            "Unknown top-level config keys: " + ", ".join(unknown_root_keys)
        )

    raw_events = data["events"]
    if not isinstance(raw_events, list):
        raise ConfigError("'events' must be a list")

    return [
        _load_json_event(raw_event, index)
        for index, raw_event in enumerate(raw_events)
    ]


def _load_json_event(raw_event, index):
    if not isinstance(raw_event, dict):
        raise ConfigError(f"events[{index}] must be an object")
    if "kind" not in raw_event:
        raise ConfigError(f"events[{index}] missing required field: kind")

    kind = raw_event["kind"]
    if not isinstance(kind, str):
        raise ConfigError(f"events[{index}].kind must be a string")
    if kind == "interval":
        return _load_json_interval(raw_event, index)
    if kind == "target":
        return _load_json_target(raw_event, index)
    raise ConfigError(
        f"events[{index}].kind must be 'interval' or 'target', got {kind!r}"
    )


def _validate_json_fields(raw_event, index, allowed_fields, required_fields):
    missing_fields = [name for name in required_fields if name not in raw_event]
    if missing_fields:
        raise ConfigError(
            f"events[{index}] missing required fields: "
            + ", ".join(missing_fields)
        )

    unknown_fields = sorted(set(raw_event) - set(allowed_fields))
    if unknown_fields:
        raise ConfigError(
            f"events[{index}] has unknown fields: " + ", ".join(unknown_fields)
        )


def _validate_json_string(raw_event, index, field):
    value = raw_event[field]
    if not isinstance(value, str):
        raise ConfigError(
            f"events[{index}].{field} must be a string"
        )
    return value


def _parse_json_date(value, index, field):
    try:
        return domain.parse_date(value)
    except domain.InvalidDateError:
        raise ConfigError(
            f"events[{index}].{field}: invalid date {value!r} "
            "(expected YYYY-MM-DD)"
        ) from None


def _parse_repeat_options(raw_event, index):
    """Validate optional repeat fields and return Event kwargs."""
    if "repeat" not in raw_event:
        for field in ("repeat_interval", "repeat_until"):
            if field in raw_event:
                raise ConfigError(
                    f"events[{index}].{field} requires 'repeat'"
                )
        return {}

    repeat_value = raw_event["repeat"]
    if not isinstance(repeat_value, str):
        raise ConfigError(f"events[{index}].repeat must be a string")
    try:
        repeat = domain.RepeatPeriod(repeat_value)
    except ValueError:
        allowed = ", ".join(period.value for period in domain.RepeatPeriod)
        raise ConfigError(
            f"events[{index}].repeat must be one of {allowed}, "
            f"got {repeat_value!r}"
        ) from None

    repeat_interval = raw_event.get("repeat_interval", 1)
    if (
        not isinstance(repeat_interval, int)
        or isinstance(repeat_interval, bool)
        or repeat_interval < 1
    ):
        raise ConfigError(
            f"events[{index}].repeat_interval must be a positive integer"
        )

    repeat_until = None
    if "repeat_until" in raw_event:
        repeat_until_str = _validate_json_string(
            raw_event, index, "repeat_until"
        )
        repeat_until = _parse_json_date(
            repeat_until_str, index, "repeat_until"
        )

    return {
        "repeat": repeat,
        "repeat_interval": repeat_interval,
        "repeat_until": repeat_until,
    }


def _load_json_interval(raw_event, index):
    _validate_json_fields(
        raw_event, index, JSON_INTERVAL_FIELDS, JSON_INTERVAL_REQUIRED
    )
    start_date_str = _validate_json_string(raw_event, index, "start_date")
    title = _validate_json_string(raw_event, index, "title")
    description = raw_event.get("description", "")
    if not isinstance(description, str):
        raise ConfigError(f"events[{index}].description must be a string")

    num_days = raw_event["num_days"]
    if not isinstance(num_days, int) or isinstance(num_days, bool):
        raise ConfigError(
            f"events[{index}].num_days must be an integer (not bool)"
        )
    repeat_options = _parse_repeat_options(raw_event, index)

    try:
        return domain.Event.interval(
            title=title,
            description=description,
            start_date=_parse_json_date(start_date_str, index, "start_date"),
            num_days=num_days,
            **repeat_options,
        )
    except ValueError as error:
        raise ConfigError(f"events[{index}]: {error}") from None


def _load_json_target(raw_event, index):
    _validate_json_fields(
        raw_event, index, JSON_TARGET_FIELDS, JSON_TARGET_REQUIRED
    )
    target_date_str = _validate_json_string(raw_event, index, "target_date")
    title = _validate_json_string(raw_event, index, "title")
    description = raw_event.get("description", "")
    if not isinstance(description, str):
        raise ConfigError(f"events[{index}].description must be a string")
    repeat_options = _parse_repeat_options(raw_event, index)

    try:
        return domain.Event.target(
            title=title,
            description=description,
            target_date=_parse_json_date(target_date_str, index, "target_date"),
            **repeat_options,
        )
    except ValueError as error:
        raise ConfigError(f"events[{index}]: {error}") from None


def load_events_from_py(path):
    """Load events from a legacy Python config file by its path."""
    path = Path(path)
    if not path.is_file():
        raise ConfigError(f"Config file not found: {path}")
    spec = importlib.util.spec_from_file_location(
        f"_calc_config_{path.stem}", path
    )
    if spec is None or spec.loader is None:
        raise ConfigError(f"Cannot load Python config file: {path}")

    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as error:
        raise ConfigError(
            f"Failed to load Python config {path}: {error}"
        ) from None

    return load_events_from_module(module)


def _load_target_events(raw_target_events):
    if not isinstance(raw_target_events, (list, tuple)):
        raise ConfigError("target_events must be a list of dicts")

    events = []
    for index, item in enumerate(raw_target_events):
        if not isinstance(item, dict):
            raise ConfigError(f"target_events[{index}] must be a dict")

        missing_keys = [
            key for key in ("target_date", "title") if key not in item
        ]
        if missing_keys:
            raise ConfigError(
                f"target_events[{index}] missing required keys: "
                + ", ".join(missing_keys)
            )

        unknown_keys = sorted(set(item) - set(TARGET_ALLOWED_KEYS))
        if unknown_keys:
            raise ConfigError(
                f"target_events[{index}] has unknown keys: "
                + ", ".join(unknown_keys)
            )

        title = item["title"]
        description = item.get("description", "")
        if not isinstance(title, str):
            raise ConfigError(f"target_events[{index}].title must be a string")
        if not isinstance(description, str):
            raise ConfigError(
                f"target_events[{index}].description must be a string"
            )
        if not isinstance(item["target_date"], str):
            raise ConfigError(
                f"target_events[{index}].target_date must be a string"
            )

        events.append(
            domain.Event.target(
                title=title,
                description=description,
                target_date=domain.parse_date(item["target_date"]),
            )
        )
    return events
