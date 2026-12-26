"""Build and export iCalendar (RFC 5545) files using only the stdlib.

This module has no printing, no colorama and no user input. It takes
calculated EventResult objects and renders upcoming events as all-day
VEVENT entries, with RRULE for repeating events and VALARM reminders.
"""

import hashlib
import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import __version__
from . import domain


DEFAULT_REMIND_DAYS = (5, 0)
MAX_LINE_OCTETS = 75


class RemindDaysError(ValueError):
    """Raised when reminder days cannot be parsed or validated."""


def parse_remind_days(value):
    """Parse a comma-separated reminder string such as ``"5,0"``.

    Returns a tuple of unique non-negative integers preserving input order.
    """
    if not isinstance(value, str):
        raise RemindDaysError("remind days must be a comma-separated string")
    raw = value.strip()
    if not raw:
        raise RemindDaysError(
            "expected comma-separated non-negative integers, e.g. 5,0"
        )

    days = []
    for raw_token in raw.split(","):
        token = raw_token.strip()
        if not token or not token.isascii() or not token.isdigit():
            raise RemindDaysError(
                f"invalid value {value!r}: expected comma-separated "
                "non-negative integers, e.g. 5,0"
            )
        day = int(token)
        if day not in days:
            days.append(day)
    return tuple(days)


def normalize_remind_days(value):
    """Normalize reminder days from a string or an iterable of ints."""
    if isinstance(value, str):
        return parse_remind_days(value)

    if isinstance(value, bool) or isinstance(value, int):
        raise RemindDaysError(
            "remind days must be a comma-separated string or a sequence "
            "of non-negative integers"
        )
    try:
        items = list(value)
    except TypeError:
        raise RemindDaysError(
            "remind days must be a comma-separated string or a sequence "
            "of non-negative integers"
        ) from None
    if not items:
        raise RemindDaysError("at least one reminder day is required")

    days = []
    for item in items:
        if not isinstance(item, int) or isinstance(item, bool) or item < 0:
            raise RemindDaysError(
                f"invalid reminder day {item!r}: expected a non-negative integer"
            )
        if item not in days:
            days.append(item)
    return tuple(days)


def escape_text(value):
    """Escape a TEXT value according to RFC 5545 section 3.3.11."""
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def fold_line(line, limit=MAX_LINE_OCTETS):
    """Fold a content line to at most ``limit`` UTF-8 octets per line.

    Continuation lines start with a single space; multi-byte characters
    are never split because folding works on characters, not bytes.
    """
    parts = []
    current = []
    current_octets = 0
    current_limit = limit
    for char in line:
        char_octets = len(char.encode("utf-8"))
        if current_octets + char_octets > current_limit:
            parts.append("".join(current))
            current = [char]
            current_octets = char_octets
            current_limit = limit - 1
        else:
            current.append(char)
            current_octets += char_octets
    parts.append("".join(current))
    return "\r\n ".join(parts)


def _ics_date(value):
    return f"{value.year:04d}{value.month:02d}{value.day:02d}"


def _format_dtstamp(value):
    if value is None:
        value = datetime.now(timezone.utc)
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    else:
        value = value.astimezone(timezone.utc)
    return (
        f"{value.year:04d}{value.month:02d}{value.day:02d}T"
        f"{value.hour:02d}{value.minute:02d}{value.second:02d}Z"
    )


def _event_uids(results):
    """Build deterministic UIDs for all results (including skipped ones)."""
    counts = {}
    uids = []
    for result in results:
        event = result.event
        anchor = domain.first_target_date(event)
        identity = (
            f"{event.kind.value}|{anchor.isoformat()}|{event.title}"
        )
        digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:32]
        count = counts.get(digest, 0) + 1
        counts[digest] = count
        suffix = f"-{count}" if count > 1 else ""
        uids.append(f"calcdays-{digest}{suffix}@calcdays.local")
    return uids


