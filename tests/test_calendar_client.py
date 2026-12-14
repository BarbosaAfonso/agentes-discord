from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from bot.calendar_client import to_event

LISBON = ZoneInfo("Europe/Lisbon")


def test_timed_event_from_google():
    raw = {
        "id": "abc_20261203T191500Z",
        "summary": "Natação · Aula (bloco 1)",
        "start": {"dateTime": "2026-12-03T19:15:00Z", "timeZone": "Europe/Lisbon"},
        "end": {"dateTime": "2026-12-03T20:00:00Z", "timeZone": "Europe/Lisbon"},
    }
    event = to_event(raw, LISBON)

    assert event.id == "abc_20261203T191500Z"
    assert not event.all_day
    assert event.duration == timedelta(minutes=45)
    assert event.start.astimezone(LISBON).hour == 19


def test_all_day_event_from_google():
    raw = {
        "id": "xyz",
        "summary": "Entrega · AED",
        "start": {"date": "2026-12-14"},
        "end": {"date": "2026-12-15"},
    }
    event = to_event(raw, LISBON)

    assert event.all_day
    assert event.start == datetime(2026, 12, 14, tzinfo=LISBON)
    assert event.start.date() == date(2026, 12, 14)


def test_event_without_title():
    raw = {
        "id": "n",
        "start": {"dateTime": "2026-12-14T09:00:00+00:00"},
        "end": {"dateTime": "2026-12-14T10:00:00+00:00"},
    }
    assert to_event(raw, LISBON).title == ""
