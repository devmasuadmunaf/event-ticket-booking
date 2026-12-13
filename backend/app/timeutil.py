"""All timestamps are stored as UTC strings (YYYY-MM-DDTHH:MM:SSZ) so they sort correctly in SQL."""
from datetime import date, datetime, time, timezone
from typing import Callable

from .errors import ValidationFailed

Clock = Callable[[], datetime]
_FMT = "%Y-%m-%dT%H:%M:%SZ"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def to_storage(dt: datetime) -> str:
    """Naive datetimes are assumed to already be UTC."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime(_FMT)


def from_storage(value: str) -> datetime:
    return datetime.strptime(value, _FMT).replace(tzinfo=timezone.utc)


def parse_query_datetime(value: str, field: str, end_of_day: bool = False) -> datetime:
    """Parse a date ('2026-12-31') or ISO datetime coming from a query string."""
    try:
        if len(value) == 10:
            d = date.fromisoformat(value)
            return datetime.combine(d, time.max if end_of_day else time.min, tzinfo=timezone.utc)
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        raise ValidationFailed(f"{field} must be a date (YYYY-MM-DD) or ISO date-time")
