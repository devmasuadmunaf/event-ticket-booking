"""HTTP-level tests (require fastapi + httpx). They check wiring: status codes, auth guards, error shape."""
import os
import tempfile
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.auth_service import AuthService
from tests.helpers import NOW, FakeClock


@pytest.fixture()
def ctx():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    settings = Settings(database_path=path, jwt_secret="test-secret-for-unit-tests-at-least-32-bytes")
    clock = FakeClock()
    app = create_app(settings, clock)
    client = TestClient(app)
    yield client, settings, clock
    os.remove(path)


def make_admin(settings, clock):
    from app.database import connect
    conn = connect(settings.database_path)
    AuthService(conn, settings, clock).register("Admin", "admin@example.com", "password123", role="admin")
    conn.close()


def auth_header(client, email, password="password123", name="Person"):
    client.post("/api/auth/register", json={"name": name, "email": email, "password": password})
    token = client.post("/api/auth/login", json={"email": email, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def admin_header(client, settings, clock):
    make_admin(settings, clock)
    return auth_header(client, "admin@example.com", name="Admin")


def new_event(**overrides):
    body = {"code": "E-1", "name": "Show", "venue": "Hall", "category": "concert",
            "event_datetime": (NOW + timedelta(days=5)).isoformat(), "price": 10, "seats_available": 5}
    body.update(overrides)
    return body


def test_register_login_and_duplicate_email(ctx):
    client, *_ = ctx
    r = client.post("/api/auth/register", json={"name": "A", "email": "a@b.co", "password": "password123"})
    assert r.status_code == 201 and r.json()["role"] == "user"
    again = client.post("/api/auth/register", json={"name": "A", "email": "a@b.co", "password": "password123"})
    assert again.status_code == 409
    bad = client.post("/api/auth/login", json={"email": "a@b.co", "password": "wrong-pass"})
    assert bad.status_code == 401 and "error" in bad.json()


def test_registering_cannot_grant_admin_role(ctx):
    client, *_ = ctx
    r = client.post("/api/auth/register",
                    json={"name": "Sneaky", "email": "s@b.co", "password": "password123", "role": "admin"})
    assert r.json()["role"] == "user"


def test_protected_endpoints_require_a_token(ctx):
    client, *_ = ctx
    for method, url in [("get", "/api/events"), ("get", "/api/events/search"), ("get", "/api/bookings/me"),
                        ("post", "/api/events/1/book"), ("post", "/api/bookings/1/cancel")]:
        assert getattr(client, method)(url).status_code == 401, url
    assert client.get("/api/events", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_admin_only_endpoints_reject_regular_users(ctx):
    client, settings, clock = ctx
    user = auth_header(client, "u@b.co")
    assert client.post("/api/events", json=new_event(), headers=user).status_code == 403
    assert client.put("/api/events/1", json={"name": "x"}, headers=user).status_code == 403
    assert client.delete("/api/events/1", headers=user).status_code == 403
    assert client.post("/api/events/1/add-seats", json={"seats": 5}, headers=user).status_code == 403


def test_admin_event_lifecycle_and_duplicate_code(ctx):
    client, settings, clock = ctx
    admin = admin_header(client, settings, clock)
    created = client.post("/api/events", json=new_event(), headers=admin)
    assert created.status_code == 201
    eid = created.json()["id"]
    dup = client.post("/api/events", json=new_event(name="Other"), headers=admin)
    assert dup.status_code == 409 and "already in use" in dup.json()["error"]
    assert client.put(f"/api/events/{eid}", json={"price": 20}, headers=admin).json()["price"] == 20
    assert client.post(f"/api/events/{eid}/add-seats", json={"seats": 7}, headers=admin).json()["seats_available"] == 12
    assert client.delete(f"/api/events/{eid}", headers=admin).status_code == 204
    assert client.get("/api/events", headers=admin).json() == []


def test_search_route_is_not_shadowed_by_id_route(ctx):
    client, settings, clock = ctx
    admin = admin_header(client, settings, clock)
    client.post("/api/events", json=new_event(), headers=admin)
    r = client.get("/api/events/search", params={"name": "sho", "max_price": 10}, headers=admin)
    assert r.status_code == 200 and len(r.json()) == 1


def test_booking_flow_and_error_cases(ctx):
    client, settings, clock = ctx
    admin = admin_header(client, settings, clock)
    eid = client.post("/api/events", json=new_event(), headers=admin).json()["id"]
    user, other = auth_header(client, "u@b.co"), auth_header(client, "o@b.co")

    for bad in (0, -1, 2.5, "2", None, 99):
        r = client.post(f"/api/events/{eid}/book", json={"tickets": bad}, headers=user)
        assert r.status_code == 400 and "error" in r.json(), bad
    assert client.get("/api/events", headers=user).json()[0]["seats_available"] == 5

    booked = client.post(f"/api/events/{eid}/book", json={"tickets": 2}, headers=user)
    assert booked.status_code == 201 and booked.json()["total_price"] == 20
    assert client.get("/api/events", headers=user).json()[0]["seats_available"] == 3

    bid = booked.json()["id"]
    assert client.post(f"/api/bookings/{bid}/cancel", headers=other).status_code == 403
    assert client.post(f"/api/bookings/{bid}/cancel", headers=user).json()["status"] == "cancelled"
    assert client.post(f"/api/bookings/{bid}/cancel", headers=user).status_code == 409
    assert client.get("/api/events", headers=user).json()[0]["seats_available"] == 5
    assert len(client.get("/api/bookings/me", headers=user).json()) == 1
    assert client.get("/api/bookings/me", headers=other).json() == []


def test_booking_a_started_event_is_rejected(ctx):
    client, settings, clock = ctx
    admin = admin_header(client, settings, clock)
    eid = client.post("/api/events", json=new_event(), headers=admin).json()["id"]
    clock.advance(days=6)
    # Authenticate after advancing the fake clock so the token is still valid.
    user = auth_header(client, "u@b.co")
    assert client.post(f"/api/events/{eid}/book", json={"tickets": 1}, headers=user).status_code == 409


def test_validation_errors_use_the_same_error_shape(ctx):
    client, settings, clock = ctx
    admin = admin_header(client, settings, clock)
    r = client.post("/api/events", json={"name": "only a name"}, headers=admin)
    assert r.status_code == 422 and r.json()["error"].startswith("Invalid request")
