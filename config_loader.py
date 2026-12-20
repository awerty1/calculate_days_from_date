"""Load and validate event lists from a configuration module."""

import domain


INTERVAL_ATTRIBUTES = ("start_dates", "num_days_list", "titles", "descriptions")
TARGET_ATTRIBUTE = "target_events"
TARGET_ALLOWED_KEYS = ("target_date", "title", "description")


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
