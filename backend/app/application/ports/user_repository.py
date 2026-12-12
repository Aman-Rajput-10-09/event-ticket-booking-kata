from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.user import User


class IUserRepository(ABC):
    """Port defining persistence operations for User entities."""

    @abstractmethod
    async def get_by_email(self, email: str) -> User | None:
        """Return a user matching the given email, or None if not found."""

    @abstractmethod
    async def get_by_id(self, user_id: UUID) -> User | None:
        """Return a user matching the given ID, or None if not found."""

    @abstractmethod
    async def create(self, user: User) -> User:
        """Persist a new user entity and return the saved user."""
