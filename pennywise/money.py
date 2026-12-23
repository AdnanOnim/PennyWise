
import re
from decimal import Decimal
from babel.numbers import format_currency, get_currency_symbol
from .currencies import currency, precision, validate_currency


MAX_AMOUNT_PENCE = 1_000_000_000


def parse_amount(text, currency_code=None):
    """Convert a monetary amount into integer minor units."""
    code = validate_currency(
        currency() if currency_code is None else currency_code
    )

    cleaned = text.strip()
    symbol = get_currency_symbol(code, locale="en_GB")

    if cleaned.startswith(symbol):
        cleaned = cleaned[len(symbol):].strip()

    if not cleaned:
        raise ValueError("Enter an amount.")

    if len(cleaned) > 40 or not re.fullmatch(
        r"-?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?",
        cleaned,
    ):
        raise ValueError(
            "Enter a number, like 12.50. Use a dot for decimals."
        )

    value = Decimal(cleaned.replace(",", ""))

    if value <= 0:
        raise ValueError("Amount must be more than zero.")

    digits = precision(code)

    if value.as_tuple().exponent < -digits:
        raise ValueError(f"Use at most {digits} decimal places.")

    if value > Decimal(MAX_AMOUNT_PENCE).scaleb(-digits):
        raise ValueError("That amount is too large.")

    minor = int(value * 10**digits)

    return minor


def format_money(pence, currency_code=None):
    """Format stored minor units using the correct currency."""
    code = validate_currency(
        currency() if currency_code is None else currency_code
    )

    amount = Decimal(pence).scaleb(-precision(code))

    return format_currency(amount, code, locale="en_GB")


def pence_to_input(pence, currency_code=None):
    """Convert stored minor units into a form input value."""
    code = validate_currency(
        currency() if currency_code is None else currency_code
    )

    digits = precision(code)
    amount = Decimal(pence).scaleb(-digits)

    return f"{amount:.{digits}f}"
