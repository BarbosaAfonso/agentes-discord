import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import timedelta, tzinfo
from zoneinfo import ZoneInfo

from bot.core.holidays_pt import holiday_name
from bot.core.models import Event

SWIM_PREFIX = "Natação"
CANCELLED_MARK = "CANCELADA"
SUBST_PATTERN = re.compile(r"SUBST:\s*(?P<name>.+?)\s*$")
DEFAULT_TZ = ZoneInfo("Europe/Lisbon")


def is_swim_event(event: Event) -> bool:
    return event.title.startswith(SWIM_PREFIX)


def is_cancelled(event: Event) -> bool:
    return CANCELLED_MARK in event.title.upper()


def substitute_name(event: Event) -> str | None:
    match = SUBST_PATTERN.search(event.title)
    return match.group("name") if match else None


@dataclass
class SwimReport:
    year: int
    month: int
    counted: list[Event] = field(default_factory=list)
    cancelled: list[Event] = field(default_factory=list)
    on_holiday: list[tuple[Event, str]] = field(default_factory=list)
    substitutions: dict[str, list[Event]] = field(default_factory=dict)

    @property
    def total(self) -> timedelta:
        return sum((e.duration for e in self.counted), timedelta())

    def owed_to(self, name: str) -> timedelta:
        return sum((e.duration for e in self.substitutions.get(name, [])), timedelta())


def monthly_report(
    events: list[Event], year: int, month: int, tz: tzinfo = DEFAULT_TZ
) -> SwimReport:
    report = SwimReport(year=year, month=month)
    substitutions: dict[str, list[Event]] = defaultdict(list)

    for event in sorted(events, key=lambda e: e.start):
        if not is_swim_event(event):
            continue
        local_day = event.start.astimezone(tz).date()
        if (local_day.year, local_day.month) != (year, month):
            continue
        if is_cancelled(event):
            report.cancelled.append(event)
            continue
        holiday = holiday_name(local_day)
        if holiday:
            report.on_holiday.append((event, holiday))
            continue
        report.counted.append(event)
        name = substitute_name(event)
        if name:
            substitutions[name].append(event)

    report.substitutions = dict(substitutions)
    return report


def hours_decimal(duration: timedelta) -> float:
    return duration.total_seconds() / 3600


def format_hours(duration: timedelta) -> str:
    total_minutes = round(duration.total_seconds() / 60)
    hours, minutes = divmod(total_minutes, 60)
    return f"{hours}h{minutes:02d}"
