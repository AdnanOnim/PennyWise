from babel.numbers import get_currency_precision, get_currency_name, get_territory_currencies
from babel import Locale
from flask import g, has_request_context

# Current tender currencies from CLDR territory data.
CURRENCIES = sorted({code for territory in Locale("en").territories if len(territory) == 2 for code in get_territory_currencies(territory)})

def currency():
    user = getattr(g, "user", None) if has_request_context() else None
    return user["currency_code"] if user is not None else "GBP"

def precision():
    return get_currency_precision(currency())

def choices():
    return [(code, get_currency_name(code, locale="en")) for code in CURRENCIES]
