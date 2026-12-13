import threading
from datetime import timedelta

from app.database import connect
from app.errors import Conflict, Forbidden, NotFound, ValidationFailed
from app.services.booking_service import BookingService
from tests.helpers import NOW, DbTestCase


class BookTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.make_user()
        self.event = self.make_event(price=50, seats_available=10)

    def seats(self):
        return self.events.get(self.event["id"])["seats_available"]

    def test_booking_stores_every_required_field(self):
        b = self.bookings.book(self.user["id"], self.event["id"], 2)
        self.assertEqual(b["user_id"], self.user["id"])
        self.assertEqual(b["event_id"], self.event["id"])
        self.assertEqual(b["tickets"], 2)
        self.assertEqual(b["total_price"], 100.0)
        self.assertEqual(b["booked_at"], "2026-06-01T12:00:00Z")
        self.assertEqual(b["status"], "confirmed")

    def test_booking_decreases_seats_by_ticket_count(self):
        self.bookings.book(self.user["id"], self.event["id"], 3)
        self.assertEqual(self.seats(), 7)

    def test_can_book_exactly_the_remaining_seats(self):
        self.bookings.book(self.user["id"], self.event["id"], 10)
        self.assertEqual(self.seats(), 0)
        self.assertTrue(self.events.get(self.event["id"])["sold_out"])

    def test_total_price_uses_price_at_time_of_booking(self):
        b = self.bookings.book(self.user["id"], self.event["id"], 2)
        self.events.update(self.event["id"], {"price": 999})
        self.assertEqual(self.bookings.list_for_user(self.user["id"])[0]["total_price"], b["total_price"])
        self.assertEqual(self.bookings.list_for_user(self.user["id"])[0]["price_per_ticket"], 50.0)

    def test_total_price_is_rounded_to_cents(self):
        event = self.make_event(code="CENTS", price=19.99, seats_available=5)
        self.assertEqual(self.bookings.book(self.user["id"], event["id"], 3)["total_price"], 59.97)

    def test_invalid_ticket_counts_are_rejected_and_seats_unchanged(self):
        for bad in (0, -1, 1.5, "2", None, True, [], 11):
            with self.assertRaises(ValidationFailed, msg=repr(bad)):
                self.bookings.book(self.user["id"], self.event["id"], bad)
        self.assertEqual(self.seats(), 10)
        self.assertEqual(self.bookings.list_for_user(self.user["id"]), [])

    def test_exceeding_available_seats_gives_clear_error(self):
        with self.assertRaises(ValidationFailed) as ctx:
            self.bookings.book(self.user["id"], self.event["id"], 11)
        self.assertIn("Only 10 seat", ctx.exception.message)

    def test_sold_out_event_cannot_be_booked(self):
        self.events.update(self.event["id"], {})
        self.bookings.book(self.user["id"], self.event["id"], 10)
        with self.assertRaises(ValidationFailed):
            self.bookings.book(self.user["id"], self.event["id"], 1)

    def test_past_event_cannot_be_booked(self):
        self.clock.advance(days=11)
        with self.assertRaises(Conflict) as ctx:
            self.bookings.book(self.user["id"], self.event["id"], 1)
        self.assertIn("already started", ctx.exception.message)
        self.assertEqual(self.seats(), 10)

    def test_event_starting_exactly_now_cannot_be_booked(self):
        self.clock.now = NOW + timedelta(days=10)
        with self.assertRaises(Conflict):
            self.bookings.book(self.user["id"], self.event["id"], 1)

    def test_unknown_event(self):
        with self.assertRaises(NotFound):
            self.bookings.book(self.user["id"], 404, 1)

    def test_concurrent_bookings_never_oversell(self):
        """Ten threads race for 10 seats, 2 tickets each -> exactly 5 succeed."""
        results = []

        def worker():
            service = BookingService(connect(self.db_path), self.clock)
            try:
                service.book(self.user["id"], self.event["id"], 2)
                results.append("ok")
            except Exception as exc:  # noqa: BLE001 - recording any outcome
                results.append(type(exc).__name__)

        threads = [threading.Thread(target=worker) for _ in range(10)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(results.count("ok"), 5, results)
        self.assertEqual(self.seats(), 0)


class CancelTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.make_user("owner@example.com")
        self.other = self.make_user("other@example.com")
        self.event = self.make_event(seats_available=10)
        self.booking = self.bookings.book(self.user["id"], self.event["id"], 4)

    def seats(self):
        return self.events.get(self.event["id"])["seats_available"]

    def test_cancel_marks_cancelled_and_returns_seats(self):
        self.assertEqual(self.seats(), 6)
        result = self.bookings.cancel(self.user["id"], self.booking["id"])
        self.assertEqual(result["status"], "cancelled")
        self.assertFalse(result["can_cancel"])
        self.assertEqual(self.seats(), 10)

    def test_only_the_owner_can_cancel(self):
        with self.assertRaises(Forbidden):
            self.bookings.cancel(self.other["id"], self.booking["id"])
        self.assertEqual(self.seats(), 6)
        self.assertEqual(self.bookings.list_for_user(self.user["id"])[0]["status"], "confirmed")

    def test_cannot_cancel_twice_and_seats_not_returned_twice(self):
        self.bookings.cancel(self.user["id"], self.booking["id"])
        with self.assertRaises(Conflict):
            self.bookings.cancel(self.user["id"], self.booking["id"])
        self.assertEqual(self.seats(), 10)

    def test_cannot_cancel_after_event_started(self):
        self.clock.advance(days=11)
        with self.assertRaises(Conflict):
            self.bookings.cancel(self.user["id"], self.booking["id"])
        self.assertEqual(self.bookings.list_for_user(self.user["id"])[0]["status"], "confirmed")

    def test_cancel_unknown_booking(self):
        with self.assertRaises(NotFound):
            self.bookings.cancel(self.user["id"], 404)


class ListBookingsTests(DbTestCase):
    def test_lists_only_own_bookings_newest_first_with_event_details(self):
        me, other = self.make_user("me@example.com"), self.make_user("o@example.com")
        e1, e2 = self.make_event(code="E1", name="First"), self.make_event(code="E2", name="Second")
        self.bookings.book(me["id"], e1["id"], 1)
        self.clock.advance(minutes=5)
        self.bookings.book(me["id"], e2["id"], 2)
        self.bookings.book(other["id"], e1["id"], 1)
        mine = self.bookings.list_for_user(me["id"])
        self.assertEqual([b["event_name"] for b in mine], ["Second", "First"])
        self.assertTrue(all(b["can_cancel"] for b in mine))

    def test_can_cancel_flag_false_once_event_started(self):
        user, event = self.make_user(), self.make_event()
        self.bookings.book(user["id"], event["id"], 1)
        self.clock.advance(days=11)
        self.assertFalse(self.bookings.list_for_user(user["id"])[0]["can_cancel"])

    def test_deleting_an_event_removes_its_bookings(self):
        user, event = self.make_user(), self.make_event()
        self.bookings.book(user["id"], event["id"], 1)
        self.events.delete(event["id"])
        self.assertEqual(self.bookings.list_for_user(user["id"]), [])
