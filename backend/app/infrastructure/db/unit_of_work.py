from types import TracebackType

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.application.ports.unit_of_work import IUnitOfWork


class SqlAlchemyUnitOfWork(IUnitOfWork):
    """SQLAlchemy async unit of work coordinating event and booking repositories."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        """Enter the transactional context."""
        raise NotImplementedError

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit the transactional context, rolling back on unhandled exceptions."""
        raise NotImplementedError

    async def commit(self) -> None:
        """Commit the current transaction."""
        raise NotImplementedError

    async def rollback(self) -> None:
        """Roll back the current transaction."""
        raise NotImplementedError
