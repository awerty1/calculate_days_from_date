import unittest
from datetime import date, timedelta

from calcdays import domain


class TestParseDate(unittest.TestCase):
    def test_parse_valid_date(self):
        self.assertEqual(domain.parse_date("2025-07-30"), date(2025, 7, 30))

    def test_parse_leap_day(self):
        self.assertEqual(domain.parse_date("2024-02-29"), date(2024, 2, 29))

    def test_parse_rejects_slash_format(self):
        with self.assertRaises(domain.InvalidDateError) as context:
            domain.parse_date("2023/07/30")
        self.assertEqual(context.exception.date_str, "2023/07/30")

    def test_parse_rejects_compact_iso_format(self):
        with self.assertRaises(domain.InvalidDateError) as context:
            domain.parse_date("20230730")
        self.assertEqual(context.exception.date_str, "20230730")

    def test_parse_rejects_nonexistent_date(self):
        with self.assertRaises(domain.InvalidDateError) as context:
            domain.parse_date("2023-02-30")
        self.assertEqual(context.exception.date_str, "2023-02-30")

    def test_parse_rejects_non_string(self):
        with self.assertRaises(domain.InvalidDateError) as context:
            domain.parse_date(None)
        self.assertIsNone(context.exception.date_str)


class TestAddDays(unittest.TestCase):
    def test_add_positive_days(self):
        self.assertEqual(
            domain.add_days(date(2023, 7, 30), 90),
            date(2023, 10, 28),
        )

    def test_add_negative_days(self):
        self.assertEqual(
            domain.add_days(date(2023, 7, 30), -30),
            date(2023, 6, 30),
        )

    def test_add_zero_days(self):
        self.assertEqual(
            domain.add_days(date(2023, 7, 30), 0),
            date(2023, 7, 30),
        )

    def test_overflow_max_date(self):
        with self.assertRaises(domain.DateOverflowError) as context:
            domain.add_days(date(9999, 12, 31), 1)
        self.assertEqual(context.exception.start_date, date(9999, 12, 31))

    def test_overflow_min_date(self):
        with self.assertRaises(domain.DateOverflowError) as context:
            domain.add_days(date(1, 1, 1), -1)
        self.assertEqual(context.exception.start_date, date(1, 1, 1))


class TestDayCalculations(unittest.TestCase):
    def test_days_since(self):
        self.assertEqual(
            domain.days_since(date(2026, 6, 10), date(2026, 6, 15)),
            5,
        )

    def test_days_until_future(self):
        self.assertEqual(
            domain.days_until(date(2026, 6, 20), date(2026, 6, 15)),
            5,
        )

    def test_days_until_past(self):
        self.assertEqual(
            domain.days_until(date(2026, 6, 6), date(2026, 6, 15)),
            -9,
        )

    def test_days_until_today(self):
        self.assertEqual(
            domain.days_until(date(2026, 6, 15), date(2026, 6, 15)),
            0,
        )


class TestClassifyRemaining(unittest.TestCase):
    def test_boundaries(self):
        cases = {
            -1: domain.RemainingStatus.PASSED,
            0: domain.RemainingStatus.SOON,
            5: domain.RemainingStatus.SOON,
            6: domain.RemainingStatus.LONG,
        }
        for days, expected in cases.items():
            with self.subTest(days=days):
                self.assertEqual(domain.classify_remaining(days), expected)

    def test_large_negative_and_positive(self):
        self.assertEqual(
            domain.classify_remaining(-100), domain.RemainingStatus.PASSED
        )
        self.assertEqual(
            domain.classify_remaining(100), domain.RemainingStatus.LONG
        )


