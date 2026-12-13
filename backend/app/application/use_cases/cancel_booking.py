from dataclasses import dataclass
from uuid import UUID

from app.application.ports.clock import IClock
from app.application.ports.unit_of_work import IUnitOfWork
from app.domain.entities.booking import Booking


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
        raise NotImplementedError
