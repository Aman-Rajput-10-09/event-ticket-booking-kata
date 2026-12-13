from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.application.ports.booking_repository import IBookingRepository
from app.domain.entities.booking import Booking


class PostgresBookingRepository(IBookingRepository):
    """PostgreSQL implementation of IBookingRepository using AsyncSession."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, booking_id: UUID) -> Booking | None:
        """Return a booking matching the given ID, or None if not found."""
        raise NotImplementedError

    async def get_by_id_for_update(self, booking_id: UUID) -> Booking | None:
        """Return a booking locked for update within an active transaction."""
        raise NotImplementedError

    async def create(self, booking: Booking) -> Booking:
        """Persist a new booking entity and return the saved booking."""
        raise NotImplementedError

    async def list_by_user(self, user_id: UUID) -> list[Booking]:
        """Return all bookings belonging to the given user."""
        raise NotImplementedError

    async def update(self, booking: Booking) -> Booking:
        """Persist updates to an existing booking and return the updated booking."""
        raise NotImplementedError
