from app.domain.exceptions.auth import DomainError


class DuplicateEventCodeError(DomainError):
    """Raised when creating or updating an event with an existing event code."""

    def __init__(self, message: str = "An event with this event code already exists.") -> None:
        super().__init__(message)


class EventNotFoundError(DomainError):
    """Raised when the requested event does not exist."""

    def __init__(self, message: str = "Event not found.") -> None:
        super().__init__(message)


class InvalidEventDataError(DomainError):
    """Raised when event fields or search filter ranges violate business rules."""

    def __init__(self, message: str = "Invalid event data.") -> None:
        super().__init__(message)
