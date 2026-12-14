from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from bot.core.models import Event
from bot.core.swim_hours import format_hours, hours_decimal, monthly_report

LISBON = ZoneInfo("Europe/Lisbon")


def make_event(title: str, day: date, start: time, end: time) -> Event:
    return Event(
        title=title,
        start=datetime.combine(day, start, LISBON),
        end=datetime.combine(day, end, LISBON),
    )


def december_2026_events() -> list[Event]:
    events = []
    day = date(2026, 12, 1)
    while day.month == 12:
        weekday = day.weekday()
        if weekday in (0, 2, 4):
            events.append(make_event("Natação · Aula", day, time(17, 45), time(21, 30)))
        elif weekday in (1, 3):
            events.append(make_event("Natação · Aula (bloco 1)", day, time(19, 15), time(20, 0)))
            events.append(make_event("Natação · Aula (bloco 2)", day, time(20, 15), time(21, 0)))
        day += timedelta(days=1)
    return events


def test_december_2026_total_is_57_hours():
    report = monthly_report(december_2026_events(), 2026, 12)

    assert report.total == timedelta(hours=57)
    assert format_hours(report.total) == "57h00"
    assert len(report.counted) == 12 + 2 * 8
    excluded_days = sorted({e.start.date() for e, _ in report.on_holiday})
    assert excluded_days == [date(2026, 12, 1), date(2026, 12, 8), date(2026, 12, 25)]


def test_45_minutes_is_0_75_hours():
    event = make_event("Natação · Aula (bloco 1)", date(2026, 12, 3), time(19, 15), time(20, 0))
    assert hours_decimal(event.duration) == 0.75


def test_cancelled_is_not_counted():
    day = date(2026, 12, 3)
    events = [
        make_event("Natação · Aula (bloco 1) CANCELADA", day, time(19, 15), time(20, 0)),
        make_event("Natação · Aula (bloco 2)", day, time(20, 15), time(21, 0)),
    ]
    report = monthly_report(events, 2026, 12)

    assert report.total == timedelta(minutes=45)
    assert [e.title for e in report.cancelled] == ["Natação · Aula (bloco 1) CANCELADA"]


def test_substitution_counts_and_is_owed():
    day = date(2026, 12, 3)
    events = [
        make_event("Natação · Aula (bloco 1) SUBST: João", day, time(19, 15), time(20, 0)),
        make_event("Natação · Aula (bloco 2) SUBST: João", day, time(20, 15), time(21, 0)),
        make_event("Natação · Aula", date(2026, 12, 4), time(17, 45), time(21, 30)),
    ]
    report = monthly_report(events, 2026, 12)

    assert report.total == timedelta(hours=5, minutes=15)
    assert list(report.substitutions) == ["João"]
    assert report.owed_to("João") == timedelta(hours=1, minutes=30)


def test_event_on_holiday_is_excluded():
    corpo_de_deus = date(2026, 6, 4)
    events = [make_event("Natação · Aula (bloco 1)", corpo_de_deus, time(19, 15), time(20, 0))]
    report = monthly_report(events, 2026, 6)

    assert report.total == timedelta()
    assert report.on_holiday[0][1] == "Corpo de Deus"


def test_event_across_march_dst_change():
    # On 2026-03-29 Lisbon jumps from 01:00 to 02:00, so 00:30-02:30 lasts 1 hour.
    day = date(2026, 3, 29)
    event = make_event("Natação · Aula", day, time(0, 30), time(2, 30))
    report = monthly_report([event], 2026, 3)

    assert report.total == timedelta(hours=1)


def test_ignores_non_swim_and_other_months():
    events = [
        make_event("Uni · AED [T1]", date(2026, 12, 2), time(9, 0), time(11, 0)),
        make_event("Natação · Aula", date(2026, 11, 30), time(17, 45), time(21, 30)),
    ]
    assert monthly_report(events, 2026, 12).total == timedelta()
