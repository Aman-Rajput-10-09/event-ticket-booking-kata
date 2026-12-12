from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID

from app.domain.entities.user import UserRole


@dataclass(frozen=True, slots=True)
class TokenPayload:
    """Decoded claims extracted from an access token."""

    user_id: UUID
    role: UserRole


class ITokenService(ABC):
    """Port defining JWT creation and decoding operations."""

    @abstractmethod
    def create_access_token(self, user_id: UUID, role: UserRole) -> str:
        """Create a signed access token for the given user and role."""

    @abstractmethod
    def decode_access_token(self, token: str) -> TokenPayload:
        """Decode and validate an access token, returning its payload."""
