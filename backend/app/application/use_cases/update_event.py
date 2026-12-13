from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from app.application.ports.clock import IClock
from app.application.ports.event_repository import IEventRepository
from app.domain.entities.event import Event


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
        raise NotImplementedError
