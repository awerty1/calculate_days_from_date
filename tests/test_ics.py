import codecs
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from calcdays import __version__
from calcdays import domain
from calcdays import ics


TODAY = date(2026, 12, 26)
DTSTAMP = datetime(2026, 12, 26, 12, 30, 45, tzinfo=timezone.utc)


def _calendar_lines(content):
    """Return physical lines of a calendar without the final empty item."""
    return content[:-2].split("\r\n")


def _unfold(content):
    return content.replace("\r\n ", "")


class TestParseRemindDays(unittest.TestCase):
    def test_parses_and_preserves_order(self):
        self.assertEqual(ics.parse_remind_days("5,0"), (5, 0))
        self.assertEqual(ics.parse_remind_days(" 7, 3,1,0 "), (7, 3, 1, 0))
        self.assertEqual(ics.parse_remind_days("0"), (0,))
        self.assertEqual(ics.parse_remind_days("05, 0"), (5, 0))

    def test_deduplicates_while_preserving_order(self):
        self.assertEqual(ics.parse_remind_days("5,5,0,5"), (5, 0))
        self.assertEqual(ics.parse_remind_days("0,5,0"), (0, 5))

    def test_normalize_accepts_sequence(self):
        self.assertEqual(ics.normalize_remind_days((7, 1, 0)), (7, 1, 0))
        self.assertEqual(ics.normalize_remind_days([0, 0, 5]), (0, 5))
        self.assertEqual(ics.normalize_remind_days("7,0"), (7, 0))

    def test_invalid_strings_raise(self):
        values = [
            "",
            " ",
            "abc",
            "-1",
            "1.5",
            "5,,0",
            "5,",
            ",5",
            "5,-1",
            "5;0",
            "5 0",
            "٥",
        ]
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ics.RemindDaysError):
                    ics.parse_remind_days(value)
        self.assertTrue(issubclass(ics.RemindDaysError, ValueError))

    def test_invalid_sequences_and_types_raise(self):
        values = [(), (True,), (-1,), ("5",), (1.5,), 5, True, None]
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ics.RemindDaysError):
                    ics.normalize_remind_days(value)

    def test_parse_requires_string(self):
        with self.assertRaises(ics.RemindDaysError):
            ics.parse_remind_days((5, 0))


class TestEscapeText(unittest.TestCase):
    def test_plain_text_is_unchanged(self):
        self.assertEqual(ics.escape_text("Rent payment"), "Rent payment")

    def test_escapes_special_characters(self):
        self.assertEqual(
            ics.escape_text("a,b;c\\d"),
            "a\\,b\\;c\\\\d",
        )

    def test_escapes_existing_backslash_before_newline(self):
        self.assertEqual(ics.escape_text("a\\nb"), "a\\\\nb")

    def test_normalizes_line_breaks(self):
        self.assertEqual(
            ics.escape_text("line1\nline2\r\nline3\rline4"),
            "line1\\nline2\\nline3\\nline4",
        )

    def test_cyrillic_and_special_characters(self):
        self.assertEqual(
            ics.escape_text("Платёж за связь, интернет; 50% \\ ок"),
            "Платёж за связь\\, интернет\\; 50% \\\\ ок",
        )


class TestFoldLine(unittest.TestCase):
    def test_short_line_is_unchanged(self):
        self.assertEqual(ics.fold_line("SUMMARY:rent"), "SUMMARY:rent")
        self.assertEqual(ics.fold_line(""), "")

    def test_exact_limit_is_not_folded(self):
        line = "x" * 75
        self.assertEqual(ics.fold_line(line), line)

    def test_ascii_line_is_folded_at_75_octets(self):
        line = "SUMMARY:" + "a" * 100
        folded = ics.fold_line(line)
        parts = folded.split("\r\n")
        self.assertEqual(parts[0], line[:75])
        self.assertEqual(parts[1], " " + line[75:])
        for part in parts:
            self.assertLessEqual(len(part.encode("utf-8")), 75)
        self.assertEqual(_unfold(folded), line)

    def test_cyrillic_is_folded_without_splitting_characters(self):
        line = "SUMMARY:" + "Платёж" * 20
        folded = ics.fold_line(line)
        parts = folded.split("\r\n")
        self.assertGreater(len(parts), 2)
        for index, part in enumerate(parts):
            self.assertLessEqual(len(part.encode("utf-8")), 75)
            part.encode("utf-8").decode("utf-8")
            if index > 0:
                self.assertTrue(part.startswith(" "))
        self.assertEqual(_unfold(folded), line)


