from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.application.ports.clock import IClock
from app.application.ports.event_repository import IEventRepository
from app.domain.entities.event import Event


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
        raise NotImplementedError
