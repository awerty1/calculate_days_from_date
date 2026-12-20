"""Load and validate event lists from a configuration module."""

import domain


REQUIRED_ATTRIBUTES = ("start_dates", "num_days_list", "titles", "descriptions")


class ConfigError(Exception):
    """Raised when file-based event configuration is missing or inconsistent."""


def load_events_from_module(module):
    """Build domain.Event objects from the module's event lists.

    Raises ConfigError when required attributes are missing or list lengths
    differ, and domain.InvalidDateError for an invalid start date.
    """
    missing = [
        name for name in REQUIRED_ATTRIBUTES if not hasattr(module, name)
    ]
    if missing:
        raise ConfigError(
            "Missing required config attributes: " + ", ".join(missing)
        )

    lists = {name: getattr(module, name) for name in REQUIRED_ATTRIBUTES}
    try:
        counts = {name: len(values) for name, values in lists.items()}
    except TypeError as error:
        raise ConfigError(f"Config values must be lists: {error}") from None

    if len(set(counts.values())) > 1:
        lengths = ", ".join(
            f"{name}={count}" for name, count in counts.items()
        )
        raise ConfigError(f"Config lists must have equal length: {lengths}")

    return [
        domain.Event(
            title=title,
            description=description,
            start_date=domain.parse_date(start_date_str),
            num_days=num_days,
        )
        for start_date_str, num_days, title, description in zip(
            lists["start_dates"],
            lists["num_days_list"],
            lists["titles"],
            lists["descriptions"],
        )
    ]
