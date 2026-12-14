from datetime import date, datetime, time, timedelta, tzinfo
from zoneinfo import ZoneInfo

from bot.core.models import Event
from bot.core.swim_hours import is_cancelled

DEFAULT_TZ = ZoneInfo("Europe/Lisbon")
WEEKDAYS_PT = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]


def _day_bounds(day: date, tz: tzinfo) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min, tz)
    end = datetime.combine(day + timedelta(days=1), time.min, tz)
    return start, end


def overlaps(a: Event, b: Event) -> bool:
    return a.start < b.end and b.start < a.end


def events_on_day(events: list[Event], day: date, tz: tzinfo = DEFAULT_TZ) -> list[Event]:
    day_start, day_end = _day_bounds(day, tz)
    found = [e for e in events if e.start < day_end and day_start < e.end]
    return sorted(found, key=lambda e: (not e.all_day, e.start))


def week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def events_in_week(
    events: list[Event], day: date, tz: tzinfo = DEFAULT_TZ
) -> dict[date, list[Event]]:
    monday = week_start(day)
    days = [monday + timedelta(days=i) for i in range(7)]
    return {d: events_on_day(events, d, tz) for d in days}


def _can_conflict(event: Event) -> bool:
    return not event.all_day and not is_cancelled(event)


def find_conflicts(events: list[Event]) -> list[tuple[Event, Event]]:
    candidates = sorted((e for e in events if _can_conflict(e)), key=lambda e: e.start)
    conflicts = []
    for i, first in enumerate(candidates):
        for second in candidates[i + 1 :]:
            if second.start >= first.end:
                break
            conflicts.append((first, second))
    return conflicts


def conflicts_with(new_event: Event, events: list[Event]) -> list[Event]:
    if not _can_conflict(new_event):
        return []
    return [e for e in events if _can_conflict(e) and overlaps(new_event, e)]


def format_event_line(event: Event, tz: tzinfo = DEFAULT_TZ) -> str:
    if event.all_day:
        return f"Todo o dia · {event.title}"
    start = event.start.astimezone(tz).strftime("%H:%M")
    end = event.end.astimezone(tz).strftime("%H:%M")
    return f"{start}–{end} · {event.title}"


def format_day_header(day: date) -> str:
    return f"{WEEKDAYS_PT[day.weekday()]}, {day:%d/%m}"


def format_day(events: list[Event], day: date, tz: tzinfo = DEFAULT_TZ) -> str:
    lines = [format_day_header(day)]
    day_events = events_on_day(events, day, tz)
    if not day_events:
        lines.append("Sem eventos.")
    lines.extend(format_event_line(e, tz) for e in day_events)
    return "\n".join(lines)


def format_week(events: list[Event], day: date, tz: tzinfo = DEFAULT_TZ) -> str:
    blocks = []
    for current_day, day_events in events_in_week(events, day, tz).items():
        if day_events:
            lines = [format_day_header(current_day)]
            lines.extend(format_event_line(e, tz) for e in day_events)
            blocks.append("\n".join(lines))
    return "\n\n".join(blocks) if blocks else "Sem eventos esta semana."
