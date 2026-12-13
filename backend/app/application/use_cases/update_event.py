from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from app.application.ports.clock import IClock
from app.application.ports.event_repository import IEventRepository
from app.domain.entities.event import Event
from app.domain.exceptions.event import (
    DuplicateEventCodeError,
    EventNotFoundError,
    InvalidEventDataError,
)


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

        existing = await self._event_repository.get_by_id(
                data.event_id
            )

        if existing is None:
                raise EventNotFoundError()

        event_code = data.event_code.strip().upper()

        if data.ticket_price < 0:
            raise InvalidEventDataError("Ticket price cannot be negative.")

        if data.seats_available < 0:
            raise InvalidEventDataError("Available seats cannot be negative.")

        if data.date_time.utcoffset() is None:
            raise InvalidEventDataError("Event date must include a timezone.")

        if data.date_time <= self._clock.now():
            raise InvalidEventDataError("Event date must be in the future.")

        event_with_code = await self._event_repository.get_by_code(
            event_code
        )

        if (
            event_with_code is not None
            and event_with_code.id != data.event_id
        ):
            raise DuplicateEventCodeError()

        updated_event = Event(
            id=existing.id,
            event_code=event_code,
            name=data.name.strip(),
            venue=data.venue.strip(),
            category=data.category.strip(),
            date_time=data.date_time,
            ticket_price=data.ticket_price,
            seats_available=data.seats_available,
            created_at=existing.created_at,
        )

        return await self._event_repository.update(updated_event)
