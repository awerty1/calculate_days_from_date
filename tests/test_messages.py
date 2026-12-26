import re
import textwrap
import unittest
from datetime import date

from colorama import Fore, Style

from calcdays import domain
from calcdays.messages import MessageFormatter


# Characterization tests: expected strings (including ANSI codes) are written
# out explicitly instead of calling MessageFormatter, so formatting changes fail here.
STYLED_HASH = Style.BRIGHT + Fore.WHITE + "#"
RESET_ALL = Style.RESET_ALL
RESET = Fore.RESET

BLOCK_WIDTH = 80
DESCRIPTION_PREFIX = "Description: "
DESCRIPTION_INDENT = " " * len(DESCRIPTION_PREFIX)


def hash_symbols_for(label, block_width=None):
    width = max(BLOCK_WIDTH, len(label) + 8) if block_width is None else block_width
    hash_count = width - len(label) - 2
    left = hash_count // 2
    right = hash_count - left
    return {
        "console_top_left": STYLED_HASH * left + RESET_ALL,
        "console_top_right": STYLED_HASH * right + RESET_ALL,
        "console_bottom": STYLED_HASH * width + RESET_ALL,
        "file_top_left": "#" * left,
        "file_top_right": "#" * right,
        "file_bottom": "#" * width,
    }


def file_description(text, block_width=BLOCK_WIDTH):
    if not text or not text.strip():
        return f"{DESCRIPTION_PREFIX}NONE"
    available = block_width - len(DESCRIPTION_PREFIX)
    lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            if lines and lines[-1] != "":
                lines.append("")
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", line):
            sentence = sentence.strip()
            if sentence:
                lines.extend(
                    textwrap.wrap(
                        sentence,
                        width=available,
                        break_long_words=False,
                        break_on_hyphens=False,
                    )
                )
    while lines and lines[-1] == "":
        lines.pop()
    rendered = [f"{DESCRIPTION_PREFIX}{lines[0]}"]
    for line in lines[1:]:
        rendered.append(f"{DESCRIPTION_INDENT}{line}" if line else "")
    return "\n".join(rendered)


