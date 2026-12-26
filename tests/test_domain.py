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


if __name__ == "__main__":
    unittest.main()
