from uuid import UUID

from fastapi import APIRouter, status

from app.presentation.schemas.booking import (
    AddSeatsRequest,
    BookTicketsRequest,
    BookingResponse,
)
from app.presentation.schemas.event import EventResponse

router = APIRouter(prefix="/api", tags=["Bookings"])


@router.post(
    "/events/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
async def book_tickets(
    event_id: UUID,
    request: BookTicketsRequest,
) -> BookingResponse:
    """Book tickets for an event (Authenticated users)."""
    raise NotImplementedError


@router.post(
    "/events/{event_id}/add-seats",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
)
async def add_seats(
    event_id: UUID,
    request: AddSeatsRequest,
) -> EventResponse:
    """Add seats to an existing event (Admin only)."""
    raise NotImplementedError


@router.get(
    "/bookings/me",
    response_model=list[BookingResponse],
    status_code=status.HTTP_200_OK,
)
async def get_my_bookings() -> list[BookingResponse]:
    """List bookings owned by the authenticated user."""
    raise NotImplementedError


@router.post(
    "/bookings/{booking_id}/cancel",
    response_model=BookingResponse,
    status_code=status.HTTP_200_OK,
)
async def cancel_booking(
    booking_id: UUID,
) -> BookingResponse:
    """Cancel a booking owned by the authenticated user."""
    raise NotImplementedError
