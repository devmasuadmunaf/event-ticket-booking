import unittest
from datetime import timedelta

from app.errors import Unauthorized
from app.security import create_token, decode_token, hash_password, verify_password
from tests.helpers import FakeClock


class PasswordTests(unittest.TestCase):
    def test_hash_is_not_plaintext_and_verifies(self):
        stored = hash_password("s3cret-pass")
        self.assertNotIn("s3cret-pass", stored)
        self.assertTrue(verify_password("s3cret-pass", stored))

    def test_wrong_password_fails(self):
        self.assertFalse(verify_password("other", hash_password("s3cret-pass")))

    def test_same_password_gets_different_salts(self):
        self.assertNotEqual(hash_password("same"), hash_password("same"))

    def test_malformed_hash_fails_safely(self):
        self.assertFalse(verify_password("x", "garbage"))


class TokenTests(unittest.TestCase):
    def test_round_trip(self):
        clock = FakeClock()
        token = create_token(7, "admin", "test-secret-key-with-at-least-32-bytes", 30, clock)
        payload = decode_token(token, "test-secret-key-with-at-least-32-bytes", clock)
        self.assertEqual((payload["sub"], payload["role"]), ("7", "admin"))

    def test_wrong_secret_rejected(self):
        clock = FakeClock()
        with self.assertRaises(Unauthorized):
            decode_token(create_token(1, "user", "test-secret-one-with-at-least-32-bytes", 30, clock), "test-secret-two-with-at-least-32-bytes", clock)

    def test_expired_token_rejected(self):
        clock = FakeClock()
        token = create_token(1, "user", "test-secret-key-with-at-least-32-bytes", 30, clock)
        clock.advance(minutes=31)
        with self.assertRaises(Unauthorized):
            decode_token(token, "test-secret-key-with-at-least-32-bytes", clock)

    def test_garbage_token_rejected(self):
        with self.assertRaises(Unauthorized):
            decode_token("not.a.jwt", "k")
