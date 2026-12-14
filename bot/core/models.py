from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass(frozen=True)
class Event:
    title: str
    start: datetime
    end: datetime
    id: str | None = None
    all_day: bool = False

    def __post_init__(self) -> None:
        if self.start.tzinfo is None or self.end.tzinfo is None:
            raise ValueError("start and end must be timezone-aware")

    @property
    def duration(self) -> timedelta:
        # Subtracting datetimes that share a tzinfo ignores DST shifts,
        # so both ends are converted to UTC first.
        return self.end.astimezone(timezone.utc) - self.start.astimezone(timezone.utc)
