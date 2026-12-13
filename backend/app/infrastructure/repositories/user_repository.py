from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.application.ports.user_repository import IUserRepository
from app.domain.entities.user import User
from app.infrastructure.db.models.user import UserModel


class PostgresUserRepository(IUserRepository):
    """PostgreSQL-backed repository for User entities."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_email(self, email: str) -> User | None:
        """Return a user matching the given email, or None if not found."""
        raise NotImplementedError

    async def get_by_id(self, user_id: UUID) -> User | None:
        """Return a user matching the given ID, or None if not found."""
        raise NotImplementedError

    async def create(self, user: User) -> User:
        """Persist a new user entity and return the saved user."""
        raise NotImplementedError