from dataclasses import dataclass
from uuid import UUID

from app.application.ports.unit_of_work import IUnitOfWork
from app.domain.entities.event import Event


@dataclass(frozen=True, slots=True)
class AddSeatsInput:
    """Input data required for an admin to add seats to an event."""

    event_id: UUID
    seats: int


class AddSeats:
    """Use case for incrementing available seats on an event."""

    def __init__(self, uow: IUnitOfWork) -> None:
        self._uow = uow

    async def execute(self, data: AddSeatsInput) -> Event:
        """Validate seat count, lock event, and increment seats_available."""
        raise NotImplementedError
