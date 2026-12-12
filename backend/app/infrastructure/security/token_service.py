from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from jwt import InvalidTokenError

from app.application.ports.token_service import ITokenService, TokenPayload
from app.core.config import settings
from app.domain.entities.user import UserRole
from app.domain.exceptions.auth import InvalidCredentialsError


class JWTTokenService(ITokenService):
    """JWT implementation of the token service port."""

    def __init__(
        self,
        secret_key: str = settings.JWT_SECRET_KEY,
        algorithm: str = settings.JWT_ALGORITHM,
        expire_minutes: int = settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    ) -> None:
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._expire_minutes = expire_minutes

    def create_access_token(
        self,
        user_id: UUID,
        role: UserRole,
    ) -> str:
        now = datetime.now(timezone.utc)

        payload = {
            "sub": str(user_id),
            "role": role.value,
            "iat": now,
            "exp": now + timedelta(minutes=self._expire_minutes),
        }

        return jwt.encode(
            payload,
            self._secret_key,
            algorithm=self._algorithm,
        )

    def decode_access_token(self, token: str) -> TokenPayload:
        try:
            payload = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self._algorithm],
                options={"require": ["sub", "role", "iat", "exp"]},
            )

            return TokenPayload(
                user_id=UUID(payload["sub"]),
                role=UserRole(payload["role"]),
            )

        except (InvalidTokenError, KeyError, ValueError, TypeError) as exc:
            raise InvalidCredentialsError() from exc