"""Event management: CRUD, search, and seat top-ups. All validation lives here."""
import math
import sqlite3
from datetime import datetime
from typing import Optional

from ..database import transaction
from ..errors import Conflict, NotFound, ValidationFailed
from ..timeutil import Clock, from_storage, parse_query_datetime, to_storage, utcnow

_TEXT_FIELDS = ("code", "name", "venue", "category")
_UPDATABLE = _TEXT_FIELDS + ("event_datetime", "price")


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _clean_text(field: str, value) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationFailed(f"{field} is required")
    return value.strip()


def _clean_price(value) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValidationFailed("price must be a number that is 0 or more")
    return round(float(value), 2)


def _clean_datetime(value) -> str:
    if not isinstance(value, datetime):
        raise ValidationFailed("event_datetime must be a valid date and time")
    return to_storage(value)


def _clean_whole_number(field: str, value, minimum: int) -> int:
    if not _is_int(value) or value < minimum:
        raise ValidationFailed(f"{field} must be a whole number of at least {minimum}")
    return value


class EventService:
    def __init__(self, conn: sqlite3.Connection, clock: Clock = utcnow):
        self._conn, self._clock = conn, clock

    # ---- serialisation -------------------------------------------------
    def _to_dict(self, row: sqlite3.Row) -> dict:
        started = from_storage(row["event_datetime"]) <= self._clock()
        return {
            "id": row["id"], "code": row["code"], "name": row["name"], "venue": row["venue"],
            "category": row["category"], "event_datetime": row["event_datetime"],
            "price": row["price"], "seats_available": row["seats_available"],
            "sold_out": row["seats_available"] == 0, "has_started": started,
        }

    def _get_row(self, event_id: int) -> sqlite3.Row:
        row = self._conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if row is None:
            raise NotFound("Event not found")
        return row

    def _assert_code_free(self, code: str, ignore_id: Optional[int] = None) -> None:
        row = self._conn.execute("SELECT id FROM events WHERE code = ?", (code,)).fetchone()
        if row is not None and row["id"] != ignore_id:
            raise Conflict(f"Event code '{code}' is already in use")

    # ---- commands ------------------------------------------------------
    def create(self, data: dict) -> dict:
        clean = {f: _clean_text(f, data.get(f)) for f in _TEXT_FIELDS}
        clean["code"] = clean["code"].upper()
        clean["event_datetime"] = _clean_datetime(data.get("event_datetime"))
        clean["price"] = _clean_price(data.get("price"))
        clean["seats_available"] = _clean_whole_number("seats_available", data.get("seats_available"), 0)
        self._assert_code_free(clean["code"])
        cur = self._conn.execute(
            "INSERT INTO events (code, name, venue, category, event_datetime, price, seats_available) "
            "VALUES (:code, :name, :venue, :category, :event_datetime, :price, :seats_available)", clean)
        return self.get(cur.lastrowid)

    def update(self, event_id: int, data: dict) -> dict:
        """Partial update. Seats are changed only through add_seats / bookings."""
        row = self._get_row(event_id)
        changes = {}
        for field in _UPDATABLE:
            if field not in data or data[field] is None:
                continue
            if field in _TEXT_FIELDS:
                changes[field] = _clean_text(field, data[field])
            elif field == "event_datetime":
                changes[field] = _clean_datetime(data[field])
            else:
                changes[field] = _clean_price(data[field])
        if "code" in changes:
            changes["code"] = changes["code"].upper()
            self._assert_code_free(changes["code"], ignore_id=row["id"])
        if changes:
            assignments = ", ".join(f"{col} = :{col}" for col in changes)  # column names are whitelisted above
            self._conn.execute(f"UPDATE events SET {assignments} WHERE id = :id", {**changes, "id": event_id})
        return self.get(event_id)

    def delete(self, event_id: int) -> None:
        """Deleting an event also deletes its bookings (ON DELETE CASCADE)."""
        self._get_row(event_id)
        self._conn.execute("DELETE FROM events WHERE id = ?", (event_id,))

    def add_seats(self, event_id: int, seats) -> dict:
        seats = _clean_whole_number("seats", seats, 1)
        with transaction(self._conn):
            self._get_row(event_id)
            self._conn.execute("UPDATE events SET seats_available = seats_available + ? WHERE id = ?",
                               (seats, event_id))
        return self.get(event_id)

    # ---- queries -------------------------------------------------------
    def get(self, event_id: int) -> dict:
        return self._to_dict(self._get_row(event_id))

    def list_upcoming(self) -> list:
        return self.search()

    def search(self, name=None, venue=None, category=None, date_from=None, date_to=None,
               min_price=None, max_price=None) -> list:
        """Upcoming events matching every filter given. Text filters are case-insensitive;
        `name`/`venue` match substrings, `category` matches exactly. Dates are inclusive."""
        where, params = ["event_datetime > ?"], [to_storage(self._clock())]

        def like(column, value):
            escaped = value.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            where.append(f"{column} LIKE ? ESCAPE '\\'")
            params.append(f"%{escaped}%")

        if name and name.strip():
            like("name", name)
        if venue and venue.strip():
            like("venue", venue)
        if category and category.strip():
            where.append("LOWER(category) = LOWER(?)")
            params.append(category.strip())

        start = parse_query_datetime(date_from, "date_from") if date_from else None
        end = parse_query_datetime(date_to, "date_to", end_of_day=True) if date_to else None
        if start and end and start > end:
            raise ValidationFailed("date_from must not be after date_to")
        if start:
            where.append("event_datetime >= ?")
            params.append(to_storage(start))
        if end:
            where.append("event_datetime <= ?")
            params.append(to_storage(end))

        if min_price is not None and max_price is not None and min_price > max_price:
            raise ValidationFailed("min_price must not be greater than max_price")
        if min_price is not None:
            where.append("price >= ?")
            params.append(min_price)
        if max_price is not None:
            where.append("price <= ?")
            params.append(max_price)

        rows = self._conn.execute(
            f"SELECT * FROM events WHERE {' AND '.join(where)} ORDER BY event_datetime, id", params).fetchall()
        return [self._to_dict(r) for r in rows]
