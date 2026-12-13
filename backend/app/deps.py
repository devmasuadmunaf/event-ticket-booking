"""FastAPI dependencies: per-request DB connection, services, and auth guards."""
from fastapi import Depends, Request

from .database import connect
from .errors import Forbidden, Unauthorized
from .services.auth_service import AuthService
from .services.booking_service import BookingService
from .services.event_service import EventService


def get_conn(request: Request):
    conn = connect(request.app.state.settings.database_path)
    try:
        yield conn
    finally:
        conn.close()


def get_auth_service(request: Request, conn=Depends(get_conn)) -> AuthService:
    return AuthService(conn, request.app.state.settings, request.app.state.clock)


def get_event_service(request: Request, conn=Depends(get_conn)) -> EventService:
    return EventService(conn, request.app.state.clock)


def get_booking_service(request: Request, conn=Depends(get_conn)) -> BookingService:
    return BookingService(conn, request.app.state.clock)


def get_current_user(request: Request, auth: AuthService = Depends(get_auth_service)) -> dict:
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise Unauthorized("Authentication required")
    return auth.authenticate(token)


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user["role"] != "admin":
        raise Forbidden("Administrator access required")
    return user
