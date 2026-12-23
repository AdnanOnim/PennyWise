
from babel.numbers import (
    get_currency_precision,
    get_currency_name,
    get_territory_currencies,
)
from babel import Locale
from flask import g, has_request_context


# Supported currencies from CLDR territory data.
CURRENCIES = sorted({
    code
    for territory in Locale("en").territories
    if len(territory) == 2
    for code in get_territory_currencies(territory)
})


def currency():
    """Return the user's default currency."""
    user = getattr(g, "user", None) if has_request_context() else None
    return user["currency_code"] if user is not None else "GBP"


def validate_currency(code):
    """Check that a currency is supported."""
    if not isinstance(code, str):
        raise ValueError("Select a valid currency.")

    code = code.strip().upper()

    if code not in CURRENCIES:
        raise ValueError("Select a valid currency.")

    return code


def precision(currency_code=None):
    """Return the number of decimal places for a currency."""
    code = currency() if currency_code is None else currency_code
    return get_currency_precision(validate_currency(code))


def choices():
    """Return currency codes and names for dropdown menus."""
    return [
        (code, get_currency_name(code, locale="en"))
        for code in CURRENCIES
    ]
