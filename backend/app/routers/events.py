from typing import Optional

from fastapi import APIRouter, Depends, Response

from ..deps import get_booking_service, get_current_user, get_event_service, require_admin
from ..schemas import AddSeatsRequest, BookRequest, EventCreate, EventUpdate
from ..services.booking_service import BookingService
from ..services.event_service import EventService

router = APIRouter(prefix="/api/events", tags=["events"], dependencies=[Depends(get_current_user)])


@router.get("")
def list_events(events: EventService = Depends(get_event_service)):
    return events.list_upcoming()


# NOTE: /search must be declared before /{event_id} routes.
@router.get("/search")
def search_events(name: Optional[str] = None, venue: Optional[str] = None, category: Optional[str] = None,
                  date_from: Optional[str] = None, date_to: Optional[str] = None,
                  min_price: Optional[float] = None, max_price: Optional[float] = None,
                  events: EventService = Depends(get_event_service)):
    return events.search(name, venue, category, date_from, date_to, min_price, max_price)


@router.post("", status_code=201, dependencies=[Depends(require_admin)])
def create_event(body: EventCreate, events: EventService = Depends(get_event_service)):
    return events.create(body.model_dump())


@router.put("/{event_id}", dependencies=[Depends(require_admin)])
def update_event(event_id: int, body: EventUpdate, events: EventService = Depends(get_event_service)):
    return events.update(event_id, body.model_dump(exclude_unset=True))


@router.delete("/{event_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_event(event_id: int, events: EventService = Depends(get_event_service)):
    events.delete(event_id)
    return Response(status_code=204)


@router.post("/{event_id}/add-seats", dependencies=[Depends(require_admin)])
def add_seats(event_id: int, body: AddSeatsRequest, events: EventService = Depends(get_event_service)):
    return events.add_seats(event_id, body.seats)


@router.post("/{event_id}/book", status_code=201)
def book_tickets(event_id: int, body: BookRequest, user: dict = Depends(get_current_user),
                 bookings: BookingService = Depends(get_booking_service)):
    return bookings.book(user["id"], event_id, body.tickets)
