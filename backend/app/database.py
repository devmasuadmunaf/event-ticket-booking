"""SQLite connection helpers and schema. SQLite is a real on-disk database (not in-memory)."""
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    code             TEXT NOT NULL UNIQUE COLLATE NOCASE,
    name             TEXT NOT NULL,
    venue            TEXT NOT NULL,
    category         TEXT NOT NULL,
    event_datetime   TEXT NOT NULL,
    price            REAL NOT NULL CHECK (price >= 0),
    seats_available  INTEGER NOT NULL CHECK (seats_available >= 0)
);
CREATE INDEX IF NOT EXISTS idx_events_datetime ON events (event_datetime);

CREATE TABLE IF NOT EXISTS bookings (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER NOT NULL REFERENCES users (id),
    event_id         INTEGER NOT NULL REFERENCES events (id) ON DELETE CASCADE,
    tickets          INTEGER NOT NULL CHECK (tickets >= 1),
    price_per_ticket REAL NOT NULL,
    total_price      REAL NOT NULL,
    booked_at        TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'confirmed' CHECK (status IN ('confirmed', 'cancelled')),
    cancelled_at     TEXT
);
CREATE INDEX IF NOT EXISTS idx_bookings_user ON bookings (user_id);
"""


def connect(path: str) -> sqlite3.Connection:
    # isolation_level=None -> we control transactions explicitly (see `transaction`).
    # check_same_thread=False: FastAPI may set up and use a request's connection on
    # different worker threads; a connection is never shared between requests.
    conn = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)


@contextmanager
def transaction(conn: sqlite3.Connection):
    """Write transaction. BEGIN IMMEDIATE takes the write lock up-front so concurrent
    bookings cannot both read the same 'seats available' value."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")
