import domain
from messages import MessageFormatter

_msg = MessageFormatter()


def input_start_date():
    """Prompt for a comma-separated list of dates, or return None on Q."""
    while True:
        start_date_input = input(_msg.input_start_date_prompt())

        if start_date_input.strip().upper() == "Q":
            return None

        start_dates = [date_str.strip() for date_str in start_date_input.split(",")]
        try:
            parsed_dates = [domain.parse_date(date_str) for date_str in start_dates]
        except domain.InvalidDateError as error:
            print(_msg.invalid_manual_date(error.date_str))
            continue

        return [parsed_date.isoformat() for parsed_date in parsed_dates]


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


def input_manual():
    """Collect manual input and return a list of Events, or None on Q."""
    while True:
        print(_msg.manual_quit_hint())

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
                domain.Event(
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
