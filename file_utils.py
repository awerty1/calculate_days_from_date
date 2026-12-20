import os
from datetime import date


def create_output_filename(today: date, base_dir="Dates_from_history") -> str:
    """Return a unique report path for today's date inside base_dir.

    Creates the dated directory if needed. The file itself is not created.
    """
    date_str = today.strftime("%Y-%m-%d")
    directory = os.path.join(str(base_dir), date_str)
    os.makedirs(directory, exist_ok=True)

    filename = os.path.join(directory, f"output_{date_str}.txt")
    suffix = 1
    while os.path.exists(filename):
        filename = os.path.join(directory, f"output_{date_str}_{suffix}.txt")
        suffix += 1
    return filename


def write_report(filename, content: str) -> None:
    """Write the report content to filename using UTF-8 encoding."""
    with open(filename, "w", encoding="utf-8") as report_file:
        report_file.write(content)
