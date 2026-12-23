
import pytest

from pennywise.currencies import precision, validate_currency

from pennywise.money import (
    parse_amount,
    format_money,
    pence_to_input,
)


# Different currencies use different decimal precision.


@pytest.mark.parametrize(
    "code, expected",
    [
        ("GBP", 2),
        ("USD", 2),
        ("BDT", 2),
        ("JPY", 0),
        ("KWD", 3),
    ],
)
def test_currency_precision(code, expected):
    assert precision(code) == expected


# Amounts must be stored in the correct minor units.


@pytest.mark.parametrize(
    "amount, code, expected",
    [
        ("10.50", "GBP", 1050),
        ("10.50", "USD", 1050),
        ("10.50", "BDT", 1050),
        ("1050", "JPY", 1050),
        ("1.050", "KWD", 1050),
    ],
)
def test_parse_amount_in_different_currencies(
    amount, code, expected
):
    assert parse_amount(amount, code) == expected


# Stored amounts must be converted correctly for forms.


@pytest.mark.parametrize(
    "minor_units, code, expected",
    [
        (1050, "GBP", "10.50"),
        (1050, "USD", "10.50"),
        (1050, "JPY", "1050"),
        (1050, "KWD", "1.050"),
    ],
)
def test_amount_to_input(minor_units, code, expected):
    assert pence_to_input(minor_units, code) == expected


def test_invalid_currency_is_rejected():
    with pytest.raises(ValueError):
        validate_currency("INVALID")


def test_currency_code_is_normalised():
    assert validate_currency("gbp") == "GBP"


def test_japanese_yen_rejects_fractional_amounts():
    with pytest.raises(ValueError):
        parse_amount("10.50", "JPY")


def test_kuwaiti_dinar_rejects_excess_decimal_places():
    with pytest.raises(ValueError):
        parse_amount("1.1234", "KWD")


def test_currency_formatting_uses_correct_currency():
    assert format_money(1050, "GBP") == "\u00a310.50"

    assert format_money(1050, "JPY") != format_money(
        1050, "GBP"
    )
