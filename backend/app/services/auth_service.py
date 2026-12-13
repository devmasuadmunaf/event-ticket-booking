"""Registration, login and token authentication."""
import re
import sqlite3

from ..config import Settings
from ..errors import Conflict, Unauthorized, ValidationFailed
from ..security import create_token, decode_token, hash_password, verify_password
from ..timeutil import Clock, to_storage, utcnow

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8


def public_user(row: sqlite3.Row) -> dict:
    return {"id": row["id"], "name": row["name"], "email": row["email"], "role": row["role"]}


class AuthService:
    def __init__(self, conn: sqlite3.Connection, settings: Settings, clock: Clock = utcnow):
        self._conn, self._settings, self._clock = conn, settings, clock

    def register(self, name, email, password, role: str = "user") -> dict:
        """`role` is only for trusted callers (the admin seed script); the API never passes it."""
        if not isinstance(name, str) or not name.strip():
            raise ValidationFailed("Name is required")
        if not isinstance(email, str) or not _EMAIL_RE.match(email.strip()):
            raise ValidationFailed("A valid email address is required")
        if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
            raise ValidationFailed(f"Password must be at least {MIN_PASSWORD_LENGTH} characters")
        email = email.strip().lower()
        if self._conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            raise Conflict("An account with this email already exists")
        cur = self._conn.execute(
            "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
            (name.strip(), email, hash_password(password), role, to_storage(self._clock())),
        )
        return self.get_user(cur.lastrowid)

    def login(self, email, password) -> dict:
        row = None
        if isinstance(email, str) and isinstance(password, str):
            row = self._conn.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
        # Same message for "unknown email" and "wrong password" so accounts can't be enumerated.
        if row is None or not verify_password(password, row["password_hash"]):
            raise Unauthorized("Invalid email or password")
        token = create_token(row["id"], row["role"], self._settings.jwt_secret,
                             self._settings.token_ttl_minutes, self._clock)
        return {"access_token": token, "token_type": "bearer", "user": public_user(row)}

    def get_user(self, user_id: int) -> dict:
        row = self._conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            raise Unauthorized("User no longer exists")
        return public_user(row)

    def authenticate(self, token: str) -> dict:
        payload = decode_token(token, self._settings.jwt_secret, self._clock)
        return self.get_user(int(payload["sub"]))
