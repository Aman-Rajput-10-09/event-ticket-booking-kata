from dataclasses import dataclass

from app.application.ports.password_hasher import IPasswordHasher
from app.application.ports.user_repository import IUserRepository
from app.domain.entities.user import User


@dataclass(frozen=True, slots=True)
class RegisterUserInput:
    """Input data required to register a new user."""

    email: str
    full_name: str
    password: str


class RegisterUser:
    """Use case for registering a new user account."""

    def __init__(
        self,
        user_repository: IUserRepository,
        password_hasher: IPasswordHasher,
    ) -> None:
        self._user_repository = user_repository
        self._password_hasher = password_hasher

    async def execute(self, data: RegisterUserInput) -> User:
        """Register a new user with the default 'user' role."""
        raise NotImplementedError
