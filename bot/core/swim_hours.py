import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta, tzinfo
from zoneinfo import ZoneInfo

from bot.core.holidays_pt import holiday_name
from bot.core.models import Event
from bot.core.parsing import MONTHS_PT

SWIM_PREFIX = "Natação"
CANCELLED_MARK = "CANCELADA"
SUBST_PATTERN = re.compile(r"SUBST:\s*(?P<name>.+?)\s*$")
BLOCK_PATTERN = re.compile(r"\(bloco\s*(?P<number>\d+)\)", re.IGNORECASE)
DEFAULT_TZ = ZoneInfo("Europe/Lisbon")


def is_swim_event(event: Event) -> bool:
    return event.title.startswith(SWIM_PREFIX)


def is_cancelled(event: Event) -> bool:
    return CANCELLED_MARK in event.title.upper()


def substitute_name(event: Event) -> str | None:
    match = SUBST_PATTERN.search(event.title)
    return match.group("name") if match else None


def block_number(event: Event) -> int | None:
    match = BLOCK_PATTERN.search(event.title)
    return int(match.group("number")) if match else None


def swim_events_on_day(
    events: list[Event], day: date, block: int | None = None, tz: tzinfo = DEFAULT_TZ
) -> list[Event]:
    selected = [
        e
        for e in events
        if is_swim_event(e)
        and e.start.astimezone(tz).date() == day
        and (block is None or block_number(e) == block)
    ]
    return sorted(selected, key=lambda e: e.start)


def cancelled_title(title: str) -> str:
    return f"{title} {CANCELLED_MARK}"


def substituted_title(title: str, name: str) -> str:
    return f"{title} SUBST: {name.strip()}"


@dataclass
class SwimReport:
    year: int
    month: int
    counted: list[Event] = field(default_factory=list)
    cancelled: list[Event] = field(default_factory=list)
    on_holiday: list[tuple[Event, str]] = field(default_factory=list)
    ignored_all_day: list[Event] = field(default_factory=list)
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
        if event.all_day:
            report.ignored_all_day.append(event)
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


def format_decimal_hours(duration: timedelta) -> str:
    return f"{hours_decimal(duration):.2f}".replace(".", ",") + " h"


def _short_label(event: Event, tz: tzinfo) -> str:
    label = event.start.astimezone(tz).strftime("%d/%m")
    block = block_number(event)
    return f"{label} (bloco {block})" if block else label


def format_report(report: SwimReport, tz: tzinfo = DEFAULT_TZ) -> str:
    lines = [
        f"**Natação · {MONTHS_PT[report.month - 1]} {report.year}**",
        f"Total: **{format_hours(report.total)}** ({format_decimal_hours(report.total)})"
        f" · {len(report.counted)} aulas",
    ]
    if report.on_holiday:
        items = ", ".join(f"{_short_label(e, tz)} {name}" for e, name in report.on_holiday)
        lines.append(f"Feriados excluídos: {items}")
    if report.cancelled:
        lines.append("Canceladas: " + ", ".join(_short_label(e, tz) for e in report.cancelled))
    if report.ignored_all_day:
        items = ", ".join(_short_label(e, tz) for e in report.ignored_all_day)
        lines.append(f"Ignorados (dia inteiro): {items}")
    if report.substitutions:
        lines.append("A pagar a substitutos:")
        for name, events in report.substitutions.items():
            dates = ", ".join(_short_label(e, tz) for e in events)
            lines.append(f"- {name}: {format_hours(report.owed_to(name))} ({dates})")
    return "\n".join(lines)
