import os
import tempfile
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
    """Write the report atomically to filename using UTF-8 encoding."""
    directory = os.path.dirname(os.path.abspath(filename))
    fd, temp_path = tempfile.mkstemp(
        dir=directory, prefix=".report_", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as report_file:
            report_file.write(content)
        os.replace(temp_path, filename)
    except BaseException:
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        raise