class TestEventModel(unittest.TestCase):
    def test_interval_factory_sets_fields(self):
        event = domain.Event.interval("title", "desc", date(2026, 6, 10), 5)
        self.assertEqual(event.kind, domain.EventKind.INTERVAL)
        self.assertEqual(event.title, "title")
        self.assertEqual(event.description, "desc")
        self.assertEqual(event.start_date, date(2026, 6, 10))
        self.assertEqual(event.num_days, 5)
        self.assertIsNone(event.target_date)

    def test_target_factory_sets_fields(self):
        event = domain.Event.target("title", "desc", date(2027, 1, 15))
        self.assertEqual(event.kind, domain.EventKind.TARGET)
        self.assertEqual(event.title, "title")
        self.assertEqual(event.description, "desc")
        self.assertEqual(event.target_date, date(2027, 1, 15))
        self.assertIsNone(event.start_date)
        self.assertIsNone(event.num_days)

    def test_interval_requires_start_date_and_int_days(self):
        invalid_kwargs = [
            {"start_date": None, "num_days": 5},
            {"start_date": date(2026, 6, 10), "num_days": None},
            {"start_date": date(2026, 6, 10), "num_days": True},
            {"start_date": date(2026, 6, 10), "num_days": 5.5},
            {"start_date": date(2026, 6, 10), "num_days": "5"},
            {
                "start_date": date(2026, 6, 10),
                "num_days": 5,
                "target_date": date(2026, 6, 15),
            },
        ]
        for kwargs in invalid_kwargs:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    domain.Event(
                        kind=domain.EventKind.INTERVAL,
                        title="title",
                        description="desc",
                        **kwargs,
                    )

    def test_target_requires_target_date_and_no_interval_fields(self):
        invalid_kwargs = [
            {"target_date": None},
            {"target_date": date(2027, 1, 15), "start_date": date(2026, 6, 10)},
            {"target_date": date(2027, 1, 15), "num_days": 5},
        ]
        for kwargs in invalid_kwargs:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    domain.Event(
                        kind=domain.EventKind.TARGET,
                        title="title",
                        description="desc",
                        **kwargs,
                    )

    def test_unknown_kind_is_rejected(self):
        with self.assertRaises(ValueError):
            domain.Event(
                kind="interval",
                title="title",
                description="desc",
                start_date=date(2026, 6, 10),
                num_days=5,
            )


class TestCalculateEvent(unittest.TestCase):
    def setUp(self):
        self.today = date(2026, 6, 15)

    def test_soon_event(self):
        event = domain.Event.interval(
            "phone", "Phone payment", date(2026, 6, 10), 5
        )
        result = domain.calculate_event(event, self.today)

        self.assertEqual(result.event, event)
        self.assertEqual(result.target_date, date(2026, 6, 15))
        self.assertEqual(result.days_since_start, 5)
        self.assertEqual(result.days_until, 0)
        self.assertEqual(result.status, domain.RemainingStatus.SOON)

    def test_long_event(self):
        event = domain.Event.interval(
            "long", "Long payment", date(2026, 5, 1), 100
        )
        result = domain.calculate_event(event, self.today)

        self.assertEqual(result.target_date, date(2026, 8, 9))
        self.assertEqual(result.days_since_start, 45)
        self.assertEqual(result.days_until, 55)
        self.assertEqual(result.status, domain.RemainingStatus.LONG)

    def test_passed_event(self):
        event = domain.Event.interval(
            "passed", "Passed payment", date(2026, 6, 1), 5
        )
        result = domain.calculate_event(event, self.today)

        self.assertEqual(result.target_date, date(2026, 6, 6))
        self.assertEqual(result.days_since_start, 14)
        self.assertEqual(result.days_until, -9)
        self.assertEqual(result.status, domain.RemainingStatus.PASSED)

    def test_days_until_matches_existing_formula(self):
        event = domain.Event.interval(
            "formula", "Formula check", date(2026, 5, 1), 100
        )
        result = domain.calculate_event(event, self.today)
        self.assertEqual(
            result.days_until,
            event.num_days - result.days_since_start,
        )

    def test_negative_num_days(self):
        event = domain.Event.interval(
            "negative", "Negative days", date(2026, 6, 15), -3
        )
        result = domain.calculate_event(event, self.today)

        self.assertEqual(result.target_date, date(2026, 6, 12))
        self.assertEqual(result.days_since_start, 0)
        self.assertEqual(result.days_until, -3)
        self.assertEqual(result.status, domain.RemainingStatus.PASSED)


