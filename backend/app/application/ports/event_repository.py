from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from app.domain.entities.event import Event


class IEventRepository(ABC):
    """Port defining persistence and query operations for Event entities."""

    @abstractmethod
    async def get_by_id(self, event_id: UUID) -> Event | None:
        """Return an event matching the given ID, or None if not found."""

    @abstractmethod
    async def get_by_id_for_update(self, event_id: UUID) -> Event | None:
        """Return an event locked for update within an active transaction."""

    @abstractmethod
    async def get_by_code(self, event_code: str) -> Event | None:
        """Return an event matching the given event code, or None if not found."""

    @abstractmethod
    async def create(self, event: Event) -> Event:
        """Persist a new event entity and return the saved event."""

    @abstractmethod
    async def list_upcoming(self, now: datetime) -> list[Event]:
        """Return all events with date_time strictly after now."""

    @abstractmethod
    async def search(
        self,
        *,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Event]:
        """Return events matching all provided search criteria."""

    @abstractmethod
    async def update(self, event: Event) -> Event:
        """Persist updates to an existing event and return the updated event."""

    @abstractmethod
    async def delete(self, event_id: UUID) -> None:
        """Delete an event by ID."""
