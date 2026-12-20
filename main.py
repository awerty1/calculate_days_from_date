from colorama import init
init(autoreset=True)

import sys
from datetime import date

import config_loader
import date_calculation
import domain
import file_utils
from input_utils import input_manual
from messages import MessageFormatter


def select_mode(msg):
    """Ask for an input mode until M, F or Q is entered; returns it uppercase."""
    print(msg.manual_input_warning())
    while True:
        choice = input(msg.mode_selection_prompt()).strip().upper()
        if choice in ("M", "F", "Q"):
            return choice
        print(msg.invalid_input(choice))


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
    content = msg.file_report(results)
    output_filename = file_utils.create_output_filename(today)
    file_utils.write_report(output_filename, content)
    for result in results:
        print(msg.console_event_block(result))


def main(today=None):
    """Run one CLI scenario.

    Returns a tuple ``(exit_code, wait_for_enter)``: ``(0, True)`` after a
    rendered report, ``(0, False)`` after a clean exit and ``(1, False)`` on
    an error or interrupted input.
    """
    msg = MessageFormatter()
    if today is None:
        today = date.today()

    try:
        mode = select_mode(msg)
        if mode == "Q":
            print(msg.exiting())
            return 0, False

        if mode == "M":
            print(msg.manual_mode_notice())

        events = collect_events(mode)
        if events is None:
            print(msg.exiting())
            return 0, False

        render_and_save(events, today, msg)
        return 0, True
    except (KeyboardInterrupt, EOFError):
        print(msg.input_interrupted())
        return 1, False
    except config_loader.ConfigError as error:
        print(msg.config_error(error))
        return 1, False
    except domain.InvalidDateError as error:
        print(msg.invalid_date_format(error.date_str))
        return 1, False
    except domain.DateOverflowError as error:
        print(msg.date_overflow(error.start_date))
        return 1, False
    except OSError as error:
        print(msg.file_error(error))
        return 1, False


def run_cli(today=None):
    """Run the CLI and pause for Enter only after a report is rendered."""
    exit_code, wait_for_enter = main(today=today)
    if wait_for_enter:
        try:
            input(MessageFormatter().exit_prompt())
        except (KeyboardInterrupt, EOFError):
            pass
    return exit_code


if __name__ == '__main__':
    sys.exit(run_cli())