class TestCalculateTargetEvent(unittest.TestCase):
    def setUp(self):
        self.today = date(2026, 6, 15)

    def _calculate(self, target_date):
        event = domain.Event.target("card", "Card expiration", target_date)
        return domain.calculate_event(event, self.today)

    def test_future_target_is_soon(self):
        result = self._calculate(date(2026, 6, 18))

        self.assertEqual(result.event.kind, domain.EventKind.TARGET)
        self.assertEqual(result.target_date, date(2026, 6, 18))
        self.assertIsNone(result.days_since_start)
        self.assertEqual(result.days_until, 3)
        self.assertEqual(result.status, domain.RemainingStatus.SOON)

    def test_target_today_is_soon_boundary_zero(self):
        result = self._calculate(date(2026, 6, 15))

        self.assertEqual(result.days_until, 0)
        self.assertEqual(result.status, domain.RemainingStatus.SOON)

    def test_target_in_five_days_is_soon_boundary_five(self):
        result = self._calculate(date(2026, 6, 20))

        self.assertEqual(result.days_until, 5)
        self.assertEqual(result.status, domain.RemainingStatus.SOON)

    def test_target_in_six_days_is_long(self):
        result = self._calculate(date(2026, 6, 21))

        self.assertEqual(result.days_until, 6)
        self.assertEqual(result.status, domain.RemainingStatus.LONG)

    def test_past_target_is_passed(self):
        result = self._calculate(date(2026, 6, 10))

        self.assertEqual(result.days_until, -5)
        self.assertEqual(result.status, domain.RemainingStatus.PASSED)
        self.assertIsNone(result.days_since_start)

    def test_far_future_target_is_long(self):
        result = self._calculate(date(2027, 1, 15))

        self.assertEqual(result.days_until, 214)
        self.assertEqual(result.status, domain.RemainingStatus.LONG)


class TestCalculateEvents(unittest.TestCase):
    def test_empty_list(self):
        self.assertEqual(domain.calculate_events([], date(2026, 6, 15)), [])

    def test_multiple_interval_events_preserve_order(self):
        events = [
            domain.Event.interval("a", "A", date(2026, 6, 10), 5),
            domain.Event.interval("b", "B", date(2026, 6, 1), 5),
            domain.Event.interval("c", "C", date(2026, 5, 1), 100),
        ]
        results = domain.calculate_events(events, date(2026, 6, 15))

        self.assertEqual([result.event.title for result in results], ["a", "b", "c"])
        self.assertEqual(
            [result.status for result in results],
            [
                domain.RemainingStatus.SOON,
                domain.RemainingStatus.PASSED,
                domain.RemainingStatus.LONG,
            ],
        )

    def test_mixed_interval_and_target_events_preserve_order(self):
        events = [
            domain.Event.interval("interval", "Interval", date(2026, 6, 10), 5),
            domain.Event.target("target", "Target", date(2026, 6, 20)),
            domain.Event.target("past", "Past", date(2026, 6, 1)),
        ]
        results = domain.calculate_events(events, date(2026, 6, 15))

        self.assertEqual(
            [result.event.title for result in results],
            ["interval", "target", "past"],
        )
        self.assertEqual(
            [result.status for result in results],
            [
                domain.RemainingStatus.SOON,
                domain.RemainingStatus.SOON,
                domain.RemainingStatus.PASSED,
            ],
        )
        self.assertEqual(
            [result.days_since_start for result in results],
            [5, None, None],
        )


