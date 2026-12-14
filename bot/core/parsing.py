import re
import unicodedata
from datetime import date, time, timedelta

MONTHS_PT = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.strip().lower())
    return "".join(c for c in text if not unicodedata.combining(c))


_MONTH_LOOKUP = {_normalize(name): i + 1 for i, name in enumerate(MONTHS_PT)}


def parse_date(text: str, today: date) -> date:
    value = _normalize(text)
    if value == "hoje":
        return today
    if value == "amanha":
        return today + timedelta(days=1)
    if value == "ontem":
        return today - timedelta(days=1)

    match = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})(?:[/-](\d{4}))?", value)
    if match:
        day, month, year = match.groups()
        return date(int(year) if year else today.year, int(month), int(day))

    match = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", value)
    if match:
        year, month, day = map(int, match.groups())
        return date(year, month, day)

    raise ValueError(f"Data inválida: {text!r}. Usa DD/MM, DD/MM/AAAA, hoje ou amanhã.")


def parse_time(text: str) -> time:
    match = re.fullmatch(r"(\d{1,2})(?:[:h](\d{2}))?h?", _normalize(text))
    if not match:
        raise ValueError(f"Hora inválida: {text!r}. Usa HH:MM.")
    hour, minute = int(match.group(1)), int(match.group(2) or 0)
    if hour > 23 or minute > 59:
        raise ValueError(f"Hora inválida: {text!r}.")
    return time(hour, minute)


def parse_month(text: str, today: date) -> tuple[int, int]:
    value = _normalize(text)
    parts = re.split(r"[/\s-]+", value)
    month_part = parts[0]
    year = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else today.year

    if month_part.isdigit():
        month = int(month_part)
    elif month_part in _MONTH_LOOKUP:
        month = _MONTH_LOOKUP[month_part]
    else:
        raise ValueError(f"Mês inválido: {text!r}. Usa MM, MM/AAAA ou o nome do mês.")
    if not 1 <= month <= 12:
        raise ValueError(f"Mês inválido: {text!r}.")
    return year, month
