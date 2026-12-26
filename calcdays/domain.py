"""Pure domain layer: event models, date calculations and validation.

This module intentionally contains no printing, no colorama, no file I/O and
no user input. Presentation and CLI concerns live in other modules.
"""

import calendar
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Sequence


SOON_DAYS = 5


class DomainError(Exception):
    """Base class for domain errors."""


class InvalidDateError(DomainError):
    """Raised when a date string does not match the strict YYYY-MM-DD format."""

    def __init__(self, date_str):
        self.date_str = date_str
        super().__init__(f"Invalid date: {date_str!r}")


class DateOverflowError(DomainError):
    """Raised when adding days goes outside the representable date range."""

    def __init__(self, start_date):
        self.start_date = start_date
        super().__init__(
            f"Date calculation overflow for start date: {start_date!r}"
        )


class RemainingStatus(Enum):
    """Classification of the number of days until the target date."""

    SOON = "soon"
    LONG = "long"
    PASSED = "passed"


class EventKind(Enum):
    """How an event's target date is defined."""

    INTERVAL = "interval"
    TARGET = "target"


class RepeatPeriod(Enum):
    """Supported recurrence periods for repeating events."""

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


@dataclass(frozen=True)
class Event:
    """An event defined either by start_date + num_days or by target_date."""

    kind: EventKind
    title: str
    description: str
    start_date: date | None = None
    num_days: int | None = None
    target_date: date | None = None
    repeat: RepeatPeriod | None = None
    repeat_interval: int = 1
    repeat_until: date | None = None

    def __post_init__(self):
        if self.kind == EventKind.INTERVAL:
            if not isinstance(self.start_date, date) or isinstance(
                self.start_date, datetime
            ):
                raise ValueError("INTERVAL event requires a start_date")
            if not isinstance(self.num_days, int) or isinstance(self.num_days, bool):
                raise ValueError("INTERVAL event requires an integer num_days")
            if self.target_date is not None:
                raise ValueError("INTERVAL event must not have a target_date")
        elif self.kind == EventKind.TARGET:
            if not isinstance(self.target_date, date) or isinstance(
                self.target_date, datetime
            ):
                raise ValueError("TARGET event requires a target_date")
            if self.start_date is not None or self.num_days is not None:
                raise ValueError(
                    "TARGET event must not have start_date or num_days"
                )
        else:
            raise ValueError(f"Unknown event kind: {self.kind!r}")

        if self.repeat is not None and not isinstance(self.repeat, RepeatPeriod):
            raise ValueError("repeat must be a RepeatPeriod or None")
        if (
            not isinstance(self.repeat_interval, int)
            or isinstance(self.repeat_interval, bool)
            or self.repeat_interval < 1
        ):
            raise ValueError("repeat_interval must be a positive integer")

        if self.repeat is None:
            if self.repeat_interval != 1:
                raise ValueError("repeat_interval requires repeat")
            if self.repeat_until is not None:
                raise ValueError("repeat_until requires repeat")
        elif self.repeat_until is not None:
            if not isinstance(self.repeat_until, date) or isinstance(
                self.repeat_until, datetime
            ):
                raise ValueError("repeat_until must be a date")
            try:
                anchor = self._anchor_date()
            except OverflowError:
                raise DateOverflowError(self.start_date) from None
            if self.repeat_until < anchor:
                raise ValueError(
                    "repeat_until must not be before the first event date"
                )

    def _anchor_date(self):
        """Return the first target date (payment/event date)."""
        if self.kind == EventKind.INTERVAL:
            return self.start_date + timedelta(days=self.num_days)
        return self.target_date

    @classmethod
    def interval(
        cls,
        title,
        description,
        start_date,
        num_days,
        repeat=None,
        repeat_interval=1,
        repeat_until=None,
    ):
        """Create an event whose target date is start_date + num_days."""
        return cls(
            kind=EventKind.INTERVAL,
            title=title,
            description=description,
            start_date=start_date,
            num_days=num_days,
            repeat=repeat,
            repeat_interval=repeat_interval,
            repeat_until=repeat_until,
        )

    @classmethod
    def target(
        cls,
        title,
        description,
        target_date,
        repeat=None,
        repeat_interval=1,
        repeat_until=None,
    ):
        """Create an event whose target date is given explicitly."""
        return cls(
            kind=EventKind.TARGET,
            title=title,
            description=description,
            target_date=target_date,
            repeat=repeat,
            repeat_interval=repeat_interval,
            repeat_until=repeat_until,
        )


@dataclass(frozen=True)
class EventResult:
    """Calculated values for an event relative to a specific date."""

    event: Event
    target_date: date
    days_since_start: int | None
    days_until: int
    status: RemainingStatus
    occurrence_index: int = 0
    occurrence_start_date: date | None = None


def parse_date(value: str) -> date:
    """Parse a date string in the strict YYYY-MM-DD format.

    Compact ISO dates such as 20230730 are intentionally rejected to keep
    validation consistent across all input sources.
    """
    if not isinstance(value, str):
        raise InvalidDateError(value)
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise InvalidDateError(value) from None


def add_days(start_date: date, num_days: int) -> date:
    """Return start_date + num_days, raising DateOverflowError on overflow."""
    try:
        return start_date + timedelta(days=num_days)
    except OverflowError:
        raise DateOverflowError(start_date) from None


def days_since(start_date: date, today: date) -> int:
    """Return the number of days elapsed since start_date."""
    return (today - start_date).days


def days_until(target_date: date, today: date) -> int:
    """Return the number of days from today until target_date.

    A positive value means the date is in the future; a negative value means
    the date has already passed.
    """
    return (target_date - today).days


