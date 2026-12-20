# Set your start date in YYYY, MM, DD format
start_dates = ["2025-07-30", "2025-09-03", "2025-06-09", "2025-10-17"]
# Number of days to calculate from the current date
# List with multiple values
# num_days = 90
num_days_list = [88, 3, 85, -3]
titles = ["internet", "phone", "payment of taxes", "negative test"]
# Description of upcoming events
descriptions = [
    "Payment for home internet service",
    "Mobile phone subscription fee",
    "Payment of taxes for 2025",
    "Negative COVID test requirement"
]

# Optional: events calculated from a target date instead of start_date + num_days
target_events = [
    {
        "target_date": "2027-01-15",
        "title": "Meter verification",
        "description": "Time before meter verification",
    },
    {
        "target_date": "2026-12-31",
        "title": "Card expiration",
        "description": "Card expires at the end of the year",
    },
]
