from colorama import init
init(autoreset=True)

import sys
from datetime import date

from . import cli
from . import config_loader
from . import domain
from . import file_utils
from . import input_utils
from . import logging_config
from .messages import MessageFormatter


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
        return input_utils.input_manual()
    if mode == "F":
        path = config_path if config_path is not None else cli.find_default_config()
        logging_config.get_logger().info("Config file: %s", path)
        return config_loader.load_events_from_file(path)
    return None


def maybe_save_manual_config(events, msg):
    """Optionally save manual events to JSON; return True on save error."""
    logger = logging_config.get_logger()
    if input_utils.input_save_manual_config() == "N":
        logger.info("Manual config save skipped")
        return False

    default_path = cli.default_app_dir() / cli.DEFAULT_CONFIG_JSON
    path = input_utils.input_config_path(default_path)
    if path is None:
        logger.info("Manual config save cancelled")
        return False

    append = False
    if path.exists():
        action = input_utils.input_existing_config_action(path)
        if action == "Q":
            logger.info("Manual config save cancelled: %s", path)
            return False
        append = action == "A"

    try:
        config_loader.save_events_to_json(path, events, append=append)
    except (config_loader.ConfigError, OSError) as error:
        logger.error("Config save error: %s", error)
        print(msg.config_save_error(error))
        return True

    logger.info("Manual events saved to config: %s", path)
    print(msg.manual_config_saved(path))
    return False


def render_and_save(events, today, msg, history_dir=None):
    """Calculate results, write the report file and print console blocks."""
    results = domain.calculate_events(events, today)
    block_width = msg.report_block_width(results)
    content = msg.file_report(results, width=block_width)
    base_dir = cli.default_history_dir() if history_dir is None else history_dir
    output_filename = file_utils.create_output_filename(today, base_dir=base_dir)
    file_utils.write_report(output_filename, content)
    logging_config.get_logger().info("Report saved: %s", output_filename)
    total = len(results)
    for index, result in enumerate(results, start=1):
        print(
            msg.console_event_block(
                result, index=index, total=total, width=block_width
            )
        )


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
        logger = logging_config.configure_logging(today)
    except OSError:
        logger = logging_config.get_logger()

    logger.info("Application start: calculation date %s", today.isoformat())
    try:
        mode = select_mode(msg)
        logger.info("Mode selected: %s", mode)
        if mode == "Q":
            logger.info("Exit: user chose Q at mode selection")
            print(msg.exiting())
            return 0, False

        if mode == "M":
            print(msg.manual_mode_notice())

        events = collect_events(mode, config_path=config_path)
        if events is None:
            logger.info("Exit: user chose Q during input")
            print(msg.exiting())
            return 0, False

        logger.info("Events collected: %d", len(events))
        save_failed = False
        if mode == "M" and events:
            save_failed = maybe_save_manual_config(events, msg)
        render_and_save(events, today, msg, history_dir=history_dir)
        logger.info("Completed: report generated")
        return (1 if save_failed else 0), True
    except (KeyboardInterrupt, EOFError) as error:
        logger.warning("Input interrupted: %s", type(error).__name__)
        print(msg.input_interrupted())
        return 1, False
    except config_loader.ConfigError as error:
        logger.error("Config error: %s", error)
        print(msg.config_error(error))
        return 1, False
    except domain.InvalidDateError as error:
        logger.error("Invalid date format: %s", error.date_str)
        print(msg.invalid_date_format(error.date_str))
        return 1, False
    except domain.DateOverflowError as error:
        logger.error("Date overflow: %s", error.start_date)
        print(msg.date_overflow(error.start_date))
        return 1, False
    except OSError as error:
        logger.error("File error: %s", error)
        print(msg.file_error(error))
        return 1, False
    finally:
        logging_config.close_logging()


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