def classify_remaining(days_until: int) -> RemainingStatus:
    """Classify the remaining number of days using the current thresholds."""
    if days_until < 0:
        return RemainingStatus.PASSED
    if days_until <= SOON_DAYS:
        return RemainingStatus.SOON
    return RemainingStatus.LONG


_REPEAT_MONTHS = {
    RepeatPeriod.MONTHLY: 1,
    RepeatPeriod.QUARTERLY: 3,
    RepeatPeriod.YEARLY: 12,
}
_REPEAT_DAYS = {
    RepeatPeriod.DAILY: 1,
    RepeatPeriod.WEEKLY: 7,
}


def first_target_date(event: Event) -> date:
    """Return the first (anchor) target date of an event."""
    if event.kind == EventKind.INTERVAL:
        return add_days(event.start_date, event.num_days)
    return event.target_date


def add_months(anchor: date, months: int) -> date:
    """Add months to anchor, clamping the day to the target month length.

    The calculation always starts from the original anchor day, so a monthly
    series anchored on the 31st yields Jan 31, Feb 28, Mar 31, ... rather
    than drifting to the 28th.
    """
    if months == 0:
        return anchor
    total_months = (anchor.year - 1) * 12 + (anchor.month - 1) + months
    new_year, zero_based_month = divmod(total_months, 12)
    new_year += 1
    if new_year < 1 or new_year > 9999:
        raise DateOverflowError(anchor)
    new_month = zero_based_month + 1
    last_day = calendar.monthrange(new_year, new_month)[1]
    return date(new_year, new_month, min(anchor.day, last_day))


def _occurrence_date(anchor, period, repeat_interval, index):
    """Return the target date of occurrence ``index`` (0-based)."""
    steps = index * repeat_interval
    if period in _REPEAT_DAYS:
        return add_days(anchor, steps * _REPEAT_DAYS[period])
    if period in _REPEAT_MONTHS:
        return add_months(anchor, steps * _REPEAT_MONTHS[period])
    raise ValueError(f"Unsupported repeat period: {period!r}")


def _index_at_or_after(anchor, period, repeat_interval, target):
    """Return the first occurrence index whose date is >= target."""
    if anchor >= target:
        return 0
    if period in _REPEAT_DAYS:
        step_days = _REPEAT_DAYS[period] * repeat_interval
        index = (target - anchor).days // step_days
    else:
        months_per_step = _REPEAT_MONTHS[period] * repeat_interval
        months_diff = (
            (target.year - anchor.year) * 12
            + (target.month - anchor.month)
        )
        index = max(0, months_diff // months_per_step)
    occurrence = _occurrence_date(anchor, period, repeat_interval, index)
    while occurrence < target:
        index += 1
        occurrence = _occurrence_date(anchor, period, repeat_interval, index)
    return index


def _last_index_at_or_before(anchor, period, repeat_interval, limit):
    """Return the last occurrence index whose date is <= limit."""
    if period in _REPEAT_DAYS:
        step_days = _REPEAT_DAYS[period] * repeat_interval
        index = (limit - anchor).days // step_days
    else:
        months_per_step = _REPEAT_MONTHS[period] * repeat_interval
        months_diff = (
            (limit.year - anchor.year) * 12
            + (limit.month - anchor.month)
        )
        index = max(0, months_diff // months_per_step)
    occurrence = _occurrence_date(anchor, period, repeat_interval, index)
    while occurrence > limit and index > 0:
        index -= 1
        occurrence = _occurrence_date(anchor, period, repeat_interval, index)
    return index


def _select_occurrence(event: Event, today: date):
    """Return (target_date, occurrence_index) for a repeating event.

    Pick the nearest occurrence on/after today, or, when repeat_until has
    already ended the series, the last occurrence allowed by repeat_until.
    """
    anchor = first_target_date(event)
    if event.repeat_until is not None and event.repeat_until < today:
        index = _last_index_at_or_before(
            anchor, event.repeat, event.repeat_interval, event.repeat_until
        )
        occurrence = _occurrence_date(
            anchor, event.repeat, event.repeat_interval, index
        )
        return occurrence, index

    index = _index_at_or_after(
        anchor, event.repeat, event.repeat_interval, today
    )
    occurrence = _occurrence_date(
        anchor, event.repeat, event.repeat_interval, index
    )
    if event.repeat_until is not None and occurrence > event.repeat_until:
        index = _last_index_at_or_before(
            anchor, event.repeat, event.repeat_interval, event.repeat_until
        )
        occurrence = _occurrence_date(
            anchor, event.repeat, event.repeat_interval, index
        )
    return occurrence, index


def calculate_event(event: Event, today: date) -> EventResult:
    """Calculate the target date and day counters for a single event."""
    occurrence_index = 0
    if event.repeat is not None:
        target_date, occurrence_index = _select_occurrence(event, today)
    elif event.kind == EventKind.INTERVAL:
        target_date = add_days(event.start_date, event.num_days)
    else:
        target_date = event.target_date

    if event.kind == EventKind.INTERVAL:
        if event.repeat is not None:
            occurrence_start_date = add_days(target_date, -event.num_days)
        else:
            occurrence_start_date = event.start_date
        days_since_start = days_since(occurrence_start_date, today)
    else:
        occurrence_start_date = None
        days_since_start = None
    days_until_target = days_until(target_date, today)

    return EventResult(
        event=event,
        target_date=target_date,
        days_since_start=days_since_start,
        days_until=days_until_target,
        status=classify_remaining(days_until_target),
        occurrence_index=occurrence_index,
        occurrence_start_date=occurrence_start_date,
    )


def calculate_events(
    events: Sequence[Event], today: date
) -> list[EventResult]:
    """Calculate results for all events."""
    return [calculate_event(event, today) for event in events]
