# Calculate days from date

## Descriptions 
Sometimes you need to calculate the number of days to pay for a particular service. 
This can be done with this script to find out the exact date.
You can also set negative numbers from the current date.
Events can be defined either as `start_date + num_days` (interval) or as an explicit target date
(target), so you can see how many days are left until or have passed after a date.
Manual input and external config files (JSON or legacy Python) are supported.

## HOW TO USE
1. Describe events in a JSON config file (see the format below and `date_calculation_example.json`).
   The legacy Python format (`date_calculation_example.py`) is still supported.
2. Optionally pass `--config PATH` to choose the config file and `--history-dir PATH` to choose the
   base directory for reports. Without `--config`, the program looks for `date_calculation.json`
   next to the executable/project, then for legacy `date_calculation.py`.
3. Click to **RUN** button (or run `python main.py`).

Reports are saved as `<base_dir>/YYYY-MM-DD/output_YYYY-MM-DD[_N].txt`. By default `<base_dir>` is
`Dates_from_history` in the folder containing the executable (or the project root when run as a
script); `--history-dir` overrides it.

## Config file format

JSON config (`date_calculation.json` or the file passed via `--config`):
```json
{
  "events": [
    {
      "kind": "interval",
      "start_date": "2026-11-12",
      "num_days": 88,
      "title": "phone 1 my",
      "description": "Payment for my phone."
    },
    {
      "kind": "target",
      "target_date": "2027-01-15",
      "title": "Meter verification",
      "description": "Time before meter verification"
    }
  ]
}
```
- `kind` is required: `"interval"` or `"target"`.
- `interval`: required `start_date` (`YYYY-MM-DD`), `num_days` (integer) and `title`; `description`
  is optional (defaults to `""`).
- `target`: required `target_date` (`YYYY-MM-DD`) and `title`; `description` is optional.

Legacy Python config keeps the lists `start_dates`, `num_days_list`, `titles`, `descriptions` and
the optional `target_events` list of dicts (`target_date`, `title`, optional `description`).

## Command line arguments
```
python main.py [--config PATH] [--history-dir PATH]
```
- `--config PATH` — path to a `.json` config or a legacy `.py` config.
- `--history-dir PATH` — base directory for report files instead of `Dates_from_history`
  (default: `Dates_from_history` in the folder next to the executable or project root).


# Program example
## Input from file
```
====================================================================
 IMPORTANT: Manual input data WILL NOT be saved to the source file!
 Data will only be written to a separate report file.
====================================================================

Do you want to input manually (M) or from a file (F)? (or 'Q' to quit): F

####################### internet #######################
Description: Payment for home internet service
You selected 88 days from the date 2025-07-30
Next payment date 2025-10-26, 38 days have passed!
More than 5 days left before the date
Don't forget to pay, otherwise you'll become poorer
########################################################


####################### phone #######################
Description: Mobile phone subscription fee
You selected 3 days from the date 2025-09-03
Next payment date 2025-09-06, 3 days have passed!
Until the date 2025-09-06 left 0 days!!!
Don't forget to pay, otherwise you'll become poorer
#####################################################


####################### payment of taxes #######################
Description: Payment of taxes for 2025
You selected 85 days from the date 2025-06-09
Next payment date 2025-09-02, 89 days have passed!
After the date 2025-09-02 has passed 4 days!!!
Don't forget to pay, otherwise you'll become poorer
################################################################

Press "Enter" for exit...
```
## Input manually
**Note:** Multiple comma-separated`(,)` values are allowed. All lists must have equal length!
```
====================================================================
 IMPORTANT: Manual input data WILL NOT be saved to the source file!
 Data will only be written to a separate report file.
====================================================================

Do you want to input manually (M) or from a file (F)? (or 'Q' to quit): M

------------------------------------------------
 Notice: Manual input mode selected.
 Results will only be saved to the report file.
 For permanent data storage, use file mode (F).
------------------------------------------------

Enter 'Q' at any time to quit.
Enter a list of start dates (YYYY-MM-DD), separated by a comma(,) (or 'Q' to quit): 2025-10-01, 2025-10-02
Enter a list of numbers of days, separated by a comma(,) (or 'Q' to quit): 3, 19
Enter a list of titles, separated by a comma(,) (or 'Q' to quit): test1, test2
Enter a list of descriptions, separated by a comma(,) (or 'Q' to quit): gfdgdf 1, gfdgdf 2

####################### test1 #######################
Description: gfdgdf 1
You selected 3 days from the date 2025-10-01
Next payment date 2025-10-04, -25 days have passed!
More than 5 days left before the date
Don't forget to pay, otherwise you'll become poorer
#####################################################


####################### test2 #######################
Description: gfdgdf 2
You selected 19 days from the date 2025-10-02
Next payment date 2025-10-21, -26 days have passed!
More than 5 days left before the date
Don't forget to pay, otherwise you'll become poorer
#####################################################

Press "Enter" for exit...
```
**Note:** `Press "Enter" for exit...` is shown only after a report is generated. Entering `Q` exits immediately without this pause.

# TESTS
The tests are in the `tests` folder (`unittest`). Run them from the project root:
```
.venv\Scripts\python.exe -m unittest discover -s tests
```


# TODO BLOCK
1. Email msgs
2. Add profile to binary file(.spec pyinstaller) +
3. Calculate days until date
4. Add msg file for msg in the main +
5. Add a description to each event date +
6. Change "date_calculation_example.py" to "date_calculation_example.json"
7. Added to file frm manual input (need thinking)
8. Added logging
9. Optimize and refactoring main.py file (double msg + output_file.write) +
10. Add quit on hotkey Q +
11. Add color for manual input and main input(mean Q,I,T,M,F, (,))
12. Added days in msg for target_events