class TestBuildCalendar(unittest.TestCase):
    def _target_result(
        self,
        title="Meter verification",
        description="Time before meter verification",
        target_date=date(2027, 1, 15),
        **kwargs,
    ):
        event = domain.Event.target(
            title, description, target_date, **kwargs
        )
        return domain.calculate_event(event, TODAY)

    def _interval_result(
        self,
        title="phone",
        description="Payment for my phone.",
        start_date=date(2026, 11, 12),
        num_days=88,
        **kwargs,
    ):
        event = domain.Event.interval(
            title, description, start_date, num_days, **kwargs
        )
        return domain.calculate_event(event, TODAY)

    def test_one_time_event_structure(self):
        result = self._target_result()
        content = ics.build_calendar([result], dtstamp=DTSTAMP)
        lines = _calendar_lines(content)

        self.assertTrue(content.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertTrue(content.endswith("END:VCALENDAR\r\n"))
        self.assertNotIn("\n", content.replace("\r\n", ""))
        self.assertNotIn("\r", content.replace("\r\n", ""))
        self.assertEqual(
            lines[:4],
            [
                "BEGIN:VCALENDAR",
                "VERSION:2.0",
                f"PRODID:-//CalcDays//calcdays {__version__}//EN",
                "CALSCALE:GREGORIAN",
            ],
        )
        self.assertEqual(lines[4], "BEGIN:VEVENT")
        self.assertTrue(lines[5].startswith("UID:calcdays-"))
        self.assertTrue(lines[5].endswith("@calcdays.local"))
        self.assertEqual(
            lines[6:],
            [
                "DTSTAMP:20261226T123045Z",
                "DTSTART;VALUE=DATE:20270115",
                "DTEND;VALUE=DATE:20270116",
                "SUMMARY:Meter verification",
                "DESCRIPTION:Time before meter verification",
                "BEGIN:VALARM",
                "ACTION:DISPLAY",
                "DESCRIPTION:Reminder",
                "TRIGGER:-P5D",
                "END:VALARM",
                "BEGIN:VALARM",
                "ACTION:DISPLAY",
                "DESCRIPTION:Reminder",
                "TRIGGER:PT0S",
                "END:VALARM",
                "END:VEVENT",
                "END:VCALENDAR",
            ],
        )

    def test_custom_remind_days_order(self):
        result = self._target_result()
        content = ics.build_calendar(
            [result], remind_days=(7, 1, 0), dtstamp=DTSTAMP
        )
        self.assertEqual(content.count("BEGIN:VALARM"), 3)
        self.assertIn("TRIGGER:-P7D\r\n", content)
        self.assertIn("TRIGGER:-P1D\r\n", content)
        self.assertIn("TRIGGER:PT0S\r\n", content)
        self.assertLess(
            content.index("TRIGGER:-P7D"), content.index("TRIGGER:-P1D")
        )
        self.assertLess(
            content.index("TRIGGER:-P1D"), content.index("TRIGGER:PT0S")
        )
        self.assertNotIn("-P5D", content)

    def test_filters_passed_events_and_preserves_order(self):
        passed_one_time = self._target_result(
            "passed one-time", "", date(2026, 12, 20)
        )
        upcoming_one_time = self._target_result(
            "upcoming one-time", "", date(2027, 1, 15)
        )
        active_repeat = self._target_result(
            "monthly rent",
            "Rent",
            date(2026, 1, 31),
            repeat=domain.RepeatPeriod.MONTHLY,
            repeat_until=date(2027, 12, 31),
        )
        expired_repeat = self._target_result(
            "expired rent",
            "Rent",
            date(2026, 1, 31),
            repeat=domain.RepeatPeriod.MONTHLY,
            repeat_until=date(2026, 3, 15),
        )

        self.assertEqual(
            passed_one_time.status, domain.RemainingStatus.PASSED
        )
        self.assertEqual(expired_repeat.status, domain.RemainingStatus.PASSED)

        content = ics.build_calendar(
            [passed_one_time, upcoming_one_time, active_repeat, expired_repeat],
            dtstamp=DTSTAMP,
        )

        self.assertEqual(content.count("BEGIN:VEVENT"), 2)
        self.assertNotIn("passed one-time", content)
        self.assertNotIn("expired rent", content)
        self.assertIn("SUMMARY:upcoming one-time", content)
        self.assertIn("SUMMARY:monthly rent", content)
        self.assertLess(
            content.index("SUMMARY:upcoming one-time"),
            content.index("SUMMARY:monthly rent"),
        )

    def test_rrule_mapping_and_anchor_dtstart(self):
        cases = [
            (
                "daily",
                domain.RepeatPeriod.DAILY,
                1,
                date(2026, 12, 20),
                None,
                "FREQ=DAILY",
                "20261220",
            ),
            (
                "weekly every 2",
                domain.RepeatPeriod.WEEKLY,
                2,
                date(2026, 12, 18),
                date(2027, 6, 30),
                "FREQ=WEEKLY;INTERVAL=2;UNTIL=20270630",
                "20261218",
            ),
            (
                "monthly every 2",
                domain.RepeatPeriod.MONTHLY,
                2,
                date(2026, 8, 31),
                date(2027, 12, 31),
                "FREQ=MONTHLY;INTERVAL=2;BYMONTHDAY=-1;UNTIL=20271231",
                "20260831",
            ),
            (
                "quarterly every 2",
                domain.RepeatPeriod.QUARTERLY,
                2,
                date(2026, 3, 31),
                None,
                "FREQ=MONTHLY;INTERVAL=6;BYMONTHDAY=-1",
                "20260331",
            ),
            (
                "yearly leap day",
                domain.RepeatPeriod.YEARLY,
                1,
                date(2024, 2, 29),
                date(2028, 12, 31),
                "FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=-1;UNTIL=20281231",
                "20240229",
            ),
        ]
        for (
            title,
            period,
            interval,
            anchor,
            until,
            expected_rule,
            expected_start,
        ) in cases:
            with self.subTest(title=title):
                result = self._target_result(
                    title,
                    "",
                    anchor,
                    repeat=period,
                    repeat_interval=interval,
                    repeat_until=until,
                )
                content = ics.build_calendar([result], dtstamp=DTSTAMP)
                self.assertIn(f"RRULE:{expected_rule}\r\n", content)
                self.assertIn(
                    f"DTSTART;VALUE=DATE:{expected_start}\r\n", content
                )

    def test_rrule_does_not_add_clamping_for_regular_days(self):
        monthly = self._target_result(
            "monthly 30",
            "",
            date(2026, 1, 30),
            repeat=domain.RepeatPeriod.MONTHLY,
        )
        yearly = self._target_result(
            "leap eve",
            "",
            date(2024, 2, 28),
            repeat=domain.RepeatPeriod.YEARLY,
        )

        monthly_content = ics.build_calendar([monthly], dtstamp=DTSTAMP)
        yearly_content = ics.build_calendar([yearly], dtstamp=DTSTAMP)

        self.assertIn("RRULE:FREQ=MONTHLY\r\n", monthly_content)
        self.assertNotIn("BYMONTHDAY", monthly_content)
        self.assertIn("RRULE:FREQ=YEARLY\r\n", yearly_content)
        self.assertNotIn("BYMONTH", yearly_content)

    def test_repeating_interval_uses_payment_anchor(self):
        result = self._interval_result(
            "phone",
            "Phone",
            date(2026, 10, 1),
            30,
            repeat=domain.RepeatPeriod.MONTHLY,
            repeat_until=date(2027, 12, 31),
        )
        self.assertEqual(result.target_date, date(2026, 12, 31))
        content = ics.build_calendar([result], dtstamp=DTSTAMP)

        self.assertIn("DTSTART;VALUE=DATE:20261031\r\n", content)
        self.assertIn("DTEND;VALUE=DATE:20261101\r\n", content)
        self.assertIn(
            "RRULE:FREQ=MONTHLY;BYMONTHDAY=-1;UNTIL=20271231\r\n", content
        )
        self.assertIn("SUMMARY:phone\r\n", content)
        self.assertIn("DESCRIPTION:Phone\r\n", content)

    def test_escaping_summary_and_description(self):
        result = self._target_result(
            'Rent, "home"; \\ test',
            "Line 1\nLine 2, with; comma \\ slash\r\nThird",
        )
        content = ics.build_calendar([result], dtstamp=DTSTAMP)

        self.assertIn(
            'SUMMARY:Rent\\, "home"\\; \\\\ test\r\n', content
        )
        self.assertIn(
            "DESCRIPTION:Line 1\\nLine 2\\, with\\; comma \\\\ slash\\nThird\r\n",
            content,
        )

    def test_cyrillic_content_is_folded_and_restored(self):
        title = "Платёж за связь и интернет " * 4
        description = (
            "Ежемесячный платёж; оплатить до конца дня, иначе отключат. "
            * 3
        )
        result = self._target_result(title.strip(), description.strip())
        content = ics.build_calendar([result], dtstamp=DTSTAMP)
        lines = _calendar_lines(content)

        for line in lines:
            self.assertLessEqual(len(line.encode("utf-8")), 75)

        unfolded = _unfold(content)
        self.assertIn(
            f"SUMMARY:{ics.escape_text(title.strip())}\r\n", unfolded
        )
        self.assertIn(
            f"DESCRIPTION:{ics.escape_text(description.strip())}\r\n",
            unfolded,
        )

    def test_uids_are_stable_and_unique(self):
        first = self._target_result(
            "rent", "Description A", date(2027, 1, 31)
        )
        second = self._target_result(
            "rent", "Description B", date(2027, 1, 31)
        )
        renamed = self._target_result(
            "rent renamed", "Description A", date(2027, 1, 31)
        )
        moved = self._target_result(
            "rent", "Description A", date(2027, 2, 28)
        )

        content_first = ics.build_calendar(
            [first], dtstamp=DTSTAMP
        )
        content_second = ics.build_calendar(
            [second],
            dtstamp=datetime(2027, 1, 1, tzinfo=timezone.utc),
        )
        uid_first = [
            line
            for line in _calendar_lines(content_first)
            if line.startswith("UID:")
        ][0]
        uid_second = [
            line
            for line in _calendar_lines(content_second)
            if line.startswith("UID:")
        ][0]
        self.assertEqual(uid_first, uid_second)

        uid_renamed = [
            line
            for line in _calendar_lines(
                ics.build_calendar([renamed], dtstamp=DTSTAMP)
            )
            if line.startswith("UID:")
        ][0]
        uid_moved = [
            line
            for line in _calendar_lines(
                ics.build_calendar([moved], dtstamp=DTSTAMP)
            )
            if line.startswith("UID:")
        ][0]
        self.assertNotEqual(uid_first, uid_renamed)
        self.assertNotEqual(uid_first, uid_moved)

        duplicate = self._target_result(
            "rent", "Description A", date(2027, 1, 31)
        )
        duplicate_content = ics.build_calendar(
            [first, duplicate], dtstamp=DTSTAMP
        )
        duplicate_uids = [
            line
            for line in _calendar_lines(duplicate_content)
            if line.startswith("UID:")
        ]
        self.assertEqual(len(duplicate_uids), 2)
        self.assertEqual(len(set(duplicate_uids)), 2)
        self.assertEqual(duplicate_uids[0], uid_first)
        self.assertTrue(duplicate_uids[1].startswith("UID:calcdays-"))
        self.assertIn("-2@calcdays.local", duplicate_uids[1])

    def test_dtstamp_timezone_and_naive_handling(self):
        result = self._target_result()
        tz = timezone(timedelta(hours=3))

        aware = ics.build_calendar(
            [result],
            dtstamp=datetime(2026, 12, 26, 15, 0, 45, tzinfo=tz),
        )
        naive = ics.build_calendar(
            [result], dtstamp=datetime(2026, 12, 26, 12, 0, 0)
        )

        self.assertIn("DTSTAMP:20261226T120045Z\r\n", aware)
        self.assertIn("DTSTAMP:20261226T120000Z\r\n", naive)

    def test_dtend_is_omitted_at_max_date(self):
        result = self._target_result("max date", "", date(9999, 12, 31))
        content = ics.build_calendar([result], dtstamp=DTSTAMP)

        self.assertIn("DTSTART;VALUE=DATE:99991231\r\n", content)
        self.assertNotIn("DTEND;", content)

    def test_empty_results_produces_calendar_without_events(self):
        content = ics.build_calendar([], dtstamp=DTSTAMP)

        self.assertNotIn("BEGIN:VEVENT", content)
        self.assertNotIn("BEGIN:VALARM", content)
        self.assertTrue(content.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertTrue(content.endswith("END:VCALENDAR\r\n"))


class TestExportIcs(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)
        self.result = domain.calculate_event(
            domain.Event.interval(
                "phone",
                "Phone, описание",
                date(2026, 11, 12),
                88,
            ),
            TODAY,
        )

    def tearDown(self):
        self._tmp.cleanup()

    def test_export_creates_parent_dirs_and_writes_exact_bytes(self):
        path = self.tmp_path / "nested" / "dir" / "calendar.ics"
        returned = ics.export_ics(
            [self.result], path, remind_days=(5, 0), dtstamp=DTSTAMP
        )
        expected = ics.build_calendar(
            [self.result], remind_days=(5, 0), dtstamp=DTSTAMP
        ).encode("utf-8")

        self.assertEqual(returned, path)
        self.assertTrue(path.is_file())
        data = path.read_bytes()
        self.assertEqual(data, expected)
        self.assertFalse(data.startswith(codecs.BOM_UTF8))
        self.assertNotIn(b"\n", data.replace(b"\r\n", b""))
        self.assertNotIn(b"\r", data.replace(b"\r\n", b""))
        self.assertTrue(data.endswith(b"\r\n"))

    def test_export_overwrites_existing_file(self):
        path = self.tmp_path / "calendar.ics"
        path.write_text("old content", encoding="utf-8")

        ics.export_ics([self.result], path, dtstamp=DTSTAMP)

        content = path.read_bytes().decode("utf-8")
        self.assertNotIn("old content", content)
        self.assertTrue(content.startswith("BEGIN:VCALENDAR\r\n"))

    def test_export_accepts_remind_days_string(self):
        path = self.tmp_path / "calendar.ics"

        ics.export_ics(
            [self.result], path, remind_days="7,1,0", dtstamp=DTSTAMP
        )

        content = path.read_bytes().decode("utf-8")
        self.assertIn("TRIGGER:-P7D\r\n", content)
        self.assertIn("TRIGGER:-P1D\r\n", content)
        self.assertIn("TRIGGER:PT0S\r\n", content)
        self.assertNotIn("-P5D", content)

    def test_export_failure_cleans_temp_file(self):
        target_dir = self.tmp_path / "as_directory"
        target_dir.mkdir()

        with self.assertRaises(OSError):
            ics.export_ics(
                [self.result], target_dir, dtstamp=DTSTAMP
            )

        self.assertEqual(list(self.tmp_path.glob(".ics_*.tmp")), [])


if __name__ == "__main__":
    unittest.main()
