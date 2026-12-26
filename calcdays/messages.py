import re
import textwrap

from colorama import Fore, Style

from .domain import EventKind, RemainingStatus, RepeatPeriod

""" File for functions with MSGs frm main.py """


class MessageFormatter:
    def __init__(self):
        # Constants for formatting
        self.sep_gl = "="
        self.sep_m = "-"
        self.newline = "\n"
        self.sep_count_m = 48
        # Event block width (inner content width for the border/description)
        self.block_width = 80
        self.min_hash_side = 3
        self.description_prefix = "Description: "

    def _block_width_for_label(self, label):
        """Return a block width that fits label with at least min_hash_side."""
        return max(
            self.block_width,
            len(label) + 2 + 2 * self.min_hash_side,
        )

    def report_block_width(self, results):
        """Return the common block width for all results in a report."""
        if not results:
            return self.block_width
        total = len(results)
        return max(
            self._block_width_for_label(
                self._event_label(result.event.title, index, total)
            )
            for index, result in enumerate(results, start=1)
        )

    def create_hash_symbols(self, title, width=None):
        """Generates all hash symbols for formatting with fixed block width."""
        if width is None:
            block_width = self._block_width_for_label(title)
        else:
            block_width = max(width, len(title) + 2)
        hash_count = block_width - len(title) - 2
        left_count = hash_count // 2
        right_count = hash_count - left_count
        style_br_fore_wt = Style.BRIGHT + Fore.WHITE + "#"
        return {
            'console': {
                'top': style_br_fore_wt * left_count + Style.RESET_ALL,
                'top_right': style_br_fore_wt * right_count + Style.RESET_ALL,
                'bottom': style_br_fore_wt * block_width + Style.RESET_ALL
            },
            'file': {
                'top': "#" * left_count,
                'top_right': "#" * right_count,
                'bottom': "#" * block_width
            }
        }

    def manual_input_warning(self):
        """Quick-start notice shown before the input mode prompt"""
        lines = [
            " CalcDays quick start:",
            "  M - enter events manually (no config file needed).",
            "  F - load events from date_calculation.json (or legacy",
            "      date_calculation.py) in the program/current folder; or pass",
            "      --config PATH, e.g. --config date_calculation_example.json.",
            " IMPORTANT: Manual input data is NOT saved to the source file automatically!",
            " You can optionally save it to a JSON config after manual input.",
        ]
        separator = self.sep_gl * max(len(line) for line in lines)
        return (
            f"{Fore.YELLOW}{self.newline}{separator}{self.newline}"
            f"{self.newline.join(lines)}{self.newline}"
            f"{separator}{self.newline}{Style.RESET_ALL}"
        )

    def manual_mode_notice(self):
        """Manual mode selection notification"""
        return (
            f"{Fore.YELLOW}{self.newline}{self.sep_m * self.sep_count_m}{self.newline}"
            f" Notice: Manual input mode selected.{self.newline}"
            f" Results will only be written to the report file.{self.newline}"
            f" After input you can save events to a JSON config.{self.newline}"
            f" Use file mode (F) to load that config next time.{self.newline}"
            f"{self.sep_m * self.sep_count_m}{self.newline}{Style.RESET_ALL}"
        )

    def invalid_input(self, input_choice):
        """Message about incorrect input"""
        return f"{Fore.RED}Invalid input choice({input_choice}). Please enter M, F or Q.{Style.RESET_ALL}"

    def config_error(self, error):
        """Message about invalid file-based configuration"""
        return f"{Fore.RED}Config error: {error}{Fore.RESET}"

    def file_error(self, error):
        """Message about a report file operation failure"""
        return f"{Fore.RED}File error: {error}{Fore.RESET}"

    def exiting(self):
        """Message shown when the program exits"""
        return f"{Fore.YELLOW}Exiting program...{Fore.RESET}"

    def input_interrupted(self):
        """Message shown when console input is interrupted or closed"""
        return f"{Fore.YELLOW}Input interrupted. Exiting program...{Fore.RESET}"

    def exit_prompt(self):
        """Prompt to wait for Enter before closing the console"""
        return f"Press {Fore.GREEN}\"Enter\"{Fore.RESET} for exit..."

    def invalid_date_format(self, date_str):
        """Message about an invalid date format"""
        return (
            f"{Fore.RED}Invalid date format: {Fore.BLUE}{date_str}{Fore.RED}.{Fore.RESET} "
            f"{Fore.RED}Please provide a date in the format "
            f"'{Fore.BLUE}YYYY-MM-DD{Fore.RED}'{Fore.RESET}"
        )

    def date_overflow(self, start_date):
        """Message about a date calculation overflow"""
        return (
            f"{Fore.RED}The result exceeds the maximum or minimum date value "
            f"that can be represented {Fore.BLUE}{start_date}{Fore.RESET}"
        )

    def mode_selection_prompt(self):
        """Mode selection message"""
        return (
            f"Do you want to input manually ({Fore.GREEN}M{Fore.RESET}) or from a file "
            f"({Fore.GREEN}F{Fore.RESET})? (or '{Fore.RED}Q{Fore.RESET}' to quit): "
        )

    def manual_quit_hint(self):
        """Hint that Q quits at any input prompt"""
        return f"{Fore.YELLOW}Enter 'Q' at any time to quit.{Fore.RESET}"

    def event_kind_prompt(self):
        """Prompt for choosing the event calculation type"""
        return (
            f"Do you want to calculate days ({Fore.GREEN}I{Fore.RESET}) from a start date or "
            f"({Fore.GREEN}T{Fore.RESET}) until a target date? "
            f"(or '{Fore.RED}Q{Fore.RESET}' to quit): "
        )

    def invalid_event_kind(self, choice):
        """Message about an invalid event calculation type"""
        return (
            f"{Fore.RED}Invalid choice: {Fore.BLUE}{choice}{Fore.RESET}"
            f"{Fore.RED}. Please enter I, T or Q.{Fore.RESET}"
        )

    def save_manual_config_prompt(self):
        """Prompt to optionally save manual events to a JSON config"""
        return (
            f"Save these events to the JSON config? "
            f"({Fore.GREEN}Y{Fore.RESET}/{Fore.RED}N{Fore.RESET}): "
        )

    def invalid_yes_no(self, choice):
        """Message about an invalid yes/no choice"""
        return (
            f"{Fore.RED}Invalid input choice({choice}). Please enter Y or N.{Fore.RESET}"
        )

    def create_template_config_prompt(self, base):
        """Prompt to create date_calculation.json from the example template"""
        return (
            f"{Fore.YELLOW}No date_calculation.json or date_calculation.py found in "
            f"{base}.{Fore.RESET}{self.newline}"
            f"Create date_calculation.json from the example template? "
            f"({Fore.GREEN}Y{Fore.RESET}/{Fore.RED}N{Fore.RESET}, default N): "
        )

    def config_template_created(self, path):
        """Message shown after creating a JSON config template"""
        return (
            f"{Fore.GREEN}Config template created: {path}{Fore.RESET}"
            f"{self.newline}"
            "Edit the events in this file, then start CalcDays again and choose F."
        )

    def config_create_error(self, error):
        """Message about a failure to create the JSON config template"""
        return f"{Fore.RED}Config template error: {error}{Fore.RESET}"

    def config_path_prompt(self, default_path):
        """Prompt for the JSON config path to save manual events to"""
        return (
            f"Enter JSON config path (default: {Fore.GREEN}{default_path}{Fore.RESET}, "
            f"or '{Fore.RED}Q{Fore.RESET}' to skip saving): "
        )

    def existing_config_prompt(self, path):
        """Prompt for the action when the target config already exists"""
        return (
            f"Config file already exists: {Fore.YELLOW}{path}{Fore.RESET}{self.newline}"
            f"Append ({Fore.GREEN}A{Fore.RESET}), overwrite ({Fore.GREEN}O{Fore.RESET}) "
            f"or cancel ('{Fore.RED}Q{Fore.RESET}')? "
        )

    def invalid_config_action(self, choice):
        """Message about an invalid existing-config action"""
        return (
            f"{Fore.RED}Invalid choice: {Fore.BLUE}{choice}{Fore.RESET}"
            f"{Fore.RED}. Please enter A, O or Q.{Fore.RESET}"
        )

    def invalid_config_path(self, path):
        """Message about a config path with an unsupported extension"""
        return (
            f"{Fore.RED}Config path must use the .json extension: "
            f"{Fore.BLUE}{path}{Fore.RESET}"
        )

    def manual_config_saved(self, path):
        """Message shown after manual events were saved to a JSON config"""
        return f"{Fore.GREEN}Events saved to JSON config: {path}{Fore.RESET}"

    def config_save_error(self, error):
        """Message about a failure to save manual events to a JSON config"""
        return f"{Fore.RED}Config save error: {error}{Fore.RESET}"

    def ics_saved(self, path):
        """Message shown after events were exported to a new .ics file"""
        return f"{Fore.GREEN}ICS calendar saved: {path}{Fore.RESET}"

    def ics_overwritten(self, path):
        """Message shown after an existing .ics file was overwritten"""
        return (
            f"{Fore.GREEN}ICS calendar overwritten: {path}{Fore.RESET}"
        )

    def export_ics_prompt(self):
        """Prompt to optionally export upcoming events to an .ics calendar"""
        return (
            f"Export upcoming events to .ics calendar? "
            f"({Fore.GREEN}Y{Fore.RESET}/{Fore.RED}N{Fore.RESET}): "
        )

    def ics_path_prompt(self, default_path):
        """Prompt for the .ics file path"""
        return (
            f"Enter .ics file path (default: {Fore.GREEN}{default_path}{Fore.RESET}, "
            f"or '{Fore.RED}Q{Fore.RESET}' to skip): "
        )

    def invalid_ics_path(self, path):
        """Message about an .ics path with an unsupported extension"""
        return (
            f"{Fore.RED}ICS path must use the .ics extension: "
            f"{Fore.BLUE}{path}{Fore.RESET}"
        )

    def existing_ics_prompt(self, path):
        """Prompt for the action when the target .ics file already exists"""
        return (
            f"ICS file already exists: {Fore.YELLOW}{path}{Fore.RESET}{self.newline}"
            f"Overwrite ({Fore.GREEN}O{Fore.RESET}) or cancel "
            f"('{Fore.RED}Q{Fore.RESET}')? "
        )

    def invalid_ics_action(self, choice):
        """Message about an invalid existing-.ics action"""
        return (
            f"{Fore.RED}Invalid choice: {Fore.BLUE}{choice}{Fore.RESET}"
            f"{Fore.RED}. Please enter O or Q.{Fore.RESET}"
        )

    def invalid_remind_days(self, error):
        """Message about an invalid --remind-days value"""
        return f"{Fore.RED}Invalid --remind-days: {error}{Fore.RESET}"

    def input_start_date_prompt(self):
        """Prompt for a list of start dates"""
        return (
            f"Enter a list of start dates {Fore.GREEN}(YYYY-MM-DD){Fore.RESET}, "
            f"separated by a comma{Fore.GREEN}(,){Fore.RESET} "
            f"(or '{Fore.RED}Q{Fore.RESET}' to quit): "
        )

    def input_num_days_prompt(self):
        """Prompt for a list of numbers of days"""
        return (
            f"Enter a list of numbers of days, separated by a comma{Fore.GREEN}(,){Fore.RESET} "
            f"(or '{Fore.RED}Q{Fore.RESET}' to quit): "
        )

    def input_target_date_prompt(self):
        """Prompt for a list of target dates"""
        return (
            f"Enter a list of target dates {Fore.GREEN}(YYYY-MM-DD){Fore.RESET}, "
            f"separated by a comma{Fore.GREEN}(,){Fore.RESET} "
            f"(or '{Fore.RED}Q{Fore.RESET}' to quit): "
        )

    def input_titles_prompt(self):
        """Prompt for a list of titles"""
        return (
            f"Enter a list of titles, separated by a comma{Fore.GREEN}(,){Fore.RESET} "
            f"(or '{Fore.RED}Q{Fore.RESET}' to quit): "
        )

    def input_descriptions_prompt(self):
        """Prompt for a list of descriptions"""
        return (
            f"Enter a list of descriptions, separated by a comma{Fore.GREEN}(,){Fore.RESET} "
            f"(or '{Fore.RED}Q{Fore.RESET}' to quit): "
        )

    def invalid_manual_date(self, date_str):
        """Message about an invalid date during manual input"""
        return (
            f"{Fore.RED}Invalid date format: {Fore.BLUE}{date_str}{Fore.RESET}. "
            f"Please enter dates in the correct format "
            f"{Fore.BLUE}(YYYY-MM-DD){Fore.RESET}."
        )

    def invalid_num_days(self, error):
        """Message about non-numeric days during manual input"""
        return (
            f"{Fore.RED}Invalid input format: {Fore.BLUE}{error}{Fore.RESET}. "
            f"Please enter numbers only.{Fore.RESET}"
        )

    def invalid_titles(self, titles):
        """Message about empty titles during manual input"""
        return (
            f"{Fore.RED}Invalid input: {Fore.BLUE}{titles}{Fore.RESET}{Fore.RED}. "
            f"Please enter non-empty titles.{Fore.RESET}"
        )

    def invalid_list_lengths(
        self, start_dates_count, num_days_count, titles_count, descriptions_count
    ):
        """Message about mismatched list lengths in manual input"""
        return (
            f"{Fore.RED}Invalid input, length of start_dates:{Fore.RESET}{Fore.BLUE}{start_dates_count}{Fore.RESET}"
            f"{Fore.RED}, num_days:{Fore.RESET}{Fore.BLUE}{num_days_count}{Fore.RESET}"
            f"{Fore.RED}, titles:{Fore.RESET}{Fore.BLUE}{titles_count}{Fore.RESET}"
            f"{Fore.RED}, descriptions:{Fore.RESET}{Fore.BLUE}{descriptions_count}{Fore.RESET}"
            f"{Fore.RED}. Number of elements in each list must be equal.{Fore.RESET}"
        )

    def invalid_target_list_lengths(
        self, target_dates_count, titles_count, descriptions_count
    ):
        """Message about mismatched list lengths for target events"""
        return (
            f"{Fore.RED}Invalid input, length of target_dates:{Fore.RESET}{Fore.BLUE}{target_dates_count}{Fore.RESET}"
            f"{Fore.RED}, titles:{Fore.RESET}{Fore.BLUE}{titles_count}{Fore.RESET}"
            f"{Fore.RED}, descriptions:{Fore.RESET}{Fore.BLUE}{descriptions_count}{Fore.RESET}"
            f"{Fore.RED}. Number of elements in each list must be equal.{Fore.RESET}"
        )

    def event_header(self, title, hash_symbol_top, hash_symbol_top_right=None):
        """Event Title"""
        if hash_symbol_top_right is None:
            hash_symbol_top_right = hash_symbol_top
        return f"\n{hash_symbol_top} {title} {hash_symbol_top_right}"

    def _event_label(self, title, index=None, total=None):
        """Return the plain event header label with an optional [N/M] prefix."""
        title = title.strip()
        if index is None or total is None or total <= 1:
            return title
        return f"[{index}/{total}] {title}"

    def _console_event_label(self, title, index=None, total=None):
        """Return the console event header label with a yellow number prefix."""
        title = title.strip()
        if index is None or total is None or total <= 1:
            return title
        return f"{Fore.YELLOW}[{index}/{total}]{Fore.RESET} {title}"

    def event_details(self, num_day, start_date_str, result_date, days_passed):
        """Event details"""
        return (
            f"You selected {Fore.RED}{num_day}{Fore.RESET} "
            f"days from the date {Fore.GREEN}{start_date_str}{Fore.RESET}{self.newline}"
            f"Next payment date {Fore.RED}{result_date}{Fore.RESET}, "
            f"{Fore.RED}{days_passed}{Fore.RESET} days have passed!"
        )

    def event_details_file(self, num_day, start_date_str, result_date, days_passed):
        """Event details 4 file"""
        return (
            f"You selected {num_day} days from the date {start_date_str}{self.newline}"
            f"Next payment date {result_date}, {days_passed} days have passed!{self.newline}"
        )

    def target_date_details(self, target_date):
        """Target date line for console and report file"""
        console_msg = f"Target date {Fore.RED}{target_date}{Fore.RESET}"
        file_msg = f"Target date {target_date}{self.newline}"
        return console_msg, file_msg

    def payment_reminder(self):
        """Payment reminder"""
        return "Don't forget to pay, otherwise you'll become poorer"

    def event_footer(self, hash_symbol_bot):
        """Event Footer"""
        return f"{hash_symbol_bot}{self.newline}"

    def days_remaining_soon(self, result_date, days_remaining):
        """Message with the exact number of days remaining before the date"""
        msg = (
            f"Until the date {Fore.RED}{result_date}{Fore.RESET} "
            f"left {Fore.RED}{days_remaining}{Fore.RESET} days!!!"
        )
        file_msg = f"Until the date {result_date} left {days_remaining} days!!!"
        return msg, file_msg

    def days_passed(self, result_date, days_passed):
        """Message when the date has already passed"""
        msg = (
            f"After the date {Fore.RED}{result_date}{Fore.RESET} "
            f"has passed {Fore.RED}{abs(days_passed)}{Fore.RESET} days!!!"
        )
        file_msg = f"After the date {result_date} has passed {abs(days_passed)} days!!!"
        return msg, file_msg

    def days_remaining_long(self):
        """Message when more than 5 days remain"""
        msg = "More than 5 days left before the date"
        file_msg = msg  # 4 file same msg
        return msg, file_msg

    def repeat_line(self, event):
        """Return (console_msg, file_msg) describing recurrence, or None."""
        period = event.repeat
        if period is None:
            return None

        if event.repeat_interval == 1:
            labels = {
                RepeatPeriod.DAILY: "daily",
                RepeatPeriod.WEEKLY: "weekly",
                RepeatPeriod.MONTHLY: "monthly",
                RepeatPeriod.QUARTERLY: "quarterly",
                RepeatPeriod.YEARLY: "yearly",
            }
            text = labels[period]
        else:
            units = {
                RepeatPeriod.DAILY: ("day", "days"),
                RepeatPeriod.WEEKLY: ("week", "weeks"),
                RepeatPeriod.MONTHLY: ("month", "months"),
                RepeatPeriod.QUARTERLY: ("quarter", "quarters"),
                RepeatPeriod.YEARLY: ("year", "years"),
            }
            _, plural = units[period]
            text = f"every {event.repeat_interval} {plural}"

        if event.repeat_until is not None:
            text += f" until {event.repeat_until.isoformat()}"
        console_msg = (
            f"{Fore.YELLOW}Repeats: {Fore.GREEN}{text}{Fore.RESET}"
        )
        return console_msg, f"Repeats: {text}"

    def _description_lines(self, description, width=None):
        """Wrap a description into content lines with preserved line breaks."""
        if not description or not description.strip():
            return []
        block_width = self.block_width if width is None else width
        available = max(1, block_width - len(self.description_prefix))
        lines = []
        for raw_line in description.splitlines():
            line = raw_line.strip()
            if not line:
                if lines and lines[-1] != "":
                    lines.append("")
                continue
            sentences = re.split(r"(?<=[.!?])\s+", line)
            for sentence in sentences:
                sentence = sentence.strip()
                if not sentence:
                    continue
                wrapped = textwrap.wrap(
                    sentence,
                    width=available,
                    break_long_words=False,
                    break_on_hyphens=False,
                )
                lines.extend(wrapped or [""])
        while lines and lines[-1] == "":
            lines.pop()
        return lines

    def event_description(self, description, width=None):
        """Format event description for console with sentence lines and wrapping."""
        lines = self._description_lines(description, width=width)
        if not lines:
            return f"{Fore.YELLOW}Description: NONE{Fore.RESET}"

        indent = " " * len(self.description_prefix)
        formatted_lines = [
            f"{Fore.YELLOW}{self.description_prefix}{Fore.RESET}{lines[0]}"
        ]
        for line in lines[1:]:
            formatted_lines.append(f"{indent}{line}" if line else "")
        return "\n".join(formatted_lines)

    def description_file(self, description, width=None):
        """Format event description for the report file without colors."""
        lines = self._description_lines(description, width=width)
        if not lines:
            return f"{self.description_prefix}NONE"

        indent = " " * len(self.description_prefix)
        formatted_lines = [f"{self.description_prefix}{lines[0]}"]
        for line in lines[1:]:
            formatted_lines.append(f"{indent}{line}" if line else "")
        return "\n".join(formatted_lines)

    def _status_messages(self, result):
        """Return (console_msg, file_msg) for a calculated event result."""
        result_date = result.target_date.isoformat()
        if result.status == RemainingStatus.PASSED:
            return self.days_passed(result_date, result.days_until)
        if (
            result.status == RemainingStatus.SOON
            or result.event.kind == EventKind.TARGET
        ):
            return self.days_remaining_soon(result_date, result.days_until)
        return self.days_remaining_long()

    def console_event_block(self, result, index=None, total=None, width=None):
        """Render the complete console block for a calculated event."""
        event = result.event
        result_date = result.target_date.isoformat()
        plain_label = self._event_label(event.title, index, total)
        display_label = self._console_event_label(event.title, index, total)
        block_width = (
            self._block_width_for_label(plain_label) if width is None else width
        )
        hash_symbols = self.create_hash_symbols(plain_label, width=block_width)
        status_console, _ = self._status_messages(result)

        if event.kind == EventKind.INTERVAL:
            occurrence_start = result.occurrence_start_date or event.start_date
            details_console = self.event_details(
                event.num_days,
                occurrence_start.isoformat(),
                result_date,
                result.days_since_start,
            )
        else:
            details_console, _ = self.target_date_details(result_date)

        repeat = self.repeat_line(event)
        lines = [
            self.event_header(
                display_label,
                hash_symbols['console']['top'],
                hash_symbols['console']['top_right'],
            ),
            self.event_description(event.description, width=block_width),
            details_console,
        ]
        if repeat is not None:
            lines.append(repeat[0])
        lines.extend([
            status_console,
            self.payment_reminder(),
            self.event_footer(hash_symbols['console']['bottom']),
        ])
        return "\n".join(lines)

    def file_event_block(self, result, index=None, total=None, width=None):
        """Render the report-file block for a calculated event."""
        event = result.event
        result_date = result.target_date.isoformat()
        label = self._event_label(event.title, index, total)
        block_width = self._block_width_for_label(label) if width is None else width
        hash_symbols = self.create_hash_symbols(label, width=block_width)
        _, status_file = self._status_messages(result)

        if event.kind == EventKind.INTERVAL:
            occurrence_start = result.occurrence_start_date or event.start_date
            details_file = self.event_details_file(
                event.num_days,
                occurrence_start.isoformat(),
                result_date,
                result.days_since_start,
            )
        else:
            _, details_file = self.target_date_details(result_date)

        repeat = self.repeat_line(event)
        repeat_file = f"{repeat[1]}\n" if repeat is not None else ""
        return (
            f"\n{hash_symbols['file']['top']} {label} "
            f"{hash_symbols['file']['top_right']}\n"
            f"{self.description_file(event.description, width=block_width)}\n"
            f"{details_file}"
            f"{repeat_file}"
            f"{status_file}\n"
            f"{self.payment_reminder()}{self.newline}"
            f"{hash_symbols['file']['bottom']}\n"
        )

    def file_report(self, results, width=None):
        """Render the complete report file content for all results."""
        total = len(results)
        block_width = self.report_block_width(results) if width is None else width
        return "".join(
            self.file_event_block(
                result, index=index, total=total, width=block_width
            )
            for index, result in enumerate(results, start=1)
        )
