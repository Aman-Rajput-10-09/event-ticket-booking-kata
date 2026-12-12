from dataclasses import dataclass

from app.application.ports.password_hasher import IPasswordHasher
from app.application.ports.token_service import ITokenService
from app.application.ports.user_repository import IUserRepository


@dataclass(frozen=True, slots=True)
class LoginUserInput:
    """Input credentials required to authenticate a user."""

    email: str
    password: str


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
        raise NotImplementedError
