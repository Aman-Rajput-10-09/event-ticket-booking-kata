from abc import ABC, abstractmethod
from types import TracebackType

from app.application.ports.booking_repository import IBookingRepository
from app.application.ports.event_repository import IEventRepository


class IUnitOfWork(ABC):
    """Transactional boundary coordinating repositories with row-level locking."""

    events: IEventRepository
    bookings: IBookingRepository

    @abstractmethod
    async def __aenter__(self) -> "IUnitOfWork":
        """Enter the transactional context."""

    @abstractmethod
    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit the transactional context, rolling back on unhandled exceptions."""

    @abstractmethod
    async def commit(self) -> None:
        """Commit the current transaction."""

    @abstractmethod
    async def rollback(self) -> None:
        """Roll back the current transaction."""
