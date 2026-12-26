# CalcDays

[![Tests](https://github.com/awerty1/calculate_days_from_date/actions/workflows/tests.yml/badge.svg)](https://github.com/awerty1/calculate_days_from_date/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/awerty1/calculate_days_from_date)](https://github.com/awerty1/calculate_days_from_date/releases)
[![License: MIT](https://img.shields.io/github/license/awerty1/calculate_days_from_date)](LICENSE)

CalcDays is an offline command-line tool to calculate payment dates, deadlines and the number of
days remaining. Reports are printed to the console and saved as text files, and upcoming events can
be exported to an iCalendar (`.ics`) file.

## Descriptions
Sometimes you need to calculate the number of days to pay for a particular service.
This can be done with this script to find out the exact date.
You can also set negative numbers from the current date.

Events can be defined in two ways:
- **Interval** (`kind: "interval"`): a start date plus a number of days (`start_date + num_days`).
  The program shows the resulting payment date, how many days have passed since the start date and
  how many days are left until or have passed after that payment date.
- **Target** (`kind: "target"`): an explicit target date (`target_date`). The program shows how many
  days are left until the date or have passed after it, without a start date or number of days.

Events can be entered manually (`M`, with a choice of `I` for interval or `T` for target) or loaded
from a JSON config file / legacy Python config file (`F`). The formatted report is printed to the
console and written to a text file. After manual input you can optionally save the entered events to
a JSON config; source files are never modified without asking. After the report the program asks
whether to export upcoming events to an iCalendar (`.ics`) file for calendar apps (default path:
`<app_dir>/ics/calendar.ics`); passing `--ics PATH` exports immediately without the prompt.

If the report contains more than one event, each event header includes its number in the format
`[N/M] title` (for example `[1/2] phone`; the number is yellow in the console only). A single event
is shown without a number. In email notifications, events keep their original numbers from the full
report.

All event blocks in one report share the same width: the default is 80 characters (expanded for the
longest `[N/M] title` if needed, with at least 3 `#` on each side), so the `#` borders line up across
events. Titles are stripped of outer spaces. Descriptions are wrapped on words to the block width
(continuation lines align under the text after `Description: `), explicit line breaks in a
description are preserved, and sentences start on a new line; the report file uses the same layout
without colors, and an empty description is shown as `NONE`.

## Quick start

```bash
# from an unpacked release archive or repository checkout (includes example configs):
calcdays --config date_calculation_example.json

# or put your own events in date_calculation.json next to the executable/project root:
calcdays
```

Choose `F` to load events from the config (or `M` for manual input). After the report, answer `Y`
to export upcoming events to `.ics` (press Enter to accept `<app_dir>/ics/calendar.ics`).
See [Demo output](#demo-output) for example reports.

No config file yet? Run `calcdays` and choose `F` — CalcDays offers to create
`date_calculation.json` from the example template; press `Y`, edit the events in that file, and run
the program again (`F` loads it automatically, or pass `--config path/to/file.json`). You can also
choose `M` — manual input needs no files, and after entering events you can optionally save them to
`date_calculation.json` in the program folder. Release archives and the repository also include
`date_calculation_example.json` and `date_calculation_example.py` as ready-made examples.

## HOW TO USE

The program runs on Windows, Linux and macOS with Python 3.11+ (tested on Python 3.13).
Only `colorama` is needed at runtime (`requirements.txt`).

### Download a prebuilt binary (GitHub Releases)

Prebuilt archives are published on the
[Releases](https://github.com/awerty1/calculate_days_from_date/releases) page:

- `calcdays-vX.Y.Z-windows-x64.zip` — `calcdays.exe`
- `calcdays-vX.Y.Z-linux-x64.zip` — `calcdays`
- `calcdays-vX.Y.Z-macos.zip` — `calcdays`

Unpack the archive and run `calcdays.exe` (Windows) or `./calcdays` (Linux/macOS; if needed, make it
executable with `chmod +x calcdays`). The archive also
contains `Readme.md`, `LICENSE` and the `date_calculation_example.json`/`.py` configs. SHA256
checksums are available in `SHA256SUMS.txt` on the same release page.

### Install as a command

Until the package is published on PyPI, install it from a checkout or directly from GitHub with
`pipx`:

```bash
pipx install .
# or
pipx install git+https://github.com/awerty1/calculate_days_from_date
```

Then run `calcdays` from anywhere:

```bash
calcdays
calcdays --config date_calculation_example.json
calcdays --config date_calculation_example.json --history-dir reports
calcdays --config date_calculation_example.json --ics calendar.ics
```

### Run from source

Windows:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe -m calcdays
# compatibility entry point (same behavior)
.venv\Scripts\python.exe main.py
```

Linux / macOS (with `.venv` activated):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .   # optional, enables the `calcdays` command
python -m calcdays
# or
python main.py
```

You can also pass config and history options directly:

```powershell
# Windows
.venv\Scripts\python.exe -m calcdays --config date_calculation_example.json
.venv\Scripts\python.exe -m calcdays --config date_calculation_example.json --history-dir reports
```

```bash
# Linux / macOS (with .venv activated)
python -m calcdays --config date_calculation_example.json
python -m calcdays --config date_calculation_example.json --history-dir reports
```

Then choose a mode in the main menu:
- `M` — manual input; after choosing it, select the event type: `I` (interval) or `T` (target).
- `F` — read events from a config file.
- `Q` — exit immediately (available in the main menu and at manual prompts).

Reports are saved as `<base_dir>/YYYY-MM-DD/output_YYYY-MM-DD[_N].txt`. By default `<base_dir>` is
`Dates_from_history` in the folder containing the executable (for the built exe) or the project root
(when run as a script). `--history-dir PATH` replaces `Dates_from_history`, so reports are written
to `PATH/YYYY-MM-DD/output_YYYY-MM-DD[_N].txt`.

When `--config` is not passed, file mode searches the app folder (next to the executable, project
root for a checkout, or the current folder for a pip-installed `calcdays`):
1. `date_calculation.json` — used if present;
2. `date_calculation.py` — legacy fallback if the JSON config is absent;
3. otherwise CalcDays offers to create `date_calculation.json` from the built-in example template
   (`Y` creates the file and exits with instructions; `N` or Enter shows the `Config error` with
   hints to pass `--config` or choose `M`). An explicit `--config PATH` that does not exist reports
   an error and never creates files.

If `date_calculation.json` exists but contains invalid JSON or an invalid schema, the program reports
a `Config error` and does not fall back to `date_calculation.py`.

## Config file format

### JSON config

JSON config (`date_calculation.json` or the file passed via `--config`) uses the schema
`{"events": [...]}` (see `date_calculation_example.json`):

```json
{
  "events": [
    {
      "kind": "interval",
      "start_date": "2026-11-12",
      "num_days": 88,
      "title": "phone",
      "description": "Payment for my phone."
    },
    {
      "kind": "target",
      "target_date": "2027-01-15",
      "title": "Meter verification",
      "description": "Time before meter verification"
    }
  ]
}
```

Rules:
- The root must be a JSON object containing only the `events` list.
- Every event object requires `kind`: `"interval"` or `"target"`.
- `interval` requires `start_date` (`YYYY-MM-DD`), `num_days` (integer, negative values are allowed)
  and `title`; `description` is optional and defaults to `""`.
- `target` requires `target_date` (`YYYY-MM-DD`) and `title`; `description` is optional and defaults
  to `""`.
- Dates must use the strict `YYYY-MM-DD` format. Unknown fields, missing required fields and wrong
  types are reported as config errors with the event index and field name.

#### Repeating events

Both `interval` and `target` events accept optional recurrence fields:

```json
{
  "kind": "target",
  "target_date": "2026-01-31",
  "title": "rent",
  "description": "Monthly rent payment.",
  "repeat": "monthly",
  "repeat_interval": 1,
  "repeat_until": "2027-12-31"
}
```

- `repeat` — recurrence period: `daily`, `weekly`, `monthly`, `quarterly` or `yearly`.
- `repeat_interval` — optional positive integer, default `1` (for example, `"repeat": "monthly",
  "repeat_interval": 2` means every 2 months).
- `repeat_until` — optional last allowed target date (inclusive).
- Events without `repeat` are one-time events; `repeat_interval`/`repeat_until` without `repeat` are
  rejected by config validation.
- The recurrence anchor is the payment date for `interval` events (`start_date + num_days`) or the
  target date for `target` events. For `interval` events each occurrence's start date is
  `occurrence date − num_days`.
- Occurrences are calculated from the original anchor, so month-end dates do not drift:
  `2026-01-31` with `monthly` gives `2026-01-31`, `2026-02-28`, `2026-03-31`, `2026-04-30`, etc.
  Leap days are clamped in non-leap years (`2024-02-29` → `2025-02-28` → `2028-02-29`).
- The report shows the nearest occurrence on or after today (or the last occurrence if
  `repeat_until` has already passed, as a passed event) and a `Repeats: ...` line.
- Repeating events are configured in JSON only; manual input and the legacy `.py` format create
  one-time events.

### Legacy Python config

The legacy Python format is still supported (`date_calculation_example.py`):

```python
start_dates = ["2025-07-30", "2025-09-03"]
num_days_list = [88, 3]
titles = ["internet", "phone"]
descriptions = ["Payment for home internet service", "Mobile phone subscription fee"]

target_events = [
    {
        "target_date": "2027-01-15",
        "title": "Meter verification",
        "description": "Time before meter verification",
    },
]
```

Rules:
- `start_dates`, `num_days_list`, `titles` and `descriptions` must be present together and have equal
  length; they define interval events.
- `target_events` is optional: a list of dicts with required `target_date`, `title` and optional
  `description`.
- Interval events are reported first, followed by target events.
- The legacy format does not support repeating events (use the JSON config for repeats).

### Saving manual input to JSON

After successful manual input the program asks `Save these events to the JSON config? (Y/N):`
(empty input means `N`). If you answer `Y`:

- enter a JSON path (empty input uses `<app_dir>/date_calculation.json`, `Q` skips saving; a path
  without an extension gets `.json` appended, and paths with another extension are rejected and
  re-prompted);
- if the file already exists, choose `A` (append to existing events), `O` (overwrite) or `Q` (cancel);
- append validates the existing JSON first and leaves the file unchanged on error;
- the saved file uses the same schema as the JSON config above and can be loaded with `F`;
- `--config PATH` does not change the default save path; enter a custom path explicitly to save
  somewhere else;
- if saving fails, a `Config save error` message is shown and logged, the report is still generated,
  and the exit code is 1.

## Calendar export (.ics)

After the report the program asks `Export upcoming events to .ics calendar? (Y/N):` (empty input
means `N`). If you answer `Y`, it asks for the `.ics` file path; empty input uses
`<app_dir>/ics/calendar.ics` (the `ics` folder is created automatically), `Q` skips the export, a
path without an extension gets `.ics` appended, and paths with another extension are rejected and
re-prompted. Relative paths (including a bare file name such as `my.ics`) are resolved inside
`<app_dir>/ics`, not the current working directory; absolute paths are used as entered. If the target
file already exists, the program asks `Overwrite (O) or cancel ('Q')?` before replacing it.
`<app_dir>` is the folder next to the executable or the project root. Parent folders are created
automatically.

Pass `--ics PATH` to export immediately without the interactive prompt (useful for scripts and
schedulers). `PATH` is a file path, not a directory; without `--ics`, the calendar is created only if
you confirm the prompt.

```bash
calcdays --config date_calculation_example.json
# answer Y, press Enter for <app_dir>/ics/calendar.ics

calcdays --config date_calculation_example.json --ics calendar.ics
calcdays --config calendar.json --ics reports/calendar.ics --remind-days 7,3,1,0
```

- All events are all-day (`VALUE=DATE`): `DTSTART` is the payment/target date and `DTEND` is the next
  day.
- `SUMMARY` is the event title and `DESCRIPTION` is the event description, with RFC 5545 escaping.
  The file is UTF-8 with CRLF line endings; long lines are folded at 75 octets without splitting
  multi-byte characters.
- Repeating events get an `RRULE`: `daily` → `FREQ=DAILY`, `weekly` → `FREQ=WEEKLY`,
  `monthly` → `FREQ=MONTHLY`, `quarterly` → `FREQ=MONTHLY` with `INTERVAL = repeat_interval × 3`,
  `yearly` → `FREQ=YEARLY`. `INTERVAL` is included when it differs from 1, and `UNTIL=YYYYMMDD` is
  added when `repeat_until` is set. For a repeating event `DTSTART` is the original anchor date.
- For monthly/quarterly anchors on day 31, `BYMONTHDAY=-1` is added (last day of each month); for a
  yearly anchor on February 29, `BYMONTH=2;BYMONTHDAY=-1` is added. This matches the month-end and
  leap-day clamping in the text report (`31.01 → 28.02 → 31.03`, `29.02.2024 → 28.02.2025 →
  29.02.2028`). Other month-end anchors follow calendar expansion rules; for example, a monthly
  event on the 30th is skipped in February by most calendar apps.
- Every event gets a `VALARM` for each value of `--remind-days` (default `5,0`). Days are
  non-negative integers separated by commas; `0` means on the event day, so the default produces
  `TRIGGER:-P5D` and `TRIGGER:PT0S`.
- Only current/future events are exported (selected occurrence today or later); passed one-time
  events and expired repeating series are skipped.
- `UID` values are deterministic (derived from event kind, anchor date and title) and do not change
  when only the description changes, so re-importing an updated file updates events instead of
  creating duplicates. Identical events get a stable `-2`, `-3`, … suffix.
- On success the console prints `ICS calendar saved: <path>` for a new file or
  `ICS calendar overwritten: <path>` when an existing file was replaced, and the path is written to
  the log. Skipped/cancelled interactive export is also logged. Invalid `--remind-days` values
  (empty, negative, non-integer) are rejected with a usage error.

Example `.ics` entry for a repeating monthly rent event:

```text
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//CalcDays//calcdays 0.1.0//EN
CALSCALE:GREGORIAN
BEGIN:VEVENT
UID:calcdays-0123456789abcdef0123456789abcdef@calcdays.local
DTSTAMP:20261226T123045Z
DTSTART;VALUE=DATE:20260131
DTEND;VALUE=DATE:20260201
SUMMARY:rent
DESCRIPTION:Monthly rent payment.
RRULE:FREQ=MONTHLY;BYMONTHDAY=-1;UNTIL=20271231
BEGIN:VALARM
ACTION:DISPLAY
DESCRIPTION:Reminder
TRIGGER:-P5D
END:VALARM
BEGIN:VALARM
ACTION:DISPLAY
DESCRIPTION:Reminder
TRIGGER:PT0S
END:VALARM
END:VEVENT
END:VCALENDAR
```

## Command line arguments

```text
calcdays [--config PATH] [--history-dir PATH] [--ics PATH] [--remind-days DAYS]
# or: python -m calcdays [--config PATH] [--history-dir PATH] [--ics PATH] [--remind-days DAYS]
# or: python main.py [--config PATH] [--history-dir PATH] [--ics PATH] [--remind-days DAYS]
```

- `--config PATH` — path to a `.json` config or a legacy `.py` config.
- `--history-dir PATH` — base directory for report files instead of `Dates_from_history`
  (default: `Dates_from_history` in the folder next to the executable or project root).
- `--ics PATH` — export upcoming events to an iCalendar file at `PATH` without the interactive
  prompt (otherwise the program asks after the report; default path:
  `<app_dir>/ics/calendar.ics`).
- `--remind-days DAYS` — comma-separated reminder days before each event for `--ics`
  (default: `5,0`).
- `--help` — show the arguments and exit.

## Logging

Each run writes a UTF-8 log file next to the application/project:

```text
<app_dir>/logs/calc_days_YYYY-MM-DD.log
```

`<app_dir>` is the project root when run as a script or the exe folder for the built executable.
The date in the file name is the calculation/report date. The log records the application start and
calculation date, selected mode, config file path and number of events, saved report path, saved
`.ics` path (or skipped/cancelled export) when the interactive export runs, handled errors and exits
by `Q`/interrupted input. Console output includes the optional
`ICS calendar saved: <path>` / `ICS calendar overwritten: <path>` line.

The log level defaults to `INFO`; override it with the `CALCDAYS_LOG_LEVEL` environment variable
(for example `DEBUG`, `WARNING`).

## Demo output

The outputs below were generated by the current version of the program on `2026-12-20`.

## Input from file (JSON)

Using `date_calculation_example.json` shown above:

```text
============================================================================
 CalcDays quick start:
  M - enter events manually (no config file needed).
  F - load events from date_calculation.json (or legacy
      date_calculation.py) in the program/current folder; or pass
      --config PATH, e.g. --config date_calculation_example.json.
 IMPORTANT: Manual input data is NOT saved to the source file automatically!
 You can optionally save it to a JSON config after manual input.
============================================================================

Do you want to input manually (M) or from a file (F)? (or 'Q' to quit): F

################################# [1/2] phone ##################################
Description: Payment for my phone.
You selected 88 days from the date 2026-11-12
Next payment date 2027-02-08, 38 days have passed!
More than 5 days left before the date
Don't forget to pay, otherwise you'll become poorer
################################################################################


########################### [2/2] Meter verification ###########################
Description: Time before meter verification
Target date 2027-01-15
Until the date 2027-01-15 left 26 days!!!
Don't forget to pay, otherwise you'll become poorer
################################################################################

Press "Enter" for exit...
```

## Input manually — interval (`I`)

**Note:** Multiple comma-separated `(,)` values are allowed. All lists must have equal length.
Dates use the strict `YYYY-MM-DD` format; `Q` quits at any prompt.

```text
============================================================================
 CalcDays quick start:
  M - enter events manually (no config file needed).
  F - load events from date_calculation.json (or legacy
      date_calculation.py) in the program/current folder; or pass
      --config PATH, e.g. --config date_calculation_example.json.
 IMPORTANT: Manual input data is NOT saved to the source file automatically!
 You can optionally save it to a JSON config after manual input.
============================================================================

Do you want to input manually (M) or from a file (F)? (or 'Q' to quit): M

------------------------------------------------
 Notice: Manual input mode selected.
 Results will only be written to the report file.
 After input you can save events to a JSON config.
 Use file mode (F) to load that config next time.
------------------------------------------------

Enter 'Q' at any time to quit.
Do you want to calculate days (I) from a start date or (T) until a target date? (or 'Q' to quit): I
Enter a list of start dates (YYYY-MM-DD), separated by a comma(,) (or 'Q' to quit): 2026-10-01, 2026-10-02
Enter a list of numbers of days, separated by a comma(,) (or 'Q' to quit): 3, 19
Enter a list of titles, separated by a comma(,) (or 'Q' to quit): test1, test2
Enter a list of descriptions, separated by a comma(,) (or 'Q' to quit): text1, text2
Save these events to the JSON config? (Y/N): N

################################# [1/2] test1 ##################################
Description: text1
You selected 3 days from the date 2026-10-01
Next payment date 2026-10-04, 80 days have passed!
After the date 2026-10-04 has passed 77 days!!!
Don't forget to pay, otherwise you'll become poorer
################################################################################


################################# [2/2] test2 ##################################
Description: text2
You selected 19 days from the date 2026-10-02
Next payment date 2026-10-21, 79 days have passed!
After the date 2026-10-21 has passed 60 days!!!
Don't forget to pay, otherwise you'll become poorer
################################################################################

Press "Enter" for exit...
```

## Input manually — target (`T`)

```text
============================================================================
 CalcDays quick start:
  M - enter events manually (no config file needed).
  F - load events from date_calculation.json (or legacy
      date_calculation.py) in the program/current folder; or pass
      --config PATH, e.g. --config date_calculation_example.json.
 IMPORTANT: Manual input data is NOT saved to the source file automatically!
 You can optionally save it to a JSON config after manual input.
============================================================================

Do you want to input manually (M) or from a file (F)? (or 'Q' to quit): M

------------------------------------------------
 Notice: Manual input mode selected.
 Results will only be written to the report file.
 After input you can save events to a JSON config.
 Use file mode (F) to load that config next time.
------------------------------------------------

Enter 'Q' at any time to quit.
Do you want to calculate days (I) from a start date or (T) until a target date? (or 'Q' to quit): T
Enter a list of target dates (YYYY-MM-DD), separated by a comma(,) (or 'Q' to quit): 2026-12-25, 2026-12-10
Enter a list of titles, separated by a comma(,) (or 'Q' to quit): target soon, target passed
Enter a list of descriptions, separated by a comma(,) (or 'Q' to quit): soon desc, passed desc
Save these events to the JSON config? (Y/N): N

############################## [1/2] target soon ###############################
Description: soon desc
Target date 2026-12-25
Until the date 2026-12-25 left 5 days!!!
Don't forget to pay, otherwise you'll become poorer
################################################################################


############################# [2/2] target passed ##############################
Description: passed desc
Target date 2026-12-10
After the date 2026-12-10 has passed 10 days!!!
Don't forget to pay, otherwise you'll become poorer
################################################################################

Press "Enter" for exit...
```

**Note:** `Press "Enter" for exit...` is shown only after a report is generated. Entering `Q` at the
main menu or at an input prompt exits without this pause; errors also exit without the pause and
without a traceback.

## Tests

The tests are in the `tests/` folder and use `unittest`. Run them from the project root:

```powershell
# Windows
.venv\Scripts\python.exe -m unittest discover -s tests
```

```bash
# Linux / macOS (with .venv activated)
python -m unittest discover -s tests
```

Use `-v` for verbose output. The suite covers the domain calculations, message formatting, manual
input, report files, JSON/legacy Python config loading, `.ics` export, CLI arguments/default paths,
release packaging and end-to-end `main()` scenarios. GitHub Actions runs the same suite on
`ubuntu-latest`, `windows-latest` and `macos-latest` for pushes to `main`/`feature` and pull requests
to `main` (`.github/workflows/tests.yml`).

## Releases and versioning

CalcDays follows [Semantic Versioning](https://semver.org/). The package version is defined in
`calcdays/__init__.py` and each release is documented in [CHANGELOG.md](CHANGELOG.md).

To publish a release, push a tag `vMAJOR.MINOR.PATCH` that matches `calcdays.__version__`. The
release workflow (`.github/workflows/release.yml`) verifies the tag version, runs the tests, builds
PyInstaller executables on Windows, Linux and macOS, smoke-tests each binary with `--help`, builds
the wheel and sdist, generates `SHA256SUMS.txt` and creates a GitHub Release with all assets. PyPI
publication through Trusted Publishing is planned for later.

## Build from source

Build dependencies are in `requirements-build.txt` (PyInstaller and its dependencies). PyInstaller
builds a native executable for the current OS only, so build separately on each target OS. Release
archives with the binary, docs and example configs are produced by `scripts/package_release.py`.

Windows:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.venv\Scripts\python.exe -m PyInstaller calcdays.spec
```

The built executable is `dist/calcdays.exe`.

Linux / macOS (with `.venv` activated):

```bash
python -m pip install -r requirements-build.txt
python -m PyInstaller calcdays.spec
```

The built executable is `dist/calcdays`. It looks for `date_calculation.json`, then
`date_calculation.py`, next to the executable, writes reports to `<exe folder>/Dates_from_history/`
and logs to `<exe folder>/logs/`. `--config` and `--history-dir` work the same way as when running
from source.

# Roadmap
- Email notifications
- PyPI publication (Trusted Publishing)
