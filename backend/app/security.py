"""Password hashing (PBKDF2-HMAC-SHA256) and JWT helpers."""
import hashlib
import hmac
import os
from datetime import timedelta

import jwt

from .errors import Unauthorized
from .timeutil import Clock, utcnow

_ITERATIONS = 200_000
_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITERATIONS)
    return f"pbkdf2_sha256${_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iterations, salt_hex, digest_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def create_token(user_id: int, role: str, secret: str, ttl_minutes: int, clock: Clock = utcnow) -> str:
    now = clock()
    payload = {"sub": str(user_id), "role": role, "iat": now, "exp": now + timedelta(minutes=ttl_minutes)}
    return jwt.encode(payload, secret, algorithm=_ALGORITHM)


def decode_token(token: str, secret: str, clock: Clock = utcnow) -> dict:
    """Returns the payload, or raises Unauthorized. Expiry is checked against our clock."""
    try:
        payload = jwt.decode(token, secret, algorithms=[_ALGORITHM], options={"verify_exp": False})
    except jwt.PyJWTError:
        raise Unauthorized("Invalid authentication token")
    if payload.get("exp", 0) <= clock().timestamp():
        raise Unauthorized("Authentication token has expired")
    return payload
