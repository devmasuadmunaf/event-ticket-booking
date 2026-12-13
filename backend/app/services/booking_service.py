"""Booking and cancellation rules. Seat counts only ever change inside a write transaction."""
import sqlite3

from ..database import transaction
from ..errors import Conflict, Forbidden, NotFound, ValidationFailed
from ..timeutil import Clock, from_storage, to_storage, utcnow

_SELECT = (
    "SELECT b.*, e.code AS event_code, e.name AS event_name, e.venue AS event_venue, "
    "e.event_datetime AS event_datetime FROM bookings b JOIN events e ON e.id = b.event_id"
)


class BookingService:
    def __init__(self, conn: sqlite3.Connection, clock: Clock = utcnow):
        self._conn, self._clock = conn, clock

    def _to_dict(self, row: sqlite3.Row) -> dict:
        starts_in_future = from_storage(row["event_datetime"]) > self._clock()
        return {
            "id": row["id"], "user_id": row["user_id"], "event_id": row["event_id"],
            "event_code": row["event_code"], "event_name": row["event_name"],
            "event_venue": row["event_venue"], "event_datetime": row["event_datetime"],
            "tickets": row["tickets"], "price_per_ticket": row["price_per_ticket"],
            "total_price": row["total_price"], "booked_at": row["booked_at"],
            "status": row["status"], "cancelled_at": row["cancelled_at"],
            "can_cancel": row["status"] == "confirmed" and starts_in_future,
        }

    def _fetch(self, booking_id: int) -> sqlite3.Row:
        row = self._conn.execute(f"{_SELECT} WHERE b.id = ?", (booking_id,)).fetchone()
        if row is None:
            raise NotFound("Booking not found")
        return row

    def book(self, user_id: int, event_id: int, tickets) -> dict:
        # Validate the request shape first, so an invalid request never touches seats.
        if isinstance(tickets, bool) or not isinstance(tickets, int) or tickets < 1:
            raise ValidationFailed("tickets must be a whole number of at least 1")
        now = self._clock()
        with transaction(self._conn):
            event = self._conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
            if event is None:
                raise NotFound("Event not found")
            if from_storage(event["event_datetime"]) <= now:
                raise Conflict("This event has already started and can no longer be booked")
            if tickets > event["seats_available"]:
                raise ValidationFailed(
                    f"Only {event['seats_available']} seat(s) available; cannot book {tickets}")
            self._conn.execute("UPDATE events SET seats_available = seats_available - ? WHERE id = ?",
                               (tickets, event_id))
            price = event["price"]  # snapshot: later price changes don't alter this booking
            cur = self._conn.execute(
                "INSERT INTO bookings (user_id, event_id, tickets, price_per_ticket, total_price, booked_at, status) "
                "VALUES (?, ?, ?, ?, ?, ?, 'confirmed')",
                (user_id, event_id, tickets, price, round(price * tickets, 2), to_storage(now)))
            booking_id = cur.lastrowid
        return self._to_dict(self._fetch(booking_id))

    def cancel(self, user_id: int, booking_id: int) -> dict:
        now = self._clock()
        with transaction(self._conn):
            booking = self._fetch(booking_id)
            if booking["user_id"] != user_id:
                raise Forbidden("You can only cancel your own bookings")
            if booking["status"] == "cancelled":
                raise Conflict("This booking has already been cancelled")
            if from_storage(booking["event_datetime"]) <= now:
                raise Conflict("This event has already started; the booking can no longer be cancelled")
            self._conn.execute("UPDATE bookings SET status = 'cancelled', cancelled_at = ? WHERE id = ?",
                               (to_storage(now), booking_id))
            self._conn.execute("UPDATE events SET seats_available = seats_available + ? WHERE id = ?",
                               (booking["tickets"], booking["event_id"]))
        return self._to_dict(self._fetch(booking_id))

    def list_for_user(self, user_id: int) -> list:
        rows = self._conn.execute(f"{_SELECT} WHERE b.user_id = ? ORDER BY b.booked_at DESC, b.id DESC",
                                  (user_id,)).fetchall()
        return [self._to_dict(r) for r in rows]
