"""Shared test fixtures: a real temp-file SQLite DB and a controllable clock."""
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from app.config import Settings
from app.database import connect, init_db
from app.services.auth_service import AuthService
from app.services.booking_service import BookingService
from app.services.event_service import EventService

NOW = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)


class FakeClock:
    def __init__(self, now=NOW):
        self.now = now

    def __call__(self):
        return self.now

    def advance(self, **kwargs):
        self.now += timedelta(**kwargs)


def event_data(**overrides):
    data = {"code": "CON-001", "name": "Rock Night", "venue": "City Arena", "category": "concert",
            "event_datetime": NOW + timedelta(days=10), "price": 50.0, "seats_available": 10}
    data.update(overrides)
    return data


class DbTestCase(unittest.TestCase):
    """Builds services on a fresh database for every test."""

    def setUp(self):
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.settings = Settings(database_path=self.db_path, jwt_secret="test-secret-for-unit-tests-at-least-32-bytes", token_ttl_minutes=60)
        self.clock = FakeClock()
        self.conn = connect(self.db_path)
        init_db(self.conn)
        self.auth = AuthService(self.conn, self.settings, self.clock)
        self.events = EventService(self.conn, self.clock)
        self.bookings = BookingService(self.conn, self.clock)

    def tearDown(self):
        self.conn.close()
        os.remove(self.db_path)

    def make_user(self, email="user@example.com", name="Test User"):
        return self.auth.register(name, email, "password123")

    def make_event(self, **overrides):
        return self.events.create(event_data(**overrides))