def _rrule_value(event):
    anchor = domain.first_target_date(event)
    interval = event.repeat_interval
    if event.repeat == domain.RepeatPeriod.DAILY:
        frequency = "DAILY"
    elif event.repeat == domain.RepeatPeriod.WEEKLY:
        frequency = "WEEKLY"
    elif event.repeat == domain.RepeatPeriod.MONTHLY:
        frequency = "MONTHLY"
    elif event.repeat == domain.RepeatPeriod.QUARTERLY:
        frequency, interval = "MONTHLY", interval * 3
    elif event.repeat == domain.RepeatPeriod.YEARLY:
        frequency = "YEARLY"
    else:
        raise ValueError(f"Unsupported repeat period: {event.repeat!r}")

    parts = [f"FREQ={frequency}"]
    if interval != 1:
        parts.append(f"INTERVAL={interval}")
    if (
        event.repeat in (
            domain.RepeatPeriod.MONTHLY,
            domain.RepeatPeriod.QUARTERLY,
        )
        and anchor.day == 31
    ):
        # Match CalcDays month-end clamping: the last day of each month.
        parts.append("BYMONTHDAY=-1")
    if (
        event.repeat == domain.RepeatPeriod.YEARLY
        and anchor.month == 2
        and anchor.day == 29
    ):
        # Feb 29 clamps to Feb 28 in non-leap years (last day of February).
        parts.append("BYMONTH=2")
        parts.append("BYMONTHDAY=-1")
    if event.repeat_until is not None:
        parts.append(f"UNTIL={_ics_date(event.repeat_until)}")
    return ";".join(parts)


def _trigger_value(days):
    if days == 0:
        return "PT0S"
    return f"-P{days}D"


def _event_lines(result, uid, remind_days, dtstamp):
    event = result.event
    if event.repeat is not None:
        dtstart = domain.first_target_date(event)
    else:
        dtstart = result.target_date

    lines = [
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{dtstamp}",
        f"DTSTART;VALUE=DATE:{_ics_date(dtstart)}",
    ]
    try:
        dtend = dtstart + timedelta(days=1)
    except OverflowError:
        dtend = None
    if dtend is not None:
        lines.append(f"DTEND;VALUE=DATE:{_ics_date(dtend)}")

    lines.append(f"SUMMARY:{escape_text(event.title)}")
    lines.append(f"DESCRIPTION:{escape_text(event.description)}")
    if event.repeat is not None:
        lines.append(f"RRULE:{_rrule_value(event)}")

    for days in remind_days:
        lines.extend([
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            "DESCRIPTION:Reminder",
            f"TRIGGER:{_trigger_value(days)}",
            "END:VALARM",
        ])
    lines.append("END:VEVENT")
    return lines


def build_calendar(results, remind_days=DEFAULT_REMIND_DAYS, dtstamp=None):
    """Build an iCalendar string for upcoming results.

    Events whose selected occurrence is in the past (days_until < 0) are
    skipped. Repeating events start at their original anchor date and get
    an RRULE; every included event gets VALARM reminders for ``remind_days``.
    """
    remind_days = normalize_remind_days(remind_days)
    stamp = _format_dtstamp(dtstamp)
    uids = _event_uids(results)

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        f"PRODID:-//CalcDays//calcdays {__version__}//EN",
        "CALSCALE:GREGORIAN",
    ]
    for result, uid in zip(results, uids):
        if result.days_until < 0:
            continue
        lines.extend(_event_lines(result, uid, remind_days, stamp))
    lines.append("END:VCALENDAR")

    return "".join(
        f"{fold_line(line)}\r\n" for line in lines
    )


def write_calendar(path, content):
    """Write UTF-8 calendar content atomically with the exact CRLF bytes."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    directory = os.path.dirname(os.path.abspath(path))
    fd, temp_path = tempfile.mkstemp(
        dir=directory, prefix=".ics_", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as calendar_file:
            calendar_file.write(content.encode("utf-8"))
        os.replace(temp_path, path)
    except BaseException:
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        raise


def export_ics(
    results,
    path,
    remind_days=DEFAULT_REMIND_DAYS,
    dtstamp=None,
):
    """Build and write an .ics calendar file; return the output Path."""
    content = build_calendar(
        results, remind_days=remind_days, dtstamp=dtstamp
    )
    write_calendar(path, content)
    return Path(path)
