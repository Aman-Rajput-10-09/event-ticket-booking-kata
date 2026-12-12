from dataclasses import dataclass, field

from app.application.ports.password_hasher import IPasswordHasher
from app.application.ports.token_service import ITokenService
from app.application.ports.user_repository import IUserRepository
from app.domain.exceptions.auth import InvalidCredentialsError


@dataclass(frozen=True, slots=True)
class LoginUserInput:
    """Input credentials required to authenticate a user."""

    email: str
    password: str = field(repr = False)


@dataclass(frozen=True, slots=True)
class LoginUserOutput:
    """Output returned upon successful authentication."""

    access_token: str
    token_type: str = "bearer"


class LoginUser:
    """Use case for authenticating a user and issuing an access token."""

    def __init__(
        self,
        user_repository: IUserRepository,
        password_hasher: IPasswordHasher,
        token_service: ITokenService,
    ) -> None:
        self._user_repository = user_repository
        self._password_hasher = password_hasher
        self._token_service = token_service

    async def execute(self, data: LoginUserInput) -> LoginUserOutput:
        """Authenticate credentials and return a signed access token."""
        
        email = data.email.strip().lower()

        user = await self._user_repository.get_by_email(email)

        if user is None:
            raise InvalidCredentialsError()
        
        is_password_valid = self._password_hasher.verify(data.password, user.hashed_password)

        if not is_password_valid:
            raise InvalidCredentialsError()
        
        access_token = self._token_service.create_access_token(
            user.id,
            user.role
        )

        return LoginUserOutput(
            access_token=access_token
        )