class TestMessageFormatterStaticTexts(unittest.TestCase):
    def setUp(self):
        self.msg = MessageFormatter()

    def test_manual_input_warning(self):
        expected = (
            f"{Fore.YELLOW}\n"
            "============================================================================\n"
            " CalcDays quick start:\n"
            "  M - enter events manually (no config file needed).\n"
            "  F - load events from date_calculation.json (or legacy\n"
            "      date_calculation.py) in the program/current folder; or pass\n"
            "      --config PATH, e.g. --config date_calculation_example.json.\n"
            " IMPORTANT: Manual input data is NOT saved to the source file automatically!\n"
            " You can optionally save it to a JSON config after manual input.\n"
            "============================================================================\n"
            f"{RESET_ALL}"
        )
        self.assertEqual(self.msg.manual_input_warning(), expected)

    def test_manual_mode_notice(self):
        expected = (
            f"{Fore.YELLOW}\n"
            "------------------------------------------------\n"
            " Notice: Manual input mode selected.\n"
            " Results will only be written to the report file.\n"
            " After input you can save events to a JSON config.\n"
            " Use file mode (F) to load that config next time.\n"
            "------------------------------------------------\n"
            f"{RESET_ALL}"
        )
        self.assertEqual(self.msg.manual_mode_notice(), expected)

    def test_save_manual_config_prompt(self):
        self.assertEqual(
            self.msg.save_manual_config_prompt(),
            f"Save these events to the JSON config? "
            f"({Fore.GREEN}Y{Fore.RESET}/{Fore.RED}N{Fore.RESET}): ",
        )

    def test_invalid_yes_no(self):
        self.assertEqual(
            self.msg.invalid_yes_no("xY"),
            f"{Fore.RED}Invalid input choice(xY). Please enter Y or N.{Fore.RESET}",
        )

    def test_config_path_prompt(self):
        self.assertEqual(
            self.msg.config_path_prompt("date_calculation.json"),
            f"Enter JSON config path (default: "
            f"{Fore.GREEN}date_calculation.json{Fore.RESET}, "
            f"or '{Fore.RED}Q{Fore.RESET}' to skip saving): ",
        )

    def test_existing_config_prompt(self):
        self.assertEqual(
            self.msg.existing_config_prompt("path.json"),
            f"Config file already exists: {Fore.YELLOW}path.json{Fore.RESET}\n"
            f"Append ({Fore.GREEN}A{Fore.RESET}), overwrite ({Fore.GREEN}O{Fore.RESET}) "
            f"or cancel ('{Fore.RED}Q{Fore.RESET}')? ",
        )

    def test_invalid_config_action(self):
        self.assertEqual(
            self.msg.invalid_config_action("x"),
            f"{Fore.RED}Invalid choice: {Fore.BLUE}x{Fore.RESET}"
            f"{Fore.RED}. Please enter A, O or Q.{Fore.RESET}",
        )

    def test_invalid_config_path(self):
        self.assertEqual(
            self.msg.invalid_config_path("foo.txt"),
            f"{Fore.RED}Config path must use the .json extension: "
            f"{Fore.BLUE}foo.txt{Fore.RESET}",
        )

    def test_manual_config_saved(self):
        self.assertEqual(
            self.msg.manual_config_saved("path.json"),
            f"{Fore.GREEN}Events saved to JSON config: path.json{Fore.RESET}",
        )

    def test_config_save_error(self):
        self.assertEqual(
            self.msg.config_save_error("boom"),
            f"{Fore.RED}Config save error: boom{Fore.RESET}",
        )

    def test_create_template_config_prompt(self):
        expected = (
            f"{Fore.YELLOW}No date_calculation.json or date_calculation.py found in "
            f"C:/app.{Fore.RESET}\n"
            f"Create date_calculation.json from the example template? "
            f"({Fore.GREEN}Y{Fore.RESET}/{Fore.RED}N{Fore.RESET}, default N): "
        )
        self.assertEqual(
            self.msg.create_template_config_prompt("C:/app"), expected
        )

    def test_config_template_created(self):
        expected = (
            f"{Fore.GREEN}Config template created: "
            f"C:/app/date_calculation.json{Fore.RESET}\n"
            "Edit the events in this file, then start CalcDays again and choose F."
        )
        self.assertEqual(
            self.msg.config_template_created("C:/app/date_calculation.json"),
            expected,
        )

    def test_config_create_error(self):
        self.assertEqual(
            self.msg.config_create_error("disk full"),
            f"{Fore.RED}Config template error: disk full{Fore.RESET}",
        )

    def test_invalid_input(self):
        self.assertEqual(
            self.msg.invalid_input("X"),
            f"{Fore.RED}Invalid input choice(X). Please enter M, F or Q.{RESET_ALL}",
        )

    def test_config_error(self):
        self.assertEqual(
            self.msg.config_error("Config lists must have equal length"),
            f"{Fore.RED}Config error: Config lists must have equal length{RESET}",
        )

    def test_exiting(self):
        self.assertEqual(
            self.msg.exiting(),
            f"{Fore.YELLOW}Exiting program...{RESET}",
        )

    def test_input_interrupted(self):
        self.assertEqual(
            self.msg.input_interrupted(),
            f"{Fore.YELLOW}Input interrupted. Exiting program...{RESET}",
        )

    def test_file_error(self):
        self.assertEqual(
            self.msg.file_error("disk full"),
            f"{Fore.RED}File error: disk full{RESET}",
        )

    def test_exit_prompt(self):
        self.assertEqual(
            self.msg.exit_prompt(),
            f"Press {Fore.GREEN}\"Enter\"{RESET} for exit...",
        )

    def test_invalid_date_format(self):
        expected = (
            f"{Fore.RED}Invalid date format: {Fore.BLUE}2023/07/30{Fore.RED}.{RESET} "
            f"{Fore.RED}Please provide a date in the format "
            f"'{Fore.BLUE}YYYY-MM-DD{Fore.RED}'{RESET}"
        )
        self.assertEqual(
            self.msg.invalid_date_format("2023/07/30"),
            expected,
        )

    def test_date_overflow(self):
        expected = (
            f"{Fore.RED}The result exceeds the maximum or minimum date value "
            f"that can be represented {Fore.BLUE}9999-12-31{RESET}"
        )
        self.assertEqual(
            self.msg.date_overflow("9999-12-31"),
            expected,
        )

    def test_mode_selection_prompt(self):
        self.assertEqual(
            self.msg.mode_selection_prompt(),
            f"Do you want to input manually ({Fore.GREEN}M{RESET}) or from a file "
            f"({Fore.GREEN}F{RESET})? (or '{Fore.RED}Q{RESET}' to quit): ",
        )

    def test_event_kind_prompt(self):
        expected = (
            f"Do you want to calculate days ({Fore.GREEN}I{RESET}) from a start date or "
            f"({Fore.GREEN}T{RESET}) until a target date? "
            f"(or '{Fore.RED}Q{RESET}' to quit): "
        )
        self.assertEqual(self.msg.event_kind_prompt(), expected)

    def test_manual_quit_hint(self):
        self.assertEqual(
            self.msg.manual_quit_hint(),
            f"{Fore.YELLOW}Enter 'Q' at any time to quit.{RESET}",
        )

    def test_input_start_date_prompt(self):
        expected = (
            f"Enter a list of start dates {Fore.GREEN}(YYYY-MM-DD){RESET}, "
            f"separated by a comma{Fore.GREEN}(,){RESET} "
            f"(or '{Fore.RED}Q{RESET}' to quit): "
        )
        self.assertEqual(self.msg.input_start_date_prompt(), expected)

    def test_input_num_days_prompt(self):
        expected = (
            f"Enter a list of numbers of days, separated by a comma{Fore.GREEN}(,){RESET} "
            f"(or '{Fore.RED}Q{RESET}' to quit): "
        )
        self.assertEqual(self.msg.input_num_days_prompt(), expected)

    def test_input_titles_prompt(self):
        expected = (
            f"Enter a list of titles, separated by a comma{Fore.GREEN}(,){RESET} "
            f"(or '{Fore.RED}Q{RESET}' to quit): "
        )
        self.assertEqual(self.msg.input_titles_prompt(), expected)

    def test_input_descriptions_prompt(self):
        expected = (
            f"Enter a list of descriptions, separated by a comma{Fore.GREEN}(,){RESET} "
            f"(or '{Fore.RED}Q{RESET}' to quit): "
        )
        self.assertEqual(self.msg.input_descriptions_prompt(), expected)

    def test_input_target_date_prompt(self):
        expected = (
            f"Enter a list of target dates {Fore.GREEN}(YYYY-MM-DD){RESET}, "
            f"separated by a comma{Fore.GREEN}(,){RESET} "
            f"(or '{Fore.RED}Q{RESET}' to quit): "
        )
        self.assertEqual(self.msg.input_target_date_prompt(), expected)

    def test_invalid_manual_date(self):
        expected = (
            f"{Fore.RED}Invalid date format: {Fore.BLUE}2025/01/01{RESET}. "
            f"Please enter dates in the correct format "
            f"{Fore.BLUE}(YYYY-MM-DD){RESET}."
        )
        self.assertEqual(self.msg.invalid_manual_date("2025/01/01"), expected)

    def test_invalid_num_days(self):
        expected = (
            f"{Fore.RED}Invalid input format: {Fore.BLUE}bad{RESET}. "
            f"Please enter numbers only.{RESET}"
        )
        self.assertEqual(self.msg.invalid_num_days("bad"), expected)

    def test_invalid_titles(self):
        expected = (
            f"{Fore.RED}Invalid input: {Fore.BLUE}['Title 1', '']{RESET}{Fore.RED}. "
            f"Please enter non-empty titles.{RESET}"
        )
        self.assertEqual(
            self.msg.invalid_titles(["Title 1", ""]),
            expected,
        )

    def test_invalid_list_lengths(self):
        expected = (
            f"{Fore.RED}Invalid input, length of start_dates:{RESET}{Fore.BLUE}2{RESET}"
            f"{Fore.RED}, num_days:{RESET}{Fore.BLUE}1{RESET}"
            f"{Fore.RED}, titles:{RESET}{Fore.BLUE}1{RESET}"
            f"{Fore.RED}, descriptions:{RESET}{Fore.BLUE}1{RESET}"
            f"{Fore.RED}. Number of elements in each list must be equal.{RESET}"
        )
        self.assertEqual(
            self.msg.invalid_list_lengths(2, 1, 1, 1),
            expected,
        )

    def test_event_header(self):
        symbols = self.msg.create_hash_symbols("test")
        self.assertEqual(
            self.msg.event_header(
                "test", symbols["console"]["top"], symbols["console"]["top_right"]
            ),
            f"\n{symbols['console']['top']} test {symbols['console']['top_right']}",
        )

    def test_event_details(self):
        expected = (
            f"You selected {Fore.RED}88{RESET} days from the date "
            f"{Fore.GREEN}2025-07-30{RESET}\n"
            f"Next payment date {Fore.RED}2025-10-26{RESET}, "
            f"{Fore.RED}38{RESET} days have passed!"
        )
        self.assertEqual(
            self.msg.event_details(88, "2025-07-30", "2025-10-26", 38),
            expected,
        )

    def test_event_details_file(self):
        expected = (
            "You selected 88 days from the date 2025-07-30\n"
            "Next payment date 2025-10-26, 38 days have passed!\n"
        )
        self.assertEqual(
            self.msg.event_details_file(88, "2025-07-30", "2025-10-26", 38),
            expected,
        )

    def test_payment_reminder(self):
        self.assertEqual(
            self.msg.payment_reminder(),
            "Don't forget to pay, otherwise you'll become poorer",
        )

    def test_event_footer(self):
        bottom = self.msg.create_hash_symbols("test")["console"]["bottom"]
        self.assertEqual(self.msg.event_footer(bottom), bottom + "\n")


