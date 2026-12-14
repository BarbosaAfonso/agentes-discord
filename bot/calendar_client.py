from datetime import date, datetime, time, tzinfo
from pathlib import Path

import google_auth_httplib2
import httplib2
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from bot.config import CALENDAR_SCOPES
from bot.core.models import Event

HTTP_TIMEOUT_SECONDS = 20
NUM_RETRIES = 2


def _parse_boundary(value: dict, tz: tzinfo) -> tuple[datetime, bool]:
    if "dateTime" in value:
        return datetime.fromisoformat(value["dateTime"]), False
    return datetime.combine(date.fromisoformat(value["date"]), time.min, tz), True


def to_event(raw: dict, tz: tzinfo) -> Event:
    start, all_day = _parse_boundary(raw["start"], tz)
    end, _ = _parse_boundary(raw["end"], tz)
    return Event(
        title=raw.get("summary", ""),
        start=start,
        end=end,
        id=raw["id"],
        all_day=all_day,
    )


class CalendarClient:
    def __init__(self, token_file: Path, calendar_id: str, tz: tzinfo) -> None:
        self._token_file = token_file
        self._calendar_id = calendar_id
        self._tz = tz
        self._credentials = self._load_credentials()
        self._service = build(
            "calendar", "v3", credentials=self._credentials, cache_discovery=False
        )

    def _load_credentials(self) -> Credentials:
        if not self._token_file.exists():
            raise RuntimeError(
                f"{self._token_file} not found. Run scripts/authorize_google.py first."
            )
        credentials = Credentials.from_authorized_user_file(
            str(self._token_file), CALENDAR_SCOPES
        )
        if not credentials.valid and credentials.refresh_token:
            credentials.refresh(Request())
            self._token_file.write_text(credentials.to_json(), encoding="utf-8")
        return credentials

    def _execute(self, request) -> dict:
        # httplib2.Http is not thread-safe, so every call gets its own connection.
        http = google_auth_httplib2.AuthorizedHttp(
            self._credentials, http=httplib2.Http(timeout=HTTP_TIMEOUT_SECONDS)
        )
        return request.execute(http=http, num_retries=NUM_RETRIES)

    def list_events(self, start: datetime, end: datetime) -> list[Event]:
        events: list[Event] = []
        page_token = None
        while True:
            response = self._execute(
                self._service.events().list(
                    calendarId=self._calendar_id,
                    timeMin=start.isoformat(),
                    timeMax=end.isoformat(),
                    singleEvents=True,
                    orderBy="startTime",
                    pageToken=page_token,
                )
            )
            events.extend(
                to_event(item, self._tz)
                for item in response.get("items", [])
                if item.get("status") != "cancelled"
            )
            page_token = response.get("nextPageToken")
            if not page_token:
                return events

    def rename_event(self, event_id: str, new_title: str) -> Event:
        # With singleEvents=True the id belongs to a single occurrence,
        # so patching it never touches the rest of the series.
        raw = self._execute(
            self._service.events().patch(
                calendarId=self._calendar_id, eventId=event_id, body={"summary": new_title}
            )
        )
        return to_event(raw, self._tz)

    def create_event(
        self, title: str, start: datetime, end: datetime, location: str | None = None
    ) -> Event:
        body = {
            "summary": title,
            "start": {"dateTime": start.isoformat(), "timeZone": str(self._tz)},
            "end": {"dateTime": end.isoformat(), "timeZone": str(self._tz)},
        }
        if location:
            body["location"] = location
        raw = self._execute(
            self._service.events().insert(calendarId=self._calendar_id, body=body)
        )
        return to_event(raw, self._tz)
