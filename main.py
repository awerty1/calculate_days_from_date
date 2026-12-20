from colorama import init
init(autoreset=True)

from datetime import date

import config_loader
import date_calculation
import domain
import file_utils
from input_utils import input_manual
from messages import MessageFormatter


def select_mode(msg):
    """Ask for an input mode until M, F or Q is entered; returns it uppercase."""
    input_choice = ""
    while input_choice.upper() not in ["M", "F", "Q"]:
        print(msg.manual_input_warning())
        input_choice = input(msg.mode_selection_prompt())
    return input_choice.upper()


def collect_events(mode):
    """Return events for the selected mode, or None if the user quits."""
    if mode == "M":
        return input_manual()
    if mode == "F":
        return config_loader.load_events_from_module(date_calculation)
    return None


def render_and_save(events, today, msg):
    """Calculate results, write the report file and print console blocks."""
    results = domain.calculate_events(events, today)
    output_filename = file_utils.create_output_filename(today)
    file_utils.write_report(output_filename, msg.file_report(results))
    for result in results:
        print(msg.console_event_block(result))


def main(today=None):
    """Run one CLI scenario; returns None."""
    msg = MessageFormatter()
    if today is None:
        today = date.today()

    mode = select_mode(msg)
    if mode == "Q":
        print(msg.exiting())
        return

    if mode == "M":
        print(msg.manual_mode_notice())

    try:
        events = collect_events(mode)
    except config_loader.ConfigError as error:
        print(msg.config_error(error))
        return
    except domain.InvalidDateError as error:
        print(msg.invalid_date_format(error.date_str))
        return

    if events is None:
        print(msg.exiting())
        return

    try:
        render_and_save(events, today, msg)
    except domain.DateOverflowError as error:
        print(msg.date_overflow(error.start_date))
        return


if __name__ == '__main__':
    main()
    input(MessageFormatter().exit_prompt())