class TestRepeatValidation(unittest.TestCase):
    def test_factories_store_repeat_fields(self):
        until = date(2027, 12, 31)
        interval = domain.Event.interval(
            "phone",
            "Phone",
            date(2026, 11, 12),
            88,
            repeat=domain.RepeatPeriod.QUARTERLY,
            repeat_interval=2,
            repeat_until=until,
        )
        target = domain.Event.target(
            "rent",
            "Rent",
            date(2026, 1, 31),
            repeat=domain.RepeatPeriod.MONTHLY,
        )

        self.assertEqual(interval.repeat, domain.RepeatPeriod.QUARTERLY)
        self.assertEqual(interval.repeat_interval, 2)
        self.assertEqual(interval.repeat_until, until)
        self.assertEqual(target.repeat, domain.RepeatPeriod.MONTHLY)
        self.assertEqual(target.repeat_interval, 1)
        self.assertIsNone(target.repeat_until)

    def test_repeat_must_be_enum(self):
        with self.assertRaises(ValueError):
            domain.Event.target(
                "rent", "", date(2026, 1, 31), repeat="monthly"
            )

    def test_repeat_interval_must_be_positive_integer(self):
        for value in (0, -1, True, 1.5, "2"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    domain.Event.target(
                        "rent",
                        "",
                        date(2026, 1, 31),
                        repeat=domain.RepeatPeriod.MONTHLY,
                        repeat_interval=value,
                    )

    def test_repeat_options_require_repeat(self):
        with self.assertRaises(ValueError):
            domain.Event.target(
                "rent", "", date(2026, 1, 31), repeat_interval=2
            )
        with self.assertRaises(ValueError):
            domain.Event.target(
                "rent",
                "",
                date(2026, 1, 31),
                repeat_until=date(2026, 12, 31),
            )

    def test_repeat_until_must_be_date_not_before_anchor(self):
        with self.assertRaises(ValueError):
            domain.Event.target(
                "rent",
                "",
                date(2026, 1, 31),
                repeat=domain.RepeatPeriod.MONTHLY,
                repeat_until="2026-12-31",
            )
        with self.assertRaises(ValueError):
            domain.Event.target(
                "rent",
                "",
                date(2026, 1, 31),
                repeat=domain.RepeatPeriod.MONTHLY,
                repeat_until=date(2026, 1, 30),
            )
        with self.assertRaises(ValueError):
            domain.Event.interval(
                "phone",
                "",
                date(2026, 1, 1),
                10,
                repeat=domain.RepeatPeriod.MONTHLY,
                repeat_until=date(2026, 1, 10),
            )

    def test_repeat_until_equal_to_anchor_is_allowed(self):
        event = domain.Event.target(
            "rent",
            "",
            date(2026, 1, 31),
            repeat=domain.RepeatPeriod.MONTHLY,
            repeat_until=date(2026, 1, 31),
        )
        result = domain.calculate_event(event, date(2026, 6, 15))
        self.assertEqual(result.target_date, date(2026, 1, 31))
        self.assertEqual(result.status, domain.RemainingStatus.PASSED)


class TestAddMonths(unittest.TestCase):
    def test_month_end_clamping_and_anchor_preservation(self):
        self.assertEqual(
            domain.add_months(date(2026, 1, 31), 1), date(2026, 2, 28)
        )
        self.assertEqual(
            domain.add_months(date(2026, 1, 31), 2), date(2026, 3, 31)
        )
        self.assertEqual(
            domain.add_months(date(2026, 1, 31), 3), date(2026, 4, 30)
        )

    def test_leap_year_clamping(self):
        self.assertEqual(
            domain.add_months(date(2024, 1, 31), 1), date(2024, 2, 29)
        )
        self.assertEqual(
            domain.add_months(date(2024, 2, 29), 12), date(2025, 2, 28)
        )
        self.assertEqual(
            domain.add_months(date(2024, 2, 29), 48), date(2028, 2, 29)
        )

    def test_overflow_raises_date_overflow_error(self):
        with self.assertRaises(domain.DateOverflowError):
            domain.add_months(date(9999, 12, 31), 1)


class TestCalculateRepeatingEvent(unittest.TestCase):
    def _target(self, target_date, repeat, interval=1, until=None):
        return domain.Event.target(
            "rent",
            "Rent",
            target_date,
            repeat=repeat,
            repeat_interval=interval,
            repeat_until=until,
        )

    def test_daily_with_interval(self):
        event = self._target(
            date(2026, 1, 1), domain.RepeatPeriod.DAILY, interval=2
        )
        result = domain.calculate_event(event, date(2026, 1, 2))
        self.assertEqual(result.target_date, date(2026, 1, 3))
        self.assertEqual(result.days_until, 1)
        self.assertEqual(result.occurrence_index, 1)
        self.assertEqual(result.event, event)

        today_result = domain.calculate_event(event, date(2026, 1, 3))
        self.assertEqual(today_result.target_date, date(2026, 1, 3))
        self.assertEqual(today_result.status, domain.RemainingStatus.SOON)

    def test_weekly_with_interval(self):
        event = self._target(
            date(2026, 1, 1), domain.RepeatPeriod.WEEKLY, interval=2
        )
        result = domain.calculate_event(event, date(2026, 1, 2))
        self.assertEqual(result.target_date, date(2026, 1, 15))
        self.assertEqual(result.days_until, 13)

    def test_monthly_keeps_original_day_anchor(self):
        event = self._target(date(2026, 1, 31), domain.RepeatPeriod.MONTHLY)

        cases = [
            (date(2026, 2, 1), date(2026, 2, 28)),
            (date(2026, 2, 28), date(2026, 2, 28)),
            (date(2026, 3, 1), date(2026, 3, 31)),
            (date(2026, 4, 1), date(2026, 4, 30)),
            (date(2026, 5, 1), date(2026, 5, 31)),
        ]
        for today, expected in cases:
            with self.subTest(today=today):
                result = domain.calculate_event(event, today)
                self.assertEqual(result.target_date, expected)

    def test_quarterly_keeps_original_day_anchor(self):
        event = self._target(date(2026, 1, 31), domain.RepeatPeriod.QUARTERLY)

        self.assertEqual(
            domain.calculate_event(event, date(2026, 2, 1)).target_date,
            date(2026, 4, 30),
        )
        self.assertEqual(
            domain.calculate_event(event, date(2026, 5, 1)).target_date,
            date(2026, 7, 31),
        )
        self.assertEqual(
            domain.calculate_event(event, date(2026, 11, 1)).target_date,
            date(2027, 1, 31),
        )

    def test_yearly_handles_leap_day(self):
        event = self._target(date(2024, 2, 29), domain.RepeatPeriod.YEARLY)

        self.assertEqual(
            domain.calculate_event(event, date(2025, 2, 1)).target_date,
            date(2025, 2, 28),
        )
        self.assertEqual(
            domain.calculate_event(event, date(2028, 1, 1)).target_date,
            date(2028, 2, 29),
        )

    def test_repeat_until_is_inclusive(self):
        event = self._target(
            date(2026, 1, 31),
            domain.RepeatPeriod.MONTHLY,
            until=date(2026, 3, 15),
        )

        before = domain.calculate_event(event, date(2026, 2, 1))
        self.assertEqual(before.target_date, date(2026, 2, 28))

        last_allowed = domain.calculate_event(event, date(2026, 2, 28))
        self.assertEqual(last_allowed.target_date, date(2026, 2, 28))
        self.assertEqual(last_allowed.days_until, 0)

        after_until = domain.calculate_event(event, date(2026, 3, 1))
        self.assertEqual(after_until.target_date, date(2026, 2, 28))
        self.assertEqual(after_until.days_until, -1)
        self.assertEqual(after_until.status, domain.RemainingStatus.PASSED)

    def test_repeat_until_in_past_returns_last_occurrence_as_passed(self):
        event = self._target(
            date(2026, 1, 31),
            domain.RepeatPeriod.MONTHLY,
            until=date(2026, 3, 15),
        )
        result = domain.calculate_event(event, date(2026, 4, 1))

        self.assertEqual(result.target_date, date(2026, 2, 28))
        self.assertEqual(result.days_until, -32)
        self.assertEqual(result.status, domain.RemainingStatus.PASSED)

    def test_before_first_occurrence_uses_anchor(self):
        event = self._target(
            date(2026, 1, 31),
            domain.RepeatPeriod.MONTHLY,
            until=date(2026, 12, 31),
        )
        result = domain.calculate_event(event, date(2026, 1, 1))

        self.assertEqual(result.target_date, date(2026, 1, 31))
        self.assertEqual(result.occurrence_index, 0)
        self.assertEqual(result.days_until, 30)

    def test_repeating_interval_uses_occurrence_start_date(self):
        event = domain.Event.interval(
            "phone",
            "Phone",
            date(2026, 1, 1),
            10,
            repeat=domain.RepeatPeriod.MONTHLY,
        )
        result = domain.calculate_event(event, date(2026, 2, 5))

        self.assertEqual(result.target_date, date(2026, 2, 11))
        self.assertEqual(result.occurrence_start_date, date(2026, 2, 1))
        self.assertEqual(result.days_since_start, 4)
        self.assertEqual(result.days_until, 6)
        self.assertEqual(result.occurrence_index, 1)
        self.assertEqual(result.event, event)

    def test_repeating_interval_respects_repeat_until(self):
        event = domain.Event.interval(
            "phone",
            "Phone",
            date(2026, 1, 1),
            10,
            repeat=domain.RepeatPeriod.MONTHLY,
            repeat_until=date(2026, 2, 10),
        )
        result = domain.calculate_event(event, date(2026, 3, 1))

        self.assertEqual(result.target_date, date(2026, 1, 11))
        self.assertEqual(result.occurrence_start_date, date(2026, 1, 1))
        self.assertEqual(result.status, domain.RemainingStatus.PASSED)

    def test_remove_repeat_keeps_one_time_behavior(self):
        event = domain.Event.target("rent", "Rent", date(2026, 1, 31))
        result = domain.calculate_event(event, date(2026, 6, 15))

        self.assertEqual(result.target_date, date(2026, 1, 31))
        self.assertEqual(result.occurrence_index, 0)
        self.assertEqual(result.status, domain.RemainingStatus.PASSED)


if __name__ == "__main__":
    unittest.main()
