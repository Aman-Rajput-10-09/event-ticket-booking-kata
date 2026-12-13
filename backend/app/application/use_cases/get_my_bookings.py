from uuid import UUID

from app.application.ports.booking_repository import IBookingRepository
from app.domain.entities.booking import Booking


class GetMyBookings:
    """Use case for listing all bookings belonging to the current user."""

    def __init__(self, booking_repository: IBookingRepository) -> None:
        self._booking_repository = booking_repository

    async def execute(self, user_id: UUID) -> list[Booking]:
        """Return all bookings owned by user_id."""
        return await self._booking_repository.list_by_user(user_id)