class TestMessageFormatterHashSymbols(unittest.TestCase):
    def setUp(self):
        self.msg = MessageFormatter()

    def test_create_hash_symbols_console(self):
        symbols = self.msg.create_hash_symbols("test")
        # The label "test" leaves 74 hashes for a fixed 80-char block width.
        expected_console = {
            "top": (STYLED_HASH * 37) + RESET_ALL,
            "top_right": (STYLED_HASH * 37) + RESET_ALL,
            "bottom": (STYLED_HASH * 80) + RESET_ALL,
        }
        self.assertEqual(symbols["console"], expected_console)

    def test_create_hash_symbols_file(self):
        symbols = self.msg.create_hash_symbols("test")
        expected_file = {
            "top": "#" * 37,
            "top_right": "#" * 37,
            "bottom": "#" * 80,
        }
        self.assertEqual(symbols["file"], expected_file)
        for value in symbols["file"].values():
            self.assertNotIn("\x1b", value)

    def test_hash_symbols_use_fixed_width_for_short_labels(self):
        symbols = self.msg.create_hash_symbols("ab")
        self.assertEqual(symbols["file"]["bottom"], "#" * 80)
        self.assertEqual(symbols["file"]["top"], "#" * 38)
        self.assertEqual(symbols["file"]["top_right"], "#" * 38)

    def test_hash_symbols_expand_for_long_title(self):
        label = "x" * 80
        symbols = self.msg.create_hash_symbols(label)
        width = len(label) + 8
        self.assertEqual(symbols["file"]["bottom"], "#" * width)
        self.assertEqual(symbols["file"]["top"], "###")
        self.assertEqual(symbols["file"]["top_right"], "###")

    def test_hash_symbols_accept_explicit_width(self):
        symbols = self.msg.create_hash_symbols("test", width=90)
        self.assertEqual(symbols["file"]["bottom"], "#" * 90)
        self.assertEqual(symbols["file"]["top"], "#" * 42)
        self.assertEqual(symbols["file"]["top_right"], "#" * 42)


