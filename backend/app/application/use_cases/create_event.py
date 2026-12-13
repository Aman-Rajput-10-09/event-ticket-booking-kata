from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.application.ports.clock import IClock
from app.application.ports.event_repository import IEventRepository
from app.domain.entities.event import Event
from uuid import uuid4

from app.domain.exceptions.event import (
    DuplicateEventCodeError,
    InvalidEventDataError,
)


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

    from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from app.application.ports.clock import IClock
from app.application.ports.event_repository import IEventRepository
from app.domain.entities.event import Event
from app.domain.exceptions.event import (
    DuplicateEventCodeError,
    InvalidEventDataError,
)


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
        event_code = data.event_code.strip().upper()
        now = self._clock.now()

        if data.ticket_price < 0:
            raise InvalidEventDataError("Ticket price cannot be negative.")

        if data.seats_available < 0:
            raise InvalidEventDataError("Available seats cannot be negative.")

        if data.date_time.utcoffset() is None:
            raise InvalidEventDataError("Event date must include a timezone.")

        if data.date_time <= now:
            raise InvalidEventDataError("Event date must be in the future.")

        existing = await self._event_repository.get_by_code(event_code)

        if existing is not None:
            raise DuplicateEventCodeError()

        event = Event(
            id=uuid4(),
            event_code=event_code,
            name=data.name.strip(),
            venue=data.venue.strip(),
            category=data.category.strip(),
            date_time=data.date_time,
            ticket_price=data.ticket_price,
            seats_available=data.seats_available,
            created_at=now,
        )

        return await self._event_repository.create(event)