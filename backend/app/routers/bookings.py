from fastapi import APIRouter, Depends

from ..deps import get_booking_service, get_current_user
from ..services.booking_service import BookingService

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.get("/me")
def my_bookings(user: dict = Depends(get_current_user), bookings: BookingService = Depends(get_booking_service)):
    return bookings.list_for_user(user["id"])


@router.post("/{booking_id}/cancel")
def cancel_booking(booking_id: int, user: dict = Depends(get_current_user),
                   bookings: BookingService = Depends(get_booking_service)):
    return bookings.cancel(user["id"], booking_id)
