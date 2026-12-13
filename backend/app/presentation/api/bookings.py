from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.application.use_cases.add_seats import AddSeats, AddSeatsInput
from app.application.use_cases.book_tickets import BookTickets, BookTicketsInput
from app.application.use_cases.cancel_booking import CancelBooking, CancelBookingInput
from app.application.use_cases.get_my_bookings import GetMyBookings
from app.domain.entities.user import User
from app.presentation.dependencies.auth import get_current_user, require_admin
from app.presentation.dependencies.bookings import (
    get_add_seats_use_case,
    get_book_tickets_use_case,
    get_cancel_booking_use_case,
    get_my_bookings_use_case,
)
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
    use_case: Annotated[BookTickets, Depends(get_book_tickets_use_case)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> BookingResponse:
    """Book tickets for an event (Authenticated users)."""
    booking = await use_case.execute(
        BookTicketsInput(
            user_id=current_user.id,
            event_id=event_id,
            tickets=request.tickets,
        )
    )
    return BookingResponse.model_validate(booking)


@router.post(
    "/events/{event_id}/add-seats",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
)
async def add_seats(
    event_id: UUID,
    request: AddSeatsRequest,
    use_case: Annotated[AddSeats, Depends(get_add_seats_use_case)],
    _: Annotated[User, Depends(require_admin)],
) -> EventResponse:
    """Add seats to an existing event (Admin only)."""
    event = await use_case.execute(
        AddSeatsInput(
            event_id=event_id,
            seats=request.seats,
        )
    )
    return EventResponse.model_validate(event)


@router.get(
    "/bookings/me",
    response_model=list[BookingResponse],
    status_code=status.HTTP_200_OK,
)
async def get_my_bookings(
    use_case: Annotated[GetMyBookings, Depends(get_my_bookings_use_case)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[BookingResponse]:
    """List bookings owned by the authenticated user."""
    bookings = await use_case.execute(current_user.id)
    return [BookingResponse.model_validate(booking) for booking in bookings]


@router.post(
    "/bookings/{booking_id}/cancel",
    response_model=BookingResponse,
    status_code=status.HTTP_200_OK,
)
async def cancel_booking(
    booking_id: UUID,
    use_case: Annotated[CancelBooking, Depends(get_cancel_booking_use_case)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> BookingResponse:
    """Cancel a booking owned by the authenticated user."""
    booking = await use_case.execute(
        CancelBookingInput(
            booking_id=booking_id,
            user_id=current_user.id,
        )
    )
    return BookingResponse.model_validate(booking)
