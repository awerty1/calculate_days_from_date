"""Compatibility entry point for running CalcDays from a source checkout."""

from calcdays.cli import run


if __name__ == "__main__":
    raise SystemExit(run())