class TestMessageFormatterDescription(unittest.TestCase):
    def setUp(self):
        self.msg = MessageFormatter()

    def test_empty_description(self):
        self.assertEqual(
            self.msg.event_description(""),
            f"{Fore.YELLOW}Description: NONE{RESET}",
        )

    def test_single_sentence_description(self):
        self.assertEqual(
            self.msg.event_description("Simple description"),
            f"{Fore.YELLOW}Description: {RESET}Simple description",
        )

    def test_multi_sentence_description(self):
        # Continuation lines are aligned under the text after "Description: "
        # (13 spaces); this is pinned to catch formatting regressions.
        expected = (
            f"{Fore.YELLOW}Description: {RESET}First sentence.\n"
            "             Second sentence.\n"
            "             Third."
        )
        self.assertEqual(
            self.msg.event_description(
                "First sentence. Second sentence. Third."
            ),
            expected,
        )

    def test_description_without_final_dot(self):
        self.assertEqual(
            self.msg.event_description("One. Two"),
            f"{Fore.YELLOW}Description: {RESET}One.\n"
            "             Two",
        )

    def test_description_wraps_long_sentence_at_block_width(self):
        description = " ".join(f"word{i}" for i in range(1, 21))
        lines = textwrap.wrap(
            description,
            width=BLOCK_WIDTH - len(DESCRIPTION_PREFIX),
            break_long_words=False,
            break_on_hyphens=False,
        )
        expected = (
            f"{Fore.YELLOW}Description: {RESET}{lines[0]}\n"
            + "\n".join(f"{DESCRIPTION_INDENT}{line}" for line in lines[1:])
        )
        self.assertEqual(self.msg.event_description(description), expected)
        self.assertEqual(
            self.msg.description_file(description), file_description(description)
        )

    def test_description_preserves_explicit_newlines_and_blank_lines(self):
        description = "Line one.\nLine two\n\nParagraph two."
        expected = (
            f"{Fore.YELLOW}Description: {RESET}Line one.\n"
            f"{DESCRIPTION_INDENT}Line two\n"
            "\n"
            f"{DESCRIPTION_INDENT}Paragraph two."
        )
        self.assertEqual(self.msg.event_description(description), expected)
        self.assertEqual(
            self.msg.description_file(description),
            "Description: Line one.\n"
            "             Line two\n"
            "\n"
            "             Paragraph two.",
        )

    def test_description_file_uses_none_for_empty_description(self):
        self.assertEqual(self.msg.description_file(""), "Description: NONE")
        self.assertEqual(self.msg.description_file("   "), "Description: NONE")

    def test_report_block_width_uses_widest_event_label(self):
        long_title = "x" * 80
        events = [
            domain.Event.target("short", "", date(2027, 1, 15)),
            domain.Event.target(long_title, "", date(2027, 1, 15)),
        ]
        results = [domain.calculate_event(event, date(2026, 6, 15)) for event in events]

        width = self.msg.report_block_width(results)

        self.assertEqual(width, max(BLOCK_WIDTH, len(f"[2/2] {long_title}") + 8))
        self.assertEqual(self.msg.report_block_width([]), BLOCK_WIDTH)


class TestMessageFormatterRemainingStatuses(unittest.TestCase):
    def setUp(self):
        self.msg = MessageFormatter()

    def test_days_remaining_soon_zero(self):
        console_msg, file_msg = self.msg.days_remaining_soon("2025-09-06", 0)
        self.assertEqual(
            console_msg,
            f"Until the date {Fore.RED}2025-09-06{RESET} left "
            f"{Fore.RED}0{RESET} days!!!",
        )
        self.assertEqual(file_msg, "Until the date 2025-09-06 left 0 days!!!")

    def test_days_remaining_soon_boundary_five(self):
        console_msg, file_msg = self.msg.days_remaining_soon("2025-09-06", 5)
        self.assertEqual(
            console_msg,
            f"Until the date {Fore.RED}2025-09-06{RESET} left "
            f"{Fore.RED}5{RESET} days!!!",
        )
        self.assertEqual(file_msg, "Until the date 2025-09-06 left 5 days!!!")

    def test_days_passed(self):
        console_msg, file_msg = self.msg.days_passed("2025-09-02", -4)
        self.assertEqual(
            console_msg,
            f"After the date {Fore.RED}2025-09-02{RESET} has passed "
            f"{Fore.RED}4{RESET} days!!!",
        )
        self.assertEqual(
            file_msg,
            "After the date 2025-09-02 has passed 4 days!!!",
        )

    def test_days_remaining_long(self):
        console_msg, file_msg = self.msg.days_remaining_long()
        self.assertEqual(console_msg, "More than 5 days left before the date")
        self.assertEqual(file_msg, "More than 5 days left before the date")


