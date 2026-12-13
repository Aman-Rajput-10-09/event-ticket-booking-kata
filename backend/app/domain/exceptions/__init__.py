from app.domain.exceptions.auth import (
    DomainError,
    DuplicateEmailError,
    InvalidCredentialsError,
)
from app.domain.exceptions.booking import (
    BookingAlreadyCancelledError,
    BookingNotFoundError,
    InsufficientSeatsError,
    InvalidTicketCountError,
    PastEventBookingError,
    PastEventCancellationError,
    UnauthorizedCancellationError,
)
from app.domain.exceptions.event import (
    DuplicateEventCodeError,
    EventNotFoundError,
    InvalidEventDataError,
)

__all__ = [
    "BookingAlreadyCancelledError",
    "BookingNotFoundError",
    "DomainError",
    "DuplicateEmailError",
    "DuplicateEventCodeError",
    "EventNotFoundError",
    "InsufficientSeatsError",
    "InvalidCredentialsError",
    "InvalidEventDataError",
    "InvalidTicketCountError",
    "PastEventBookingError",
    "PastEventCancellationError",
    "UnauthorizedCancellationError",
]
