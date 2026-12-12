from dataclasses import dataclass, field
from uuid import uuid4

from app.application.ports.password_hasher import IPasswordHasher
from app.application.ports.user_repository import IUserRepository
from app.domain.exceptions.auth import DuplicateEmailError
from app.domain.entities.user import User, UserRole


@dataclass(frozen=True, slots=True)
class RegisterUserInput:
    """Input data required to register a new user."""

    email: str
    full_name: str
    password: str = field(repr=False)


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

        email = data.email.strip().lower()
        full_name = data.full_name.strip()

        existing_user = await self._user_repository.get_by_email(email)

        if existing_user is not None:
            raise DuplicateEmailError()

        hashed_password = self._password_hasher.hash(data.password)

        user = User(
            id=uuid4(),
            email=email,
            full_name=full_name,
            hashed_password=hashed_password,
            role=UserRole.USER,
        )

        created_user = await self._user_repository.create(user)

        return created_user