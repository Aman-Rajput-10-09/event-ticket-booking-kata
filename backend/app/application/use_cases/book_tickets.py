from dataclasses import dataclass
from uuid import UUID

from app.application.ports.clock import IClock
from app.application.ports.unit_of_work import IUnitOfWork
from app.domain.entities.booking import Booking


@dataclass(frozen=True, slots=True)
class BookTicketsInput:
    """Input data required to book tickets for an event."""

    user_id: UUID
    event_id: UUID
    tickets: int


class BookTickets:
    """Use case for booking tickets with transactional seat decrement."""

    def __init__(self, uow: IUnitOfWork, clock: IClock) -> None:
        self._uow = uow
        self._clock = clock

    async def execute(self, data: BookTicketsInput) -> Booking:
        """Validate ticket count, lock event, decrement seats, and create booking."""
        raise NotImplementedError
