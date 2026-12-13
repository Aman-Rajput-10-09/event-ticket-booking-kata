from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from app.application.ports.clock import IClock
from app.application.ports.event_repository import IEventRepository
from app.application.use_cases._event_validation import (
    normalize_and_validate_event_fields,
)
from app.domain.entities.event import Event
from app.domain.exceptions.event import DuplicateEventCodeError, EventNotFoundError


@dataclass(frozen=True, slots=True)
class UpdateEventInput:
    """Input data required to update an existing event."""

    event_id: UUID
    event_code: str
    name: str
    venue: str
    category: str
    date_time: datetime
    ticket_price: Decimal
    seats_available: int


class UpdateEvent:
    """Use case for updating an existing event's details."""

    def __init__(
        self,
        event_repository: IEventRepository,
        clock: IClock,
    ) -> None:
        self._event_repository = event_repository
        self._clock = clock

    async def execute(self, data: UpdateEventInput) -> Event:
        """Validate updated event details, check code uniqueness, and persist."""
        existing = await self._event_repository.get_by_id(data.event_id)
        if existing is None:
            raise EventNotFoundError()

        event_code, name, venue, category = normalize_and_validate_event_fields(
            event_code=data.event_code,
            name=data.name,
            venue=data.venue,
            category=data.category,
            date_time=data.date_time,
            ticket_price=data.ticket_price,
            seats_available=data.seats_available,
            now=self._clock.now(),
        )

        event_with_code = await self._event_repository.get_by_code(event_code)
        if event_with_code is not None and event_with_code.id != data.event_id:
            raise DuplicateEventCodeError()

        updated_event = Event(
            id=existing.id,
            event_code=event_code,
            name=name,
            venue=venue,
            category=category,
            date_time=data.date_time,
            ticket_price=data.ticket_price,
            seats_available=data.seats_available,
            created_at=existing.created_at,
        )
        return await self._event_repository.update(updated_event)
