from datetime import date

import pytest

from bot.core.holidays_pt import easter_sunday, holiday_name, is_holiday, national_holidays


@pytest.mark.parametrize(
    "year, expected",
    [
        (2024, date(2024, 3, 31)),
        (2025, date(2025, 4, 20)),
        (2026, date(2026, 4, 5)),
        (2027, date(2027, 3, 28)),
    ],
)
def test_easter_sunday(year, expected):
    assert easter_sunday(year) == expected


def test_moveable_holidays_2026():
    assert holiday_name(date(2026, 4, 3)) == "Sexta-feira Santa"
    assert holiday_name(date(2026, 6, 4)) == "Corpo de Deus"


def test_thirteen_national_holidays():
    assert len(national_holidays(2026)) == 13


def test_december_holidays():
    assert is_holiday(date(2026, 12, 1))
    assert is_holiday(date(2026, 12, 8))
    assert is_holiday(date(2026, 12, 25))
    assert not is_holiday(date(2026, 12, 24))
