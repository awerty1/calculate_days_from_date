"""Command-line argument parsing and application paths."""

import argparse
import sys
from pathlib import Path

from . import config_loader
from . import ics


DEFAULT_CONFIG_JSON = "date_calculation.json"
LEGACY_CONFIG_PY = "date_calculation.py"
EXAMPLE_CONFIG_JSON = "date_calculation_example.json"
DEFAULT_HISTORY_DIR = "Dates_from_history"
DEFAULT_ICS_DIR = "ics"
DEFAULT_ICS_FILENAME = "calendar.ics"


def default_app_dir():
    """Return the exe directory (frozen), project root, or current directory."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    project_root = Path(__file__).resolve().parent.parent
    if (project_root / "pyproject.toml").is_file():
        return project_root
    return Path.cwd()


def default_history_dir():
    """Return the default base directory for report history."""
    return default_app_dir() / DEFAULT_HISTORY_DIR


def default_ics_path():
    """Return the default .ics calendar file path."""
    return default_app_dir() / DEFAULT_ICS_DIR / DEFAULT_ICS_FILENAME


class MissingDefaultConfigError(config_loader.ConfigError):
    """Raised when no default config file exists in the app directory."""

    def __init__(self, base):
        self.base = Path(base)
        super().__init__(
            f"Config file not found in {self.base}: expected "
            f"{DEFAULT_CONFIG_JSON} or {LEGACY_CONFIG_PY}. Create "
            f"{DEFAULT_CONFIG_JSON} there, pass --config PATH "
            f"(for example, --config {EXAMPLE_CONFIG_JSON}), or choose M "
            f"for manual input."
        )


def find_default_config(base_dir=None):
    """Find the default config: JSON first, then legacy Python config."""
    base = Path(base_dir) if base_dir is not None else default_app_dir()
    json_path = base / DEFAULT_CONFIG_JSON
    if json_path.is_file():
        return json_path

    py_path = base / LEGACY_CONFIG_PY
    if py_path.is_file():
        return py_path

    raise MissingDefaultConfigError(base)


def _parse_remind_days_argument(value):
    try:
        return ics.parse_remind_days(value)
    except ics.RemindDaysError as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def build_parser():
    parser = argparse.ArgumentParser(
        prog="calcdays",
        description="Calculate days until or since event dates.",
        epilog=(
            "First run:\n"
            "  calcdays                                    # choose M for manual input\n"
            "  calcdays --config date_calculation_example.json\n"
            "\n"
            "Without --config, file mode (F) looks for date_calculation.json, then\n"
            "date_calculation.py in the app folder (next to the executable, project\n"
            "root, or current folder for pip-installed calcdays). Manual input needs\n"
            "no files and can optionally save events to date_calculation.json.\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help=(
            "Path to a .json or legacy .py config file. "
            "Default: date_calculation.json, then date_calculation.py "
            "next to the exe/project."
        ),
    )
    parser.add_argument(
        "--history-dir",
        type=Path,
        default=None,
        help=(
            "Base directory for report history "
            "(default: Dates_from_history in exe/project folder)."
        ),
    )
    parser.add_argument(
        "--ics",
        type=Path,
        default=None,
        metavar="PATH",
        help=(
            "Export upcoming events to an iCalendar (.ics) file at PATH "
            "without prompting (otherwise the program asks after the report)."
        ),
    )
    parser.add_argument(
        "--remind-days",
        type=_parse_remind_days_argument,
        default=ics.DEFAULT_REMIND_DAYS,
        metavar="DAYS",
        help=(
            "Comma-separated reminder days before each event for --ics "
            "(default: 5,0)."
        ),
    )
    return parser


def parse_args(argv=None):
    return build_parser().parse_args(argv)


def run(argv=None, today=None):
    """Parse CLI arguments and execute the application."""
    args = parse_args(argv)
    from . import main as main_module

    return main_module.run_cli(
        today=today,
        config_path=args.config,
        history_dir=args.history_dir,
        ics_path=args.ics,
        remind_days=args.remind_days,
    )


if __name__ == "__main__":
    sys.exit(run())
