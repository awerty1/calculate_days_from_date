from colorama import init, Fore, Style
init(autoreset=True)

from datetime import date

import domain
import file_utils
import date_calculation
import date_calculation_example
from input_utils import input_manual
from messages import MessageFormatter


def main():
    # Initialize the msg formatter
    msg = MessageFormatter()

    # Check if the user wants to input manually or from a file
    input_choice = ""
    while input_choice.upper() not in ["M", "F", "Q"]:
        print(msg.manual_input_warning())
        input_choice = input(msg.mode_selection_prompt())

    # Check for quit
    if input_choice.upper() == "Q":
        print(f"{Fore.YELLOW}Exiting program...{Fore.RESET}")
        return

    events = None
    if input_choice.upper() == "M":
        print(msg.manual_mode_notice())
        events = input_manual()

        # Check for quit
        if events is None:
            print(f"{Fore.YELLOW}Exiting program...{Fore.RESET}")
            return

    elif input_choice.upper() == "F":
        # 4 github
        # start_dates = date_calculation_example.start_dates
        # num_days_list = date_calculation_example.num_days_list
        # titles = date_calculation_example.titles
        # descriptions = date_calculation_example.descriptions

        # You can delete this code
        start_dates = date_calculation.start_dates
        num_days_list = date_calculation.num_days_list
        titles = date_calculation.titles
        descriptions = date_calculation.descriptions
    else:
        print(msg.invalid_input(input_choice))
        return

    # Create the output filename
    output_filename = file_utils.create_output_filename()

    # Open the file for writing
    with open(output_filename, 'w', encoding='utf-8') as output_file:
        try:
            if events is None:
                events = [
                    domain.Event(
                        title=title,
                        description=description,
                        start_date=domain.parse_date(start_date_str),
                        num_days=num_day,
                    )
                    for start_date_str, num_day, title, description in zip(
                        start_dates, num_days_list, titles, descriptions)
                ]
            today = date.today()
            results = domain.calculate_events(events, today)
        except domain.InvalidDateError as error:
            print(msg.invalid_date_format(error.date_str))
            return
        except domain.DateOverflowError as error:
            print(msg.date_overflow(error.start_date))
            return

        for result in results:
            event = result.event
            start_date_str = event.start_date.isoformat()
            result_date = result.target_date.isoformat()
            hash_symbols = msg.create_hash_symbols(event.title)

            print(msg.event_header(event.title, hash_symbols['console']['top']))
            print(msg.event_description(event.description))
            print(msg.event_details(
                event.num_days, start_date_str, result_date, result.days_since_start))

            # Write to file
            output_file.write(f"\n{hash_symbols['file']['top']} {event.title} {hash_symbols['file']['top']}\n")
            output_file.write(f"Description: {event.description}\n")
            output_file.write(msg.event_datails_file(
                event.num_days, start_date_str, result_date, result.days_since_start))

            if result.status == domain.RemainingStatus.SOON:
                console_msg, file_msg = msg.days_remaining_soon(
                    result_date, result.days_until)
            elif result.status == domain.RemainingStatus.PASSED:
                console_msg, file_msg = msg.days_passed(
                    result_date, result.days_until)
            else:
                console_msg, file_msg = msg.days_remaining_long()

            print(console_msg)
            output_file.write(f"{file_msg}\n")

            print(msg.payment_reminder())
            print(msg.event_footer(hash_symbols['console']['bottom']))
            output_file.write(msg.payment_reminder("\n"))
            output_file.write(f"{hash_symbols['file']['bottom']}\n")


if __name__ == '__main__':
    main()
    input(f"Press {Fore.GREEN}\"Enter\"{Fore.RESET} for exit...")
