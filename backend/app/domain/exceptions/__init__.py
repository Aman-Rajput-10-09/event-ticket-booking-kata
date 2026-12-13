from app.domain.exceptions.auth import (
    DomainError,
    DuplicateEmailError,
    InvalidCredentialsError,
)
from app.domain.exceptions.event import (
    DuplicateEventCodeError,
    EventNotFoundError,
    InvalidEventDataError,
)

__all__ = [
    "DomainError",
    "DuplicateEmailError",
    "DuplicateEventCodeError",
    "EventNotFoundError",
    "InvalidCredentialsError",
    "InvalidEventDataError",
]
