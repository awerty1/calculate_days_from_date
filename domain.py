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


@dataclass(frozen=True)
class Event:
    """A single payment/reminder event."""

    title: str
    description: str
    start_date: date
    num_days: int


@dataclass(frozen=True)
class EventResult:
    """Calculated values for an event relative to a specific date."""

    event: Event
    target_date: date
    days_since_start: int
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
    target_date = add_days(event.start_date, event.num_days)
    days_since_start = days_since(event.start_date, today)
    days_until_target = days_until(target_date, today)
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
