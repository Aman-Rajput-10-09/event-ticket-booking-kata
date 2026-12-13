from dataclasses import dataclass
from uuid import UUID, uuid4

from app.application.ports.clock import IClock
from app.application.ports.unit_of_work import IUnitOfWork
from app.domain.entities.booking import Booking, BookingStatus
from app.domain.exceptions.booking import (
    InsufficientSeatsError,
    InvalidTicketCountError,
    PastEventBookingError,
)
from app.domain.exceptions.event import EventNotFoundError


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
        if (
            isinstance(data.tickets, bool)
            or not isinstance(data.tickets, int)
            or data.tickets < 1
        ):
            raise InvalidTicketCountError()

        async with self._uow:
            event = await self._uow.events.get_by_id_for_update(data.event_id)
            if event is None:
                raise EventNotFoundError()

            now = self._clock.now()
            if event.date_time <= now:
                raise PastEventBookingError()

            if data.tickets > event.seats_available:
                raise InsufficientSeatsError()

            event.seats_available -= data.tickets
            await self._uow.events.update(event)

            booking = Booking(
                id=uuid4(),
                user_id=data.user_id,
                event_id=event.id,
                tickets=data.tickets,
                total_price=event.ticket_price * data.tickets,
                booked_at=now,
                status=BookingStatus.CONFIRMED,
            )
            created_booking = await self._uow.bookings.create(booking)
            await self._uow.commit()
            return created_booking
