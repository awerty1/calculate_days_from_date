from colorama import Fore, Style

from domain import EventKind, RemainingStatus

""" File for functions with MSGs frm main.py """


class MessageFormatter:
    def __init__(self):
        # Constants for formatting
        self.sep_gl = "="
        self.sep_m = "-"
        self.newline = "\n"
        self.sep_count_gl = 68
        self.sep_count_m = 48
        # Set up hash symbols
        self.mult_hash = 23
        self.mult = 2

    def create_hash_symbols(self, title):
        """Generates all hash symbols for formatting with dynamic length"""
        title_length = len(title) + self.mult
        style_br_fore_wt = Style.BRIGHT + Fore.WHITE + "#"
        return {
            'console': {
                'top': style_br_fore_wt * self.mult_hash + Style.RESET_ALL,
                'bottom': style_br_fore_wt * (self.mult_hash * self.mult)
                          + ("#" * title_length) + Style.RESET_ALL
            },
            'file': {
                'top': "#" * self.mult_hash,
                'bottom': "#" * (self.mult_hash * self.mult) + ("#" * title_length)
            }
        }

    def manual_input_warning(self):
        """Warning about manual data entry"""
        return (
            f"{Fore.YELLOW}{self.newline}{self.sep_gl * self.sep_count_gl}{self.newline}"
            f" IMPORTANT: Manual input data is NOT saved to the source file automatically!{self.newline}"
            f" You can optionally save it to a JSON config after manual input.{self.newline}"
            f"{self.sep_gl * self.sep_count_gl}{self.newline}{Style.RESET_ALL}"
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

    def event_header(self, title, hash_symbol_top):
        """Event Title"""
        return f"\n{hash_symbol_top} {title} {hash_symbol_top}"

    def _event_label(self, title, index=None, total=None):
        """Return the plain event header label with an optional [N/M] prefix."""
        if index is None or total is None or total <= 1:
            return title
        return f"[{index}/{total}] {title}"

    def _console_event_label(self, title, index=None, total=None):
        """Return the console event header label with a yellow number prefix."""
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

    def event_description(self, description):
        """Format event description with proper sentence splitting and indentation"""
        if not description:
            return f"{Fore.YELLOW}Description: NONE{Fore.RESET}"

        # Split sentences while preserving original dots
        sentences = []
        current_sentence = []
        for i, char in enumerate(description):
            current_sentence.append(char)
            # Check for sentence end (dot followed by space or end of string)
            if char == '.' and (i == len(description) - 1 or description[i + 1] == ' '):
                sentences.append(''.join(current_sentence).strip())
                current_sentence = []

        # Add any remaining text as last sentence
        if current_sentence:
            sentences.append(''.join(current_sentence).strip())

        # Format with indentation
        if not sentences:
            return f"{Fore.YELLOW}Description: NONE{Fore.RESET}"

        # First line
        formatted_description = f"{Fore.YELLOW}Description: {Fore.RESET}{sentences[0]}"

        # Subsequent lines with indentation
        indent = " " * (len("Description: "))
        for sentence in sentences[1:]:
            formatted_description += f"\n{indent}{sentence}"

        return formatted_description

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

    def console_event_block(self, result, index=None, total=None):
        """Render the complete console block for a calculated event."""
        event = result.event
        result_date = result.target_date.isoformat()
        plain_label = self._event_label(event.title, index, total)
        display_label = self._console_event_label(event.title, index, total)
        hash_symbols = self.create_hash_symbols(plain_label)
        status_console, _ = self._status_messages(result)

        if event.kind == EventKind.INTERVAL:
            details_console = self.event_details(
                event.num_days,
                event.start_date.isoformat(),
                result_date,
                result.days_since_start,
            )
        else:
            details_console, _ = self.target_date_details(result_date)

        return "\n".join([
            self.event_header(display_label, hash_symbols['console']['top']),
            self.event_description(event.description),
            details_console,
            status_console,
            self.payment_reminder(),
            self.event_footer(hash_symbols['console']['bottom']),
        ])

    def file_event_block(self, result, index=None, total=None):
        """Render the report-file block for a calculated event."""
        event = result.event
        result_date = result.target_date.isoformat()
        label = self._event_label(event.title, index, total)
        hash_symbols = self.create_hash_symbols(label)
        _, status_file = self._status_messages(result)

        if event.kind == EventKind.INTERVAL:
            details_file = self.event_details_file(
                event.num_days,
                event.start_date.isoformat(),
                result_date,
                result.days_since_start,
            )
        else:
            _, details_file = self.target_date_details(result_date)

        return (
            f"\n{hash_symbols['file']['top']} {label} {hash_symbols['file']['top']}\n"
            f"Description: {event.description}\n"
            f"{details_file}"
            f"{status_file}\n"
            f"{self.payment_reminder()}{self.newline}"
            f"{hash_symbols['file']['bottom']}\n"
        )

    def file_report(self, results):
        """Render the complete report file content for all results."""
        total = len(results)
        return "".join(
            self.file_event_block(result, index=index, total=total)
            for index, result in enumerate(results, start=1)
        )
