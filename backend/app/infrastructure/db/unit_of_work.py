from types import TracebackType

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.application.ports.unit_of_work import IUnitOfWork
from app.infrastructure.repositories.booking_repository import PostgresBookingRepository
from app.infrastructure.repositories.event_repository import PostgresEventRepository


class SqlAlchemyUnitOfWork(IUnitOfWork):
    """SQLAlchemy async unit of work coordinating event and booking repositories."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._session: AsyncSession | None = None

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        """Enter the transactional context and bind repositories to one session."""
        self._session = self._session_factory()
        self.events = PostgresEventRepository(self._session, autocommit=False)
        self.bookings = PostgresBookingRepository(self._session)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit the transactional context, rolling back uncommitted work and closing."""
        if self._session is None:
            return

        try:
            if exc_type is not None or self._session.in_transaction():
                await self.rollback()
        finally:
            await self._session.close()
            self._session = None

    async def commit(self) -> None:
        """Commit the current transaction."""
        if self._session is None:
            raise RuntimeError("Unit of work session is not active.")
        await self._session.commit()

    async def rollback(self) -> None:
        """Roll back the current transaction."""
        if self._session is None:
            raise RuntimeError("Unit of work session is not active.")
        await self._session.rollback()

