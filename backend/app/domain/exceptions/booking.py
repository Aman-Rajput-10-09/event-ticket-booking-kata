from app.domain.exceptions.auth import DomainError


class InsufficientSeatsError(DomainError):
    """Raised when requested tickets exceed available event seats."""

    def __init__(self, message: str = "Not enough seats available for this event.") -> None:
        super().__init__(message)


class PastEventBookingError(DomainError):
    """Raised when attempting to book tickets for an event that has already started."""

    def __init__(self, message: str = "Cannot book tickets for a past event.") -> None:
        super().__init__(message)


class InvalidTicketCountError(DomainError):
    """Raised when a ticket or seat count is not a positive whole number."""

    def __init__(self, message: str = "Ticket count must be a positive integer.") -> None:
        super().__init__(message)


class BookingNotFoundError(DomainError):
    """Raised when a booking cannot be found for the given identifier."""

    def __init__(self, message: str = "Booking not found.") -> None:
        super().__init__(message)


class UnauthorizedCancellationError(DomainError):
    """Raised when a user attempts to cancel a booking they do not own."""

    def __init__(self, message: str = "You are not authorized to cancel this booking.") -> None:
        super().__init__(message)


class BookingAlreadyCancelledError(DomainError):
    """Raised when attempting to cancel a booking that is already cancelled."""

    def __init__(self, message: str = "Booking is already cancelled.") -> None:
        super().__init__(message)


class PastEventCancellationError(DomainError):
    """Raised when attempting to cancel a booking after the event has started."""

    def __init__(self, message: str = "Cannot cancel a booking for an event that has already started.") -> None:
        super().__init__(message)
