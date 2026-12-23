"""Pure domain layer: event models, date calculations and validation.

This module intentionally contains no printing, no colorama, no file I/O and
no user input. Presentation and CLI concerns live in other modules.
"""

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


@dataclass(frozen=True)
class Event:
    """An event defined either by start_date + num_days or by target_date."""

    kind: EventKind
    title: str
    description: str
    start_date: date | None = None
    num_days: int | None = None
    target_date: date | None = None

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

    @classmethod
    def interval(cls, title, description, start_date, num_days):
        """Create an event whose target date is start_date + num_days."""
        return cls(
            kind=EventKind.INTERVAL,
            title=title,
            description=description,
            start_date=start_date,
            num_days=num_days,
        )

    @classmethod
    def target(cls, title, description, target_date):
        """Create an event whose target date is given explicitly."""
        return cls(
            kind=EventKind.TARGET,
            title=title,
            description=description,
            target_date=target_date,
        )


@dataclass(frozen=True)
class EventResult:
    """Calculated values for an event relative to a specific date."""

    event: Event
    target_date: date
    days_since_start: int | None
    days_until: int
    status: RemainingStatus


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


def calculate_event(event: Event, today: date) -> EventResult:
    """Calculate the target date and day counters for a single event."""
    if event.kind == EventKind.INTERVAL:
        target_date = add_days(event.start_date, event.num_days)
        days_since_start = days_since(event.start_date, today)
        days_until_target = days_until(target_date, today)
    else:
        target_date = event.target_date
        days_since_start = None
        days_until_target = days_until(event.target_date, today)

    return EventResult(
        event=event,
        target_date=target_date,
        days_since_start=days_since_start,
        days_until=days_until_target,
        status=classify_remaining(days_until_target),
    )


def calculate_events(
    events: Sequence[Event], today: date
) -> list[EventResult]:
    """Calculate results for all events."""
    return [calculate_event(event, today) for event in events]
