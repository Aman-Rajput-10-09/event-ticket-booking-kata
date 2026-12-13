from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.ports.booking_repository import IBookingRepository
from app.application.use_cases.add_seats import AddSeats
from app.application.use_cases.book_tickets import BookTickets
from app.application.use_cases.cancel_booking import CancelBooking
from app.application.use_cases.get_my_bookings import GetMyBookings
from app.infrastructure.db.session import get_db_session
from app.infrastructure.repositories.booking_repository import PostgresBookingRepository


def get_booking_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> IBookingRepository:
    """Provide the PostgreSQL booking repository for the current request session."""
    return PostgresBookingRepository(session)


def get_book_tickets_use_case() -> BookTickets:
    """Provide the BookTickets use case (stub for RED)."""
    raise NotImplementedError


def get_add_seats_use_case() -> AddSeats:
    """Provide the AddSeats use case (stub for RED)."""
    raise NotImplementedError


def get_my_bookings_use_case() -> GetMyBookings:
    """Provide the GetMyBookings use case (stub for RED)."""
    raise NotImplementedError


def get_cancel_booking_use_case() -> CancelBooking:
    """Provide the CancelBooking use case (stub for RED)."""
    raise NotImplementedError
