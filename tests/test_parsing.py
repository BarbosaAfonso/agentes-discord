from datetime import date, time

import pytest

from bot.core.parsing import parse_date, parse_month, parse_time

TODAY = date(2026, 12, 14)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("hoje", TODAY),
        ("Amanhã", date(2026, 12, 15)),
        ("amanha", date(2026, 12, 15)),
        ("8/12", date(2026, 12, 8)),
        ("08/01/2027", date(2027, 1, 8)),
        ("2027-01-08", date(2027, 1, 8)),
    ],
)
def test_parse_date(text, expected):
    assert parse_date(text, TODAY) == expected


@pytest.mark.parametrize("text", ["32/12", "amanhãs", "12"])
def test_parse_date_invalid(text):
    with pytest.raises(ValueError):
        parse_date(text, TODAY)


@pytest.mark.parametrize(
    "text, expected",
    [("19:15", time(19, 15)), ("9h30", time(9, 30)), ("20h", time(20, 0)), ("7", time(7, 0))],
)
def test_parse_time(text, expected):
    assert parse_time(text) == expected


@pytest.mark.parametrize("text", ["24:00", "19:60", "abc"])
def test_parse_time_invalid(text):
    with pytest.raises(ValueError):
        parse_time(text)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("12", (2026, 12)),
        ("3/2027", (2027, 3)),
        ("março", (2026, 3)),
        ("Marco 2027", (2027, 3)),
    ],
)
def test_parse_month(text, expected):
    assert parse_month(text, TODAY) == expected


@pytest.mark.parametrize("text", ["13", "dezembros"])
def test_parse_month_invalid(text):
    with pytest.raises(ValueError):
        parse_month(text, TODAY)
