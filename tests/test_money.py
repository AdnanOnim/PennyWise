import pytest

from pennywise.money import format_money, parse_amount, pence_to_input


@pytest.mark.parametrize(
    "typed, pence",
    [
        ("12.50", 1250),
        ("12.5", 1250),
        ("12", 1200),
        ("£1,200", 120000),
        ("  0.01 ", 1),
        ("19.99", 1999),  # with floats, 19.99 * 100 is 1998.9999999999998
    ],
)
def test_parse_amount_accepts(typed, pence):
    assert parse_amount(typed) == pence


@pytest.mark.parametrize(
    "typed, message",
    [
        ("", "Enter an amount"),
        ("abc", "Enter a number"),
        ("NaN", "Enter a number"),
        ("0", "more than zero"),
        ("-5", "more than zero"),
        ("1.005", "2 decimal places"),
        ("99999999999", "too large"),
    ],
)
def test_parse_amount_rejects(typed, message):
    with pytest.raises(ValueError, match=message):
        parse_amount(typed)


def test_format_money():
    assert format_money(1250) == "£12.50"
    assert format_money(123456789) == "£1,234,567.89"
    assert format_money(5) == "£0.05"
    assert format_money(0) == "£0.00"
    assert format_money(-500) == "-£5.00"


def test_pence_to_input_round_trips():
    for pence in (1, 1250, 120000):
        assert parse_amount(pence_to_input(pence)) == pence