class TestMessageFormatterBlocks(unittest.TestCase):
    def setUp(self):
        self.msg = MessageFormatter()
        self.today = date(2026, 6, 15)

    def _make_result(self, title, description, start_date, num_days):
        event = domain.Event.interval(title, description, start_date, num_days)
        return domain.calculate_event(event, self.today)

    def _make_target_result(self, title, description, target_date):
        event = domain.Event.target(title, description, target_date)
        return domain.calculate_event(event, self.today)

    def _labels(self, title, index=None, total=None):
        if index is None or total is None or total <= 1:
            return title, title
        plain = f"[{index}/{total}] {title}"
        console = f"{Fore.YELLOW}[{index}/{total}]{Fore.RESET} {title}"
        return plain, console

    def _expected_target_console_block(
        self,
        title,
        description_console,
        target_date,
        status_console,
        index=None,
        total=None,
    ):
        plain_label, console_label = self._labels(title, index, total)
        symbols = hash_symbols_for(plain_label)
        return (
            f"\n{symbols['console_top_left']} {console_label} "
            f"{symbols['console_top_right']}\n"
            f"{description_console}\n"
            f"Target date {Fore.RED}{target_date}{Fore.RESET}\n"
            f"{status_console}\n"
            "Don't forget to pay, otherwise you'll become poorer\n"
            f"{symbols['console_bottom']}\n"
        )

    def _expected_target_file_block(
        self,
        title,
        description,
        target_date,
        status_file,
        index=None,
        total=None,
    ):
        plain_label, _ = self._labels(title, index, total)
        symbols = hash_symbols_for(plain_label)
        return (
            f"\n{symbols['file_top_left']} {plain_label} "
            f"{symbols['file_top_right']}\n"
            f"{file_description(description)}\n"
            f"Target date {target_date}\n"
            f"{status_file}\n"
            "Don't forget to pay, otherwise you'll become poorer\n"
            f"{symbols['file_bottom']}\n"
        )

    def _expected_console_block(
        self,
        title,
        description_console,
        num_day,
        start_date,
        target_date,
        days_passed,
        status_console,
        index=None,
        total=None,
    ):
        plain_label, console_label = self._labels(title, index, total)
        symbols = hash_symbols_for(plain_label)
        return (
            f"\n{symbols['console_top_left']} {console_label} "
            f"{symbols['console_top_right']}\n"
            f"{description_console}\n"
            f"You selected {Fore.RED}{num_day}{RESET} days from the date "
            f"{Fore.GREEN}{start_date}{RESET}\n"
            f"Next payment date {Fore.RED}{target_date}{RESET}, "
            f"{Fore.RED}{days_passed}{RESET} days have passed!\n"
            f"{status_console}\n"
            "Don't forget to pay, otherwise you'll become poorer\n"
            f"{symbols['console_bottom']}\n"
        )

    def _expected_file_block(
        self,
        title,
        description,
        num_day,
        start_date,
        target_date,
        days_passed,
        status_file,
        index=None,
        total=None,
    ):
        plain_label, _ = self._labels(title, index, total)
        symbols = hash_symbols_for(plain_label)
        return (
            f"\n{symbols['file_top_left']} {plain_label} "
            f"{symbols['file_top_right']}\n"
            f"{file_description(description)}\n"
            f"You selected {num_day} days from the date {start_date}\n"
            f"Next payment date {target_date}, {days_passed} days have passed!\n"
            f"{status_file}\n"
            "Don't forget to pay, otherwise you'll become poorer\n"
            f"{symbols['file_bottom']}\n"
        )

    def test_console_event_block_soon(self):
        result = self._make_result(
            "today payment",
            "First sentence. Second sentence.",
            date(2026, 6, 10),
            5,
        )
        self.assertEqual(result.status, domain.RemainingStatus.SOON)
        description_console = (
            f"{Fore.YELLOW}Description: {RESET}First sentence.\n"
            "             Second sentence."
        )
        status_console = (
            f"Until the date {Fore.RED}2026-06-15{RESET} left "
            f"{Fore.RED}0{RESET} days!!!"
        )
        expected = self._expected_console_block(
            "today payment",
            description_console,
            5,
            "2026-06-10",
            "2026-06-15",
            5,
            status_console,
        )
        self.assertEqual(self.msg.console_event_block(result), expected)

    def test_console_event_block_long(self):
        result = self._make_result(
            "long payment", "Long desc", date(2026, 5, 1), 100
        )
        self.assertEqual(result.status, domain.RemainingStatus.LONG)
        expected = self._expected_console_block(
            "long payment",
            f"{Fore.YELLOW}Description: {RESET}Long desc",
            100,
            "2026-05-01",
            "2026-08-09",
            45,
            "More than 5 days left before the date",
        )
        self.assertEqual(self.msg.console_event_block(result), expected)

    def test_console_event_block_passed(self):
        result = self._make_result(
            "passed payment", "Passed desc", date(2026, 6, 1), 5
        )
        self.assertEqual(result.status, domain.RemainingStatus.PASSED)
        status_console = (
            f"After the date {Fore.RED}2026-06-06{RESET} has passed "
            f"{Fore.RED}9{RESET} days!!!"
        )
        expected = self._expected_console_block(
            "passed payment",
            f"{Fore.YELLOW}Description: {RESET}Passed desc",
            5,
            "2026-06-01",
            "2026-06-06",
            14,
            status_console,
        )
        self.assertEqual(self.msg.console_event_block(result), expected)

    def test_file_event_block_soon(self):
        result = self._make_result(
            "today payment",
            "First sentence. Second sentence.",
            date(2026, 6, 10),
            5,
        )
        expected = self._expected_file_block(
            "today payment",
            "First sentence. Second sentence.",
            5,
            "2026-06-10",
            "2026-06-15",
            5,
            "Until the date 2026-06-15 left 0 days!!!",
        )
        self.assertEqual(self.msg.file_event_block(result), expected)

    def test_file_event_block_long_and_passed(self):
        long_result = self._make_result(
            "long", "Long desc", date(2026, 5, 1), 100
        )
        self.assertEqual(
            self.msg.file_event_block(long_result),
            self._expected_file_block(
                "long",
                "Long desc",
                100,
                "2026-05-01",
                "2026-08-09",
                45,
                "More than 5 days left before the date",
            ),
        )

        passed_result = self._make_result(
            "passed", "Passed desc", date(2026, 6, 1), 5
        )
        self.assertEqual(
            self.msg.file_event_block(passed_result),
            self._expected_file_block(
                "passed",
                "Passed desc",
                5,
                "2026-06-01",
                "2026-06-06",
                14,
                "After the date 2026-06-06 has passed 9 days!!!",
            ),
        )

    def test_file_report_concatenates_event_blocks(self):
        soon = self._make_result(
            "alpha", "Alpha desc", date(2026, 6, 10), 8
        )
        passed = self._make_result(
            "beta", "Beta desc", date(2026, 6, 1), 5
        )
        expected = self._expected_file_block(
            "alpha",
            "Alpha desc",
            8,
            "2026-06-10",
            "2026-06-18",
            5,
            "Until the date 2026-06-18 left 3 days!!!",
            index=1,
            total=2,
        ) + self._expected_file_block(
            "beta",
            "Beta desc",
            5,
            "2026-06-01",
            "2026-06-06",
            14,
            "After the date 2026-06-06 has passed 9 days!!!",
            index=2,
            total=2,
        )
        self.assertEqual(self.msg.file_report([soon, passed]), expected)

    def test_file_report_empty(self):
        self.assertEqual(self.msg.file_report([]), "")

    def test_console_event_block_numbered_prefix_is_yellow(self):
        result = self._make_result(
            "alpha", "Alpha desc", date(2026, 6, 10), 8
        )
        expected = self._expected_console_block(
            "alpha",
            f"{Fore.YELLOW}Description: {RESET}Alpha desc",
            8,
            "2026-06-10",
            "2026-06-18",
            5,
            f"Until the date {Fore.RED}2026-06-18{RESET} left "
            f"{Fore.RED}3{RESET} days!!!",
            index=1,
            total=3,
        )

        block = self.msg.console_event_block(result, index=1, total=3)

        self.assertEqual(block, expected)
        header_line, footer_line = block.splitlines()[1], block.splitlines()[-1]
        self.assertIn(f"{Fore.YELLOW}[1/3]{Fore.RESET} alpha", header_line)
        self.assertEqual(footer_line.count("#"), BLOCK_WIDTH)

    def test_console_event_block_single_event_has_no_number(self):
        result = self._make_result(
            "alpha", "Alpha desc", date(2026, 6, 10), 8
        )
        expected = self._expected_console_block(
            "alpha",
            f"{Fore.YELLOW}Description: {RESET}Alpha desc",
            8,
            "2026-06-10",
            "2026-06-18",
            5,
            f"Until the date {Fore.RED}2026-06-18{RESET} left "
            f"{Fore.RED}3{RESET} days!!!",
        )

        self.assertEqual(
            self.msg.console_event_block(result, index=1, total=1), expected
        )

    def test_file_event_block_numbered_prefix_has_no_ansi(self):
        result = self._make_target_result(
            "beta", "Beta desc", date(2026, 6, 20)
        )
        expected = self._expected_target_file_block(
            "beta",
            "Beta desc",
            "2026-06-20",
            "Until the date 2026-06-20 left 5 days!!!",
            index=2,
            total=3,
        )

        block = self.msg.file_event_block(result, index=2, total=3)

        self.assertEqual(block, expected)
        self.assertNotIn("\x1b", block)
        self.assertIn("[2/3] beta", block)

    def test_file_report_single_event_has_no_number(self):
        result = self._make_target_result(
            "beta", "Beta desc", date(2026, 6, 20)
        )
        expected = self._expected_target_file_block(
            "beta",
            "Beta desc",
            "2026-06-20",
            "Until the date 2026-06-20 left 5 days!!!",
        )

        self.assertEqual(self.msg.file_report([result]), expected)

    def test_console_event_block_target_soon(self):
        result = self._make_target_result(
            "meter verification",
            "First sentence. Second sentence.",
            date(2026, 6, 20),
        )
        self.assertEqual(result.status, domain.RemainingStatus.SOON)
        description_console = (
            f"{Fore.YELLOW}Description: {RESET}First sentence.\n"
            "             Second sentence."
        )
        expected = self._expected_target_console_block(
            "meter verification",
            description_console,
            "2026-06-20",
            f"Until the date {Fore.RED}2026-06-20{RESET} left "
            f"{Fore.RED}5{RESET} days!!!",
        )
        self.assertEqual(self.msg.console_event_block(result), expected)

    def test_console_event_block_target_long(self):
        result = self._make_target_result(
            "card expiration", "", date(2027, 1, 15)
        )
        self.assertEqual(result.status, domain.RemainingStatus.LONG)
        expected = self._expected_target_console_block(
            "card expiration",
            f"{Fore.YELLOW}Description: NONE{RESET}",
            "2027-01-15",
            f"Until the date {Fore.RED}2027-01-15{RESET} left "
            f"{Fore.RED}214{RESET} days!!!",
        )
        self.assertEqual(self.msg.console_event_block(result), expected)

    def test_console_event_block_target_passed(self):
        result = self._make_target_result(
            "card expiration", "Card expired", date(2026, 6, 10)
        )
        self.assertEqual(result.status, domain.RemainingStatus.PASSED)
        expected = self._expected_target_console_block(
            "card expiration",
            f"{Fore.YELLOW}Description: {RESET}Card expired",
            "2026-06-10",
            f"After the date {Fore.RED}2026-06-10{RESET} has passed "
            f"{Fore.RED}5{RESET} days!!!",
        )
        self.assertEqual(self.msg.console_event_block(result), expected)

    def test_file_event_block_target_all_statuses(self):
        cases = [
            ("soon", date(2026, 6, 15), "Until the date 2026-06-15 left 0 days!!!"),
            ("long", date(2027, 1, 15), "Until the date 2027-01-15 left 214 days!!!"),
            ("passed", date(2026, 6, 10), "After the date 2026-06-10 has passed 5 days!!!"),
        ]
        for title, target_date, status_file in cases:
            with self.subTest(title=title):
                result = self._make_target_result(
                    title, "Desc", target_date
                )
                expected = self._expected_target_file_block(
                    title, "Desc", target_date.isoformat(), status_file
                )
                self.assertEqual(self.msg.file_event_block(result), expected)

    def test_file_report_mixed_interval_and_target_events(self):
        interval = self._make_result(
            "interval", "Interval desc", date(2026, 6, 10), 5
        )
        target = self._make_target_result(
            "target", "Target desc", date(2027, 1, 15)
        )
        expected = self._expected_file_block(
            "interval",
            "Interval desc",
            5,
            "2026-06-10",
            "2026-06-15",
            5,
            "Until the date 2026-06-15 left 0 days!!!",
            index=1,
            total=2,
        ) + self._expected_target_file_block(
            "target",
            "Target desc",
            "2027-01-15",
            "Until the date 2027-01-15 left 214 days!!!",
            index=2,
            total=2,
        )
        self.assertEqual(self.msg.file_report([interval, target]), expected)

    def test_block_titles_are_stripped(self):
        result = self._make_target_result(
            "  padded title  ", "Desc", date(2027, 1, 15)
        )
        block = self.msg.file_event_block(result)
        header = block.splitlines()[1]
        self.assertNotIn("  padded title  ", header)
        self.assertIn(" padded title ", header)

    def test_all_blocks_use_same_width_when_one_title_is_long(self):
        long_title = "x" * 85
        first = self._make_target_result("short", "Desc", date(2027, 1, 15))
        second = self._make_target_result(long_title, "Desc", date(2027, 1, 15))
        results = [first, second]
        width = max(
            BLOCK_WIDTH,
            len(f"[2/2] {long_title}") + 8,
        )

        report = self.msg.file_report(results)
        lines = [line for line in report.splitlines() if line]
        top_lines = [line for line in lines if line.startswith("#") and " " in line]
        bottom_lines = [
            line for line in lines
            if line and set(line) == {"#"} and len(line) == width
        ]
        self.assertEqual(len(top_lines), 2)
        self.assertEqual(len(bottom_lines), 2)
        for line in top_lines:
            self.assertEqual(len(line), width)

        console_blocks = [
            self.msg.console_event_block(
                result, index=index, total=2, width=width
            )
            for index, result in enumerate(results, start=1)
        ]
        for block in console_blocks:
            header_line = block.splitlines()[1]
            plain_header = re.sub(r"\x1b\[[0-9;]*m", "", header_line)
            self.assertEqual(len(plain_header), width)


