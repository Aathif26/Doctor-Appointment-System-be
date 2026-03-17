from datetime import date, timedelta
import re
from typing import Optional

def parse_natural_date(text: str) -> Optional[str]:
    """
    Convert natural language date expressions → YYYY-MM-DD string.

    Examples:
      "tomorrow"       → "2025-03-12"
      "next Monday"    → "2025-03-16"
      "this Friday"    → "2025-03-13"
      "in 3 days"      → "2025-03-14"
    """
    today     = date.today()
    text_low  = text.lower().strip()

    # Direct keywords 
    if "today" in text_low:
        return today.isoformat()

    if "tomorrow" in text_low:
        return (today + timedelta(days=1)).isoformat()

    if "day after tomorrow" in text_low:
        return (today + timedelta(days=2)).isoformat()

    # "in N days"
    match = re.search(r"in\s+(\d+)\s+days?", text_low)
    if match:
        days = int(match.group(1))
        return (today + timedelta(days=days)).isoformat()

    # Weekday names
    weekdays = {
        "monday": 0, "tuesday": 1, "wednesday": 2,
        "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6
    }

    for day_name, day_num in weekdays.items():
        if day_name in text_low:
            days_ahead = day_num - today.weekday()
            if days_ahead <= 0:       # already passed this week
                days_ahead += 7
            return (today + timedelta(days=days_ahead)).isoformat()

    # Already a date string
    try:
        parsed = date.fromisoformat(text_low)
        if parsed >= today:
            return parsed.isoformat()
        return None    # past date
    except ValueError:
        pass

    return None        # couldn't parse


def is_valid_future_date(date_str: str) -> bool:
    """Check if a date string is today or in the future."""
    try:
        d = date.fromisoformat(date_str)
        return d >= date.today()
    except ValueError:
        return False