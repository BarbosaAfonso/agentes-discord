import os
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
CALENDAR_SCOPES = ["https://www.googleapis.com/auth/calendar.events"]


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing environment variable: {name}")
    return value


def _path(name: str, default: str) -> Path:
    path = Path(os.getenv(name) or default)
    return path if path.is_absolute() else ROOT_DIR / path


@dataclass(frozen=True)
class Settings:
    discord_token: str
    guild_id: int
    uni_channel_id: int
    natacao_channel_id: int
    owner_id: int
    calendar_id: str
    credentials_file: Path
    token_file: Path
    timezone: ZoneInfo
    gemini_api_key: str | None


def load_google_paths() -> tuple[Path, Path]:
    load_dotenv(ROOT_DIR / ".env")
    return (
        _path("GOOGLE_CREDENTIALS_FILE", "credentials.json"),
        _path("GOOGLE_TOKEN_FILE", "token.json"),
    )


def load_settings() -> Settings:
    load_dotenv(ROOT_DIR / ".env")
    credentials_file, token_file = load_google_paths()
    return Settings(
        discord_token=_required("DISCORD_TOKEN"),
        guild_id=int(_required("GUILD_ID")),
        uni_channel_id=int(_required("UNI_CHANNEL_ID")),
        natacao_channel_id=int(_required("NATACAO_CHANNEL_ID")),
        owner_id=int(_required("OWNER_ID")),
        calendar_id=os.getenv("GOOGLE_CALENDAR_ID") or "primary",
        credentials_file=credentials_file,
        token_file=token_file,
        timezone=ZoneInfo(os.getenv("TIMEZONE") or "Europe/Lisbon"),
        gemini_api_key=os.getenv("GEMINI_API_KEY") or None,
    )
