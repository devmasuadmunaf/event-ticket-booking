from app.errors import Conflict, Unauthorized, ValidationFailed
from tests.helpers import DbTestCase


class RegisterTests(DbTestCase):
    def test_register_returns_public_user_with_user_role(self):
        user = self.auth.register("Asha", "Asha@Example.com", "password123")
        self.assertEqual(user["email"], "asha@example.com")  # normalised
        self.assertEqual(user["role"], "user")
        self.assertNotIn("password_hash", user)

    def test_password_is_stored_hashed(self):
        self.make_user()
        stored = self.conn.execute("SELECT password_hash FROM users").fetchone()[0]
        self.assertNotEqual(stored, "password123")

    def test_duplicate_email_is_rejected_case_insensitively(self):
        self.make_user("a@example.com")
        with self.assertRaises(Conflict):
            self.auth.register("Other", "A@EXAMPLE.COM", "password123")

    def test_invalid_input_is_rejected(self):
        for name, email, pw in [("", "a@b.co", "password123"), ("N", "not-an-email", "password123"),
                                ("N", "a@b.co", "short"), (None, "a@b.co", "password123")]:
            with self.assertRaises(ValidationFailed, msg=(name, email, pw)):
                self.auth.register(name, email, pw)


class LoginTests(DbTestCase):
    def test_login_returns_token_that_authenticates_the_user(self):
        self.make_user("a@example.com")
        result = self.auth.login("A@example.com", "password123")
        self.assertEqual(result["token_type"], "bearer")
        self.assertEqual(self.auth.authenticate(result["access_token"])["email"], "a@example.com")

    def test_wrong_password_and_unknown_email_give_same_error(self):
        self.make_user("a@example.com")
        with self.assertRaises(Unauthorized) as wrong:
            self.auth.login("a@example.com", "nope-nope")
        with self.assertRaises(Unauthorized) as unknown:
            self.auth.login("ghost@example.com", "password123")
        self.assertEqual(wrong.exception.message, unknown.exception.message)

    def test_non_string_credentials_are_rejected(self):
        with self.assertRaises(Unauthorized):
            self.auth.login(None, None)

    def test_token_for_deleted_user_is_rejected(self):
        user = self.make_user()
        token = self.auth.login(user["email"], "password123")["access_token"]
        self.conn.execute("DELETE FROM users WHERE id = ?", (user["id"],))
        with self.assertRaises(Unauthorized):
            self.auth.authenticate(token)
