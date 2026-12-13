from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.application.ports.booking_repository import IBookingRepository
from app.application.ports.clock import IClock
from app.application.ports.unit_of_work import IUnitOfWork
from app.application.use_cases.add_seats import AddSeats
from app.application.use_cases.book_tickets import BookTickets
from app.application.use_cases.cancel_booking import CancelBooking
from app.application.use_cases.get_my_bookings import GetMyBookings
from app.infrastructure.db.session import get_db_session
from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
from app.infrastructure.repositories.booking_repository import PostgresBookingRepository
from app.infrastructure.time.clock import SystemClock


def get_booking_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> IBookingRepository:
    """Provide the PostgreSQL booking repository for the current request session."""
    return PostgresBookingRepository(session)


def get_clock() -> IClock:
    """Provide the UTC system clock."""
    return SystemClock()


def get_unit_of_work(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> IUnitOfWork:
    """Provide a Unit of Work wired to a fresh-session factory on the active DB bind."""
    session_factory = async_sessionmaker(
        bind=session.bind,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    return SqlAlchemyUnitOfWork(session_factory)


def get_book_tickets_use_case(
    uow: Annotated[IUnitOfWork, Depends(get_unit_of_work)],
    clock: Annotated[IClock, Depends(get_clock)],
) -> BookTickets:
    """Provide the BookTickets use case."""
    return BookTickets(uow=uow, clock=clock)


def get_add_seats_use_case(
    uow: Annotated[IUnitOfWork, Depends(get_unit_of_work)],
) -> AddSeats:
    """Provide the AddSeats use case."""
    return AddSeats(uow=uow)


def get_my_bookings_use_case(
    booking_repository: Annotated[IBookingRepository, Depends(get_booking_repository)],
) -> GetMyBookings:
    """Provide the GetMyBookings use case using the request session."""
    return GetMyBookings(booking_repository=booking_repository)


def get_cancel_booking_use_case(
    uow: Annotated[IUnitOfWork, Depends(get_unit_of_work)],
    clock: Annotated[IClock, Depends(get_clock)],
) -> CancelBooking:
    """Provide the CancelBooking use case."""
    return CancelBooking(uow=uow, clock=clock)
