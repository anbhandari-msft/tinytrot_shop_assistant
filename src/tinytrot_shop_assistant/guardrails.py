import re

from tinytrot_shop_assistant.catalog import CATALOG

MAX_INPUT_CHARS = 500
PRICE_PATTERN = re.compile(r"(?:₹|Rs\.?|INR)\s?([\d,]+)|([\d,]+)\s?(?:INR|rupees)", re.IGNORECASE)
VALID_PRICES = {p.price_inr for p in CATALOG}


def check_input(text: str) -> str | None:
    """Return an error message if the input is not allowed, else None."""
    if len(text) > MAX_INPUT_CHARS:
        return f"That message is too long. Please keep it under {MAX_INPUT_CHARS} characters."
    return None


def check_output(reply: str) -> bool:
    """Return True if every price in the reply exists in the catalog."""
    for match in PRICE_PATTERN.finditer(reply):
        digits = (match.group(1) or match.group(2)).replace(",", "")
        if not digits.isdigit() or int(digits) not in VALID_PRICES:
            return False
    return True
