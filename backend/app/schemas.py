"""Request bodies. `tickets` and `seats` are deliberately `Any`: the services own that validation
so every bad value (2.5, "2", null, 0) gets the same clear error message."""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class EventCreate(BaseModel):
    code: str
    name: str
    venue: str
    category: str
    event_datetime: datetime
    price: float
    seats_available: int


class EventUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    venue: Optional[str] = None
    category: Optional[str] = None
    event_datetime: Optional[datetime] = None
    price: Optional[float] = None


class BookRequest(BaseModel):
    tickets: Any = None


class AddSeatsRequest(BaseModel):
    seats: Any = None
