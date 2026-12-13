from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.booking import Booking


class IBookingRepository(ABC):
    """Port defining persistence and query operations for Booking entities."""

    @abstractmethod
    async def get_by_id(self, booking_id: UUID) -> Booking | None:
        """Return a booking matching the given ID, or None if not found."""

    @abstractmethod
    async def get_by_id_for_update(self, booking_id: UUID) -> Booking | None:
        """Return a booking locked for update within an active transaction."""

    @abstractmethod
    async def create(self, booking: Booking) -> Booking:
        """Persist a new booking entity and return the saved booking."""

    @abstractmethod
    async def list_by_user(self, user_id: UUID) -> list[Booking]:
        """Return all bookings belonging to the given user."""

    @abstractmethod
    async def update(self, booking: Booking) -> Booking:
        """Persist updates to an existing booking and return the updated booking."""
