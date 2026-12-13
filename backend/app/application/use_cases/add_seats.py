from dataclasses import dataclass
from uuid import UUID

from app.application.ports.unit_of_work import IUnitOfWork
from app.domain.entities.event import Event
from app.domain.exceptions.booking import InvalidTicketCountError
from app.domain.exceptions.event import EventNotFoundError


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
        if (
            isinstance(data.seats, bool)
            or not isinstance(data.seats, int)
            or data.seats < 1
        ):
            raise InvalidTicketCountError("Seat count must be a positive integer.")

        async with self._uow:
            event = await self._uow.events.get_by_id_for_update(data.event_id)
            if event is None:
                raise EventNotFoundError()

            event.seats_available += data.seats
            updated_event = await self._uow.events.update(event)
            await self._uow.commit()
            return updated_event
