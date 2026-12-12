from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID


class UserRole(StrEnum):
    """Supported authorization roles for platform users."""

    USER = "user"
    ADMIN = "admin"


@dataclass(slots=True)
class User:
    """Pure domain entity representing a registered user."""

    id: UUID
    email: str
    full_name: str
    hashed_password: str = field(repr = False)
    role: UserRole = UserRole.USER
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
