from dataclasses import dataclass
from uuid import UUID

from app.application.ports.clock import IClock
from app.application.ports.unit_of_work import IUnitOfWork
from app.domain.entities.booking import Booking, BookingStatus
from app.domain.exceptions.booking import (
    BookingAlreadyCancelledError,
    BookingNotFoundError,
    PastEventCancellationError,
    UnauthorizedCancellationError,
)
from app.domain.exceptions.event import EventNotFoundError


@dataclass(frozen=True, slots=True)
class CancelBookingInput:
    """Input data required to cancel a booking."""

    booking_id: UUID
    user_id: UUID


class CancelBooking:
    """Use case for cancelling a booking and restoring event seats."""

    def __init__(self, uow: IUnitOfWork, clock: IClock) -> None:
        self._uow = uow
        self._clock = clock

    async def execute(self, data: CancelBookingInput) -> Booking:
        """Validate ownership/timing/status, restore seats, and mark cancelled."""
        async with self._uow:
            booking = await self._uow.bookings.get_by_id_for_update(data.booking_id)
            if booking is None:
                raise BookingNotFoundError()

            if booking.user_id != data.user_id:
                raise UnauthorizedCancellationError()

            if booking.status == BookingStatus.CANCELLED:
                raise BookingAlreadyCancelledError()

            event = await self._uow.events.get_by_id_for_update(booking.event_id)
            if event is None:
                raise EventNotFoundError()

            if event.date_time <= self._clock.now():
                raise PastEventCancellationError()

            booking.status = BookingStatus.CANCELLED
            event.seats_available += booking.tickets

            updated_booking = await self._uow.bookings.update(booking)
            await self._uow.events.update(event)
            await self._uow.commit()
            return updated_booking