class TestMessageFormatterRepeatLine(unittest.TestCase):
    def setUp(self):
        self.msg = MessageFormatter()

    def test_non_repeating_event_has_no_repeat_line(self):
        event = domain.Event.target("rent", "", date(2026, 1, 31))
        self.assertIsNone(self.msg.repeat_line(event))

    def test_simple_period_labels(self):
        expected = {
            domain.RepeatPeriod.DAILY: "daily",
            domain.RepeatPeriod.WEEKLY: "weekly",
            domain.RepeatPeriod.MONTHLY: "monthly",
            domain.RepeatPeriod.QUARTERLY: "quarterly",
            domain.RepeatPeriod.YEARLY: "yearly",
        }
        for period, label in expected.items():
            with self.subTest(period=period):
                event = domain.Event.target(
                    "rent", "", date(2026, 1, 31), repeat=period
                )
                console_msg, file_msg = self.msg.repeat_line(event)
                self.assertEqual(
                    console_msg,
                    f"{Fore.YELLOW}Repeats: {Fore.GREEN}{label}{Fore.RESET}",
                )
                self.assertEqual(file_msg, f"Repeats: {label}")

    def test_interval_and_until_suffix(self):
        event = domain.Event.target(
            "rent",
            "",
            date(2026, 1, 31),
            repeat=domain.RepeatPeriod.QUARTERLY,
            repeat_interval=2,
            repeat_until=date(2027, 12, 31),
        )
        console_msg, file_msg = self.msg.repeat_line(event)

        self.assertEqual(
            console_msg,
            f"{Fore.YELLOW}Repeats: {Fore.GREEN}"
            f"every 2 quarters until 2027-12-31{Fore.RESET}",
        )
        self.assertEqual(
            file_msg, "Repeats: every 2 quarters until 2027-12-31"
        )

    def test_repeating_blocks_include_repeat_line(self):
        event = domain.Event.target(
            "rent",
            "Rent",
            date(2026, 1, 31),
            repeat=domain.RepeatPeriod.MONTHLY,
            repeat_until=date(2026, 12, 31),
        )
        result = domain.calculate_event(event, date(2026, 3, 1))
        console_block = self.msg.console_event_block(result)
        file_block = self.msg.file_event_block(result)

        self.assertEqual(result.target_date, date(2026, 3, 31))
        console_repeat = (
            f"{Fore.YELLOW}Repeats: {Fore.GREEN}"
            f"monthly until 2026-12-31{Fore.RESET}"
        )
        self.assertIn(f"\n{console_repeat}\n", console_block)
        self.assertIn(
            f"Target date {Fore.RED}2026-03-31{Fore.RESET}\n"
            f"{console_repeat}\n",
            console_block,
        )
        self.assertIn(
            "Target date 2026-03-31\n"
            "Repeats: monthly until 2026-12-31\n",
            file_block,
        )
        self.assertNotIn("\x1b", file_block)

    def test_repeating_interval_block_uses_occurrence_start_date(self):
        event = domain.Event.interval(
            "phone",
            "Phone",
            date(2026, 1, 1),
            10,
            repeat=domain.RepeatPeriod.MONTHLY,
        )
        result = domain.calculate_event(event, date(2026, 2, 1))
        console_block = self.msg.console_event_block(result)
        file_block = self.msg.file_event_block(result)

        self.assertEqual(result.target_date, date(2026, 2, 11))
        self.assertIn(
            f"You selected {Fore.RED}10{Fore.RESET} days from the date "
            f"{Fore.GREEN}2026-02-01{Fore.RESET}",
            console_block,
        )
        self.assertIn(
            "You selected 10 days from the date 2026-02-01\n"
            "Next payment date 2026-02-11, 0 days have passed!\n"
            "Repeats: monthly\n",
            file_block,
        )

    def test_non_repeating_block_has_no_repeat_line(self):
        event = domain.Event.target("rent", "Rent", date(2026, 3, 31))
        result = domain.calculate_event(event, date(2026, 3, 1))
        self.assertNotIn("Repeats:", self.msg.console_event_block(result))
        self.assertNotIn("Repeats:", self.msg.file_event_block(result))


