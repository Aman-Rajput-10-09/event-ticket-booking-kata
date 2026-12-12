from uuid import UUID

from app.application.ports.token_service import ITokenService, TokenPayload
from app.core.config import settings
from app.domain.entities.user import UserRole


class JWTTokenService(ITokenService):
    """JWT access token service backed by PyJWT."""

    def __init__(
        self,
        secret_key: str = settings.JWT_SECRET_KEY,
        algorithm: str = settings.JWT_ALGORITHM,
        expire_minutes: int = settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    ) -> None:
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._expire_minutes = expire_minutes

    def create_access_token(self, user_id: UUID, role: UserRole) -> str:
        """Create a signed JWT access token for the given user and role."""
        raise NotImplementedError

    def decode_access_token(self, token: str) -> TokenPayload:
        """Decode and validate a JWT access token, returning its payload."""
        raise NotImplementedError