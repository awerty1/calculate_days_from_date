from colorama import init
init(autoreset=True)

import sys
from datetime import date

import cli
import config_loader
import domain
import file_utils
from input_utils import input_manual
from messages import MessageFormatter


def select_mode(msg):
    """Ask for an input mode until M, F or Q is entered; returns it uppercase."""
    print(msg.manual_input_warning())
    while True:
        raw_choice = input(msg.mode_selection_prompt()).strip()
        choice = raw_choice.upper()
        if choice in ("M", "F", "Q"):
            return choice
        print(msg.invalid_input(raw_choice))


def collect_events(mode, config_path=None):
    """Return events for the selected mode, or None if the user quits."""
    if mode == "M":
        return input_manual()
    if mode == "F":
        path = config_path if config_path is not None else cli.find_default_config()
        return config_loader.load_events_from_file(path)
    return None


def render_and_save(events, today, msg, history_dir=None):
    """Calculate results, write the report file and print console blocks."""
    results = domain.calculate_events(events, today)
    content = msg.file_report(results)
    base_dir = cli.default_history_dir() if history_dir is None else history_dir
    output_filename = file_utils.create_output_filename(today, base_dir=base_dir)
    file_utils.write_report(output_filename, content)
    for result in results:
        print(msg.console_event_block(result))


def main(today=None, config_path=None, history_dir=None):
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

        events = collect_events(mode, config_path=config_path)
        if events is None:
            print(msg.exiting())
            return 0, False

        render_and_save(events, today, msg, history_dir=history_dir)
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


def run_cli(today=None, config_path=None, history_dir=None):
    """Run the CLI and pause for Enter only after a report is rendered."""
    exit_code, wait_for_enter = main(
        today=today, config_path=config_path, history_dir=history_dir
    )
    if wait_for_enter:
        try:
            input(MessageFormatter().exit_prompt())
        except (KeyboardInterrupt, EOFError):
            pass
    return exit_code


if __name__ == '__main__':
    sys.exit(cli.run())