class TestMessageFormatterIcsMessages(unittest.TestCase):
    def setUp(self):
        self.msg = MessageFormatter()

    def test_ics_saved_message(self):
        self.assertEqual(
            self.msg.ics_saved("reports/calendar.ics"),
            f"{Fore.GREEN}ICS calendar saved: reports/calendar.ics{Fore.RESET}",
        )

    def test_ics_overwritten_message(self):
        self.assertEqual(
            self.msg.ics_overwritten("reports/calendar.ics"),
            f"{Fore.GREEN}ICS calendar overwritten: reports/calendar.ics"
            f"{Fore.RESET}",
        )

    def test_export_ics_prompt(self):
        self.assertEqual(
            self.msg.export_ics_prompt(),
            f"Export upcoming events to .ics calendar? "
            f"({Fore.GREEN}Y{Fore.RESET}/{Fore.RED}N{Fore.RESET}): ",
        )

    def test_ics_path_prompt(self):
        self.assertEqual(
            self.msg.ics_path_prompt("app/ics/calendar.ics"),
            f"Enter .ics file path (default: "
            f"{Fore.GREEN}app/ics/calendar.ics{Fore.RESET}, "
            f"or '{Fore.RED}Q{Fore.RESET}' to skip): ",
        )

    def test_invalid_ics_path(self):
        self.assertEqual(
            self.msg.invalid_ics_path("bad.txt"),
            f"{Fore.RED}ICS path must use the .ics extension: "
            f"{Fore.BLUE}bad.txt{Fore.RESET}",
        )

    def test_existing_ics_prompt(self):
        self.assertEqual(
            self.msg.existing_ics_prompt("app/ics/calendar.ics"),
            f"ICS file already exists: {Fore.YELLOW}app/ics/calendar.ics{Fore.RESET}\n"
            f"Overwrite ({Fore.GREEN}O{Fore.RESET}) or cancel "
            f"('{Fore.RED}Q{Fore.RESET}')? ",
        )

    def test_invalid_ics_action(self):
        self.assertEqual(
            self.msg.invalid_ics_action("X"),
            f"{Fore.RED}Invalid choice: {Fore.BLUE}X{Fore.RESET}"
            f"{Fore.RED}. Please enter O or Q.{Fore.RESET}",
        )

    def test_invalid_remind_days_message(self):
        self.assertEqual(
            self.msg.invalid_remind_days("bad value"),
            f"{Fore.RED}Invalid --remind-days: bad value{Fore.RESET}",
        )


if __name__ == "__main__":
    unittest.main()
