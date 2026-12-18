"""Integer minor units; legacy database column names are retained."""
import re
from decimal import Decimal
from babel.numbers import format_currency, get_currency_symbol
from .currencies import currency, precision

MAX_AMOUNT_PENCE = 1_000_000_000

def parse_amount(text):
    cleaned = text.strip()
    symbol = get_currency_symbol(currency(), locale="en_GB")
    if cleaned.startswith(symbol):
        cleaned = cleaned[len(symbol):].strip()
    if not cleaned:
        raise ValueError("Enter an amount.")
    if not re.fullmatch(r"-?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?", cleaned) or len(cleaned)>40:
        raise ValueError("Enter a number, like 12.50. Use a dot for decimals.")
    value = Decimal(cleaned.replace(",", ""))
    if value <= 0:
        raise ValueError("Amount must be more than zero.")
    digits = precision()
    if value.as_tuple().exponent < -digits:
        raise ValueError(f"Use at most {digits} decimal places.")
    minor = int(value * 10**digits)
    if minor > MAX_AMOUNT_PENCE:
        raise ValueError("That amount is too large.")
    return minor

def format_money(pence):
    return format_currency(Decimal(pence).scaleb(-precision()), currency(), locale="en_GB")

def pence_to_input(pence):
    return f"{Decimal(pence).scaleb(-precision()):.{precision()}f}"
