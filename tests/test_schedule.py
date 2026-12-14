from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from bot.core.models import Event
from bot.core.schedule import (
    conflicts_with,
    events_in_week,
    events_on_day,
    find_conflicts,
    format_day,
    format_week,
)

LISBON = ZoneInfo("Europe/Lisbon")


def make_event(title: str, day: date, start: time, end: time) -> Event:
    return Event(
        title=title,
        start=datetime.combine(day, start, LISBON),
        end=datetime.combine(day, end, LISBON),
    )


def make_all_day(title: str, day: date) -> Event:
    return Event(
        title=title,
        start=datetime.combine(day, time.min, LISBON),
        end=datetime.combine(day + timedelta(days=1), time.min, LISBON),
        all_day=True,
    )


MONDAY = date(2026, 12, 14)


def test_events_on_day_sorted_with_all_day_first():
    events = [
        make_event("Natação · Aula", MONDAY, time(17, 45), time(21, 30)),
        make_event("Uni · AED [T1]", MONDAY, time(9, 0), time(11, 0)),
        make_all_day("Entrega · AED", MONDAY),
        make_event("Uni · BD [T2]", MONDAY + timedelta(days=1), time(9, 0), time(11, 0)),
    ]
    titles = [e.title for e in events_on_day(events, MONDAY)]
    assert titles == ["Entrega · AED", "Uni · AED [T1]", "Natação · Aula"]


def test_all_day_event_does_not_leak_into_next_day():
    events = [make_all_day("Entrega · AED", MONDAY)]
    assert events_on_day(events, MONDAY + timedelta(days=1)) == []


def test_week_runs_monday_to_sunday():
    wednesday = MONDAY + timedelta(days=2)
    events = [
        make_event("Uni · AED [T1]", MONDAY, time(9, 0), time(11, 0)),
        make_event("Uni · BD [T2]", MONDAY + timedelta(days=6), time(9, 0), time(11, 0)),
        make_event("Uni · SO [T1]", MONDAY + timedelta(days=7), time(9, 0), time(11, 0)),
    ]
    week = events_in_week(events, wednesday)

    assert list(week) == [MONDAY + timedelta(days=i) for i in range(7)]
    assert sum(len(v) for v in week.values()) == 2


def test_overlapping_events_conflict():
    a = make_event("Uni · AED [T1]", MONDAY, time(17, 0), time(19, 0))
    b = make_event("Natação · Aula", MONDAY, time(17, 45), time(21, 30))
    assert find_conflicts([b, a]) == [(a, b)]


def test_touching_events_do_not_conflict():
    a = make_event("Natação · Aula (bloco 1)", MONDAY, time(19, 15), time(20, 0))
    b = make_event("Uni · AED [T1]", MONDAY, time(20, 0), time(21, 0))
    assert find_conflicts([a, b]) == []


def test_cancelled_and_all_day_do_not_conflict():
    events = [
        make_event("Natação · Aula CANCELADA", MONDAY, time(17, 45), time(21, 30)),
        make_event("Uni · AED [T1]", MONDAY, time(18, 0), time(20, 0)),
        make_all_day("Teste · AED", MONDAY),
    ]
    assert find_conflicts(events) == []


def test_conflicts_with_new_event():
    existing = [
        make_event("Natação · Aula (bloco 1)", MONDAY, time(19, 15), time(20, 0)),
        make_event("Natação · Aula (bloco 2)", MONDAY, time(20, 15), time(21, 0)),
    ]
    new = make_event("Uni · AED [T1]", MONDAY, time(19, 30), time(20, 30))
    assert conflicts_with(new, existing) == existing


def test_format_day():
    events = [
        make_event("Uni · AED [T1]", MONDAY, time(9, 0), time(11, 0)),
        make_all_day("Entrega · AED", MONDAY),
    ]
    assert format_day(events, MONDAY) == (
        "Segunda, 14/12\nTodo o dia · Entrega · AED\n09:00–11:00 · Uni · AED [T1]"
    )


def test_format_empty_day_and_week():
    assert format_day([], MONDAY) == "Segunda, 14/12\nSem eventos."
    assert format_week([], MONDAY) == "Sem eventos esta semana."


def test_format_week_skips_empty_days():
    events = [
        make_event("Uni · AED [T1]", MONDAY, time(9, 0), time(11, 0)),
        make_event("Natação · Aula", MONDAY + timedelta(days=2), time(17, 45), time(21, 30)),
    ]
    assert format_week(events, MONDAY) == (
        "Segunda, 14/12\n09:00–11:00 · Uni · AED [T1]\n\n"
        "Quarta, 16/12\n17:45–21:30 · Natação · Aula"
    )
