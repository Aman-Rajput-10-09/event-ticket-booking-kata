from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from app.application.ports.clock import IClock
from app.application.ports.event_repository import IEventRepository
from app.application.use_cases._event_validation import (
    normalize_and_validate_event_fields,
)
from app.domain.entities.event import Event
from app.domain.exceptions.event import DuplicateEventCodeError


@dataclass(frozen=True, slots=True)
class CreateEventInput:
    """Input data required to create a new event."""

    event_code: str
    name: str
    venue: str
    category: str
    date_time: datetime
    ticket_price: Decimal
    seats_available: int


class CreateEvent:
    """Use case for creating a new event."""

    def __init__(
        self,
        event_repository: IEventRepository,
        clock: IClock,
    ) -> None:
        self._event_repository = event_repository
        self._clock = clock

    async def execute(self, data: CreateEventInput) -> Event:
        """Validate event data, enforce unique event code, and persist the event."""
        now = self._clock.now()
        event_code, name, venue, category = normalize_and_validate_event_fields(
            event_code=data.event_code,
            name=data.name,
            venue=data.venue,
            category=data.category,
            date_time=data.date_time,
            ticket_price=data.ticket_price,
            seats_available=data.seats_available,
            now=now,
        )

        existing = await self._event_repository.get_by_code(event_code)
        if existing is not None:
            raise DuplicateEventCodeError()

        event = Event(
            id=uuid4(),
            event_code=event_code,
            name=name,
            venue=venue,
            category=category,
            date_time=data.date_time,
            ticket_price=data.ticket_price,
            seats_available=data.seats_available,
            created_at=now,
        )
        return await self._event_repository.create(event)
