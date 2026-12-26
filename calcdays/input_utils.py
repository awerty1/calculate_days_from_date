from pathlib import Path

from . import domain
from .messages import MessageFormatter

_msg = MessageFormatter()


def _input_date_list(prompt):
    """Prompt for a comma-separated list of dates, or return None on Q."""
    while True:
        raw_input = input(prompt)

        if raw_input.strip().upper() == "Q":
            return None

        date_strings = [date_str.strip() for date_str in raw_input.split(",")]
        try:
            parsed_dates = [domain.parse_date(date_str) for date_str in date_strings]
        except domain.InvalidDateError as error:
            print(_msg.invalid_manual_date(error.date_str))
            continue

        return [parsed_date.isoformat() for parsed_date in parsed_dates]


def input_start_date():
    """Prompt for a comma-separated list of start dates, or None on Q."""
    return _input_date_list(_msg.input_start_date_prompt())


def input_target_dates():
    """Prompt for a comma-separated list of target dates, or None on Q."""
    return _input_date_list(_msg.input_target_date_prompt())


def input_num_days():
    """Prompt for a comma-separated list of integers, or return None on Q."""
    while True:
        num_days_input = input(_msg.input_num_days_prompt())

        if num_days_input.strip().upper() == "Q":
            return None

        try:
            return [int(days.strip()) for days in num_days_input.split(",")]
        except ValueError as error:
            print(_msg.invalid_num_days(error))


def input_titles():
    """Prompt for a comma-separated list of non-empty titles, or None on Q."""
    while True:
        titles_input = input(_msg.input_titles_prompt())

        if titles_input.strip().upper() == "Q":
            return None

        titles = [title.strip() for title in titles_input.split(",")]
        if all(titles):
            return titles

        print(_msg.invalid_titles(titles))


def input_descriptions():
    """Prompt for a comma-separated list of descriptions, or None on Q."""
    descriptions_input = input(_msg.input_descriptions_prompt())

    if descriptions_input.strip().upper() == "Q":
        return None

    return [desc.strip() for desc in descriptions_input.split(",")]


def _input_event_kind():
    """Prompt for event type: I, T or Q (returns uppercase choice)."""
    while True:
        raw_choice = input(_msg.event_kind_prompt()).strip()
        choice = raw_choice.upper()
        if choice in ("I", "T", "Q"):
            return choice
        print(_msg.invalid_event_kind(raw_choice))


def _input_interval_events():
    while True:
        start_dates = input_start_date()
        if start_dates is None:
            return None

        num_days = input_num_days()
        if num_days is None:
            return None

        titles = input_titles()
        if titles is None:
            return None

        descriptions = input_descriptions()
        if descriptions is None:
            return None

        if len(start_dates) == len(num_days) == len(titles) == len(descriptions):
            return [
                domain.Event.interval(
                    title=title,
                    description=description,
                    start_date=domain.parse_date(start_date_str),
                    num_days=num_day,
                )
                for start_date_str, num_day, title, description in zip(
                    start_dates, num_days, titles, descriptions
                )
            ]

        print(
            _msg.invalid_list_lengths(
                len(start_dates), len(num_days), len(titles), len(descriptions)
            )
        )
        print(_msg.manual_quit_hint())


def _input_target_events():
    while True:
        target_dates = input_target_dates()
        if target_dates is None:
            return None

        titles = input_titles()
        if titles is None:
            return None

        descriptions = input_descriptions()
        if descriptions is None:
            return None

        if len(target_dates) == len(titles) == len(descriptions):
            return [
                domain.Event.target(
                    title=title,
                    description=description,
                    target_date=domain.parse_date(target_date_str),
                )
                for target_date_str, title, description in zip(
                    target_dates, titles, descriptions
                )
            ]

        print(
            _msg.invalid_target_list_lengths(
                len(target_dates), len(titles), len(descriptions)
            )
        )
        print(_msg.manual_quit_hint())


def input_manual():
    """Collect manual input and return a list of Events, or None on Q."""
    print(_msg.manual_quit_hint())
    kind_choice = _input_event_kind()
    if kind_choice == "Q":
        return None
    if kind_choice == "I":
        return _input_interval_events()
    return _input_target_events()


def input_save_manual_config():
    """Ask whether to save manual events to JSON; returns Y or N."""
    while True:
        raw_choice = input(_msg.save_manual_config_prompt()).strip()
        choice = raw_choice.upper()
        if choice in ("Y", "N"):
            return choice
        if not raw_choice:
            return "N"
        print(_msg.invalid_yes_no(raw_choice))


def input_create_template_config(base_dir):
    """Ask whether to create a config template; returns Y or N."""
    while True:
        raw_choice = input(_msg.create_template_config_prompt(base_dir)).strip()
        choice = raw_choice.upper()
        if choice in ("Y", "N"):
            return choice
        if not raw_choice:
            return "N"
        print(_msg.invalid_yes_no(raw_choice))


def input_config_path(default_path):
    """Ask for a JSON config path; empty uses default, Q skips saving.

    A path without an extension gets '.json' appended. Paths with another
    extension are rejected and the prompt is repeated.
    """
    while True:
        raw_path = input(_msg.config_path_prompt(default_path)).strip()
        if raw_path.upper() == "Q":
            return None
        if not raw_path:
            return Path(default_path)
        path = Path(raw_path).expanduser()
        if not path.suffix:
            return path.with_name(path.name + ".json")
        if path.suffix.lower() == ".json":
            return path
        print(_msg.invalid_config_path(path))


def input_export_ics():
    """Ask whether to export upcoming events to .ics; returns Y or N."""
    while True:
        raw_choice = input(_msg.export_ics_prompt()).strip()
        choice = raw_choice.upper()
        if choice in ("Y", "N"):
            return choice
        if not raw_choice:
            return "N"
        print(_msg.invalid_yes_no(raw_choice))


def input_ics_path(default_path):
    """Ask for an .ics path; empty uses default, Q skips export.

    Relative paths are resolved against the directory containing
    default_path (normally <app_dir>/ics). A path without an extension gets
    '.ics' appended; paths with another extension are rejected and the prompt
    is repeated.
    """
    default_path = Path(default_path)
    default_dir = default_path.parent
    while True:
        raw_path = input(_msg.ics_path_prompt(default_path)).strip()
        if raw_path.upper() == "Q":
            return None
        if not raw_path:
            return default_path
        entered = Path(raw_path).expanduser()
        path = entered if entered.is_absolute() else default_dir / entered
        last_part = raw_path.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]
        is_directory = (
            path.is_dir()
            or raw_path.endswith(("/", "\\"))
            or last_part in (".", "..")
        )
        if is_directory:
            return path / "calendar.ics"
        if not path.suffix:
            return path.with_name(path.name + ".ics")
        if path.suffix.lower() == ".ics":
            return path
        print(_msg.invalid_ics_path(path))


def input_existing_ics_action(path):
    """Ask what to do with an existing .ics file: O or Q."""
    while True:
        raw_choice = input(_msg.existing_ics_prompt(path)).strip()
        choice = raw_choice.upper()
        if choice in ("O", "Q"):
            return choice
        print(_msg.invalid_ics_action(raw_choice))


def input_existing_config_action(path):
    """Ask what to do with an existing config: A, O or Q."""
    while True:
        raw_choice = input(_msg.existing_config_prompt(path)).strip()
        choice = raw_choice.upper()
        if choice in ("A", "O", "Q"):
            return choice
        print(_msg.invalid_config_action(raw_choice))
