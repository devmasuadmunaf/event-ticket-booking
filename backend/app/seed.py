"""Create the admin account and (optionally) demo events:  python -m app.seed [--demo]"""
import os
import sys
from datetime import timedelta

from .config import Settings
from .database import connect, init_db
from .errors import Conflict
from .services.auth_service import AuthService
from .services.event_service import EventService
from .timeutil import utcnow

DEMO = [
    ("CON-001", "Midnight Echoes Live", "Jawaharlal Nehru Stadium", "concert", 12, 1499, 250),
    ("CNF-001", "DevSummit 2027", "Bangalore International Centre", "conference", 30, 4999, 120),
    ("SPT-001", "City Derby: Ahmedabad vs Surat", "Narendra Modi Stadium", "sports", 20, 799, 500),
    ("THR-001", "The Last Monsoon (Play)", "Tagore Hall", "theatre", 8, 450, 80),
    ("CON-002", "Sitar & Strings Evening", "Riverfront Amphitheatre", "concert", 45, 999, 150),
]


def main() -> None:
    settings = Settings.from_env()
    conn = connect(settings.database_path)
    init_db(conn)
    auth = AuthService(conn, settings)
    try:
        auth.register(os.getenv("ADMIN_NAME", "Site Admin"), os.getenv("ADMIN_EMAIL", "admin@example.com"),
                      os.getenv("ADMIN_PASSWORD", "Admin@12345"), role="admin")
        print("Admin account created.")
    except Conflict:
        print("Admin account already exists.")
    if "--demo" in sys.argv:
        events = EventService(conn)
        for code, name, venue, category, days, price, seats in DEMO:
            try:
                events.create({"code": code, "name": name, "venue": venue, "category": category,
                               "event_datetime": utcnow() + timedelta(days=days), "price": price,
                               "seats_available": seats})
            except Conflict:
                pass
        print("Demo events ready.")


if __name__ == "__main__":
    main()
