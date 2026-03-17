import re


def validate_phone(phone: str) -> tuple[bool, str]:
    """
    Returns (is_valid, cleaned_phone).
    Accepts formats: +91-9876543210, 98765 43210, 9876543210
    """
    digits = re.sub(r"[\s\-\+\(\)]", "", phone)

    # Remove country code if present (91XXXXXXXXXX → XXXXXXXXXX)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]

    if not digits.isdigit():
        return False, "Phone must contain only digits"
    if len(digits) < 10:
        return False, "Phone must be at least 10 digits"
    if len(digits) > 10:
        digits = digits[-10:]   # take last 10 digits

    return True, digits


def validate_booking_id(booking_id: str) -> bool:
    """Validate format: APT-XXXXXX (APT- followed by 6 alphanumeric chars)"""
    pattern = r"^APT-[A-Z0-9]{6}$"
    return bool(re.match(pattern, booking_id.upper().strip()))


def sanitize_name(name: str) -> tuple[bool, str]:
    """
    Validate and clean patient name.
    Only letters, spaces, dots, hyphens allowed.
    """
    cleaned = name.strip()
    if len(cleaned) < 2:
        return False, "Name must be at least 2 characters"
    if len(cleaned) > 100:
        return False, "Name is too long"
    if not re.match(r"^[a-zA-Z\s\.\-]+$", cleaned):
        return False, "Name can only contain letters, spaces, dots, hyphens"
    return True, cleaned