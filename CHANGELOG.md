# Changelog

All notable changes to CalcDays are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-26

First public release.

### Added

- Offline CLI for payment, deadline and target-date calculations.
- Interval events (`start_date + num_days`, including negative `num_days`) and explicit target-date events.
- JSON config format with repeating events (`daily`, `weekly`, `monthly`, `quarterly`, `yearly`,
  optional `repeat_interval` and `repeat_until`) and month-end/leap-day clamping.
- Legacy Python config support (`date_calculation.py` and `date_calculation_example.py`).
- Interactive manual input for interval and target events, with optional saving to a JSON config.
- Formatted console and text-file reports with numbered blocks, aligned headers, wrapped descriptions
  and a `Repeats: ...` line for repeating events.
- Calendar export to iCalendar (`.ics`) with all-day events, `RRULE`, reminders (`--remind-days`,
  default `5,0`), stable `UID` values and interactive export prompt (or immediate export via `--ics PATH`).
- Deterministic report history (`<app_dir>/Dates_from_history/YYYY-MM-DD/`), configurable with
  `--history-dir`, and per-run UTF-8 logging under `<app_dir>/logs/`.
- Python package `calcdays` with console script `calcdays` (`pipx install` supported from a checkout or
  GitHub; PyPI publication planned later).
- PyInstaller builds for Windows, Linux and macOS with GitHub Releases, SHA256 checksums, and wheel/sdist
  packages.

[0.1.0]: https://github.com/awerty1/calculate_days_from_date/releases/tag/v0.1.0
