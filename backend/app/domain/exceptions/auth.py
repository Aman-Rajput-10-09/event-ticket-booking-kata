class DomainError(Exception):
    """Base class for domain-level business rule violations."""


class DuplicateEmailError(DomainError):
    """Raised when attempting to register with an email that already exists."""

    def __init__(self, message: str = "A user with this email already exists.") -> None:
        super().__init__(message)


class InvalidCredentialsError(DomainError):
    """Raised when login fails due to unknown email or incorrect password."""

    def __init__(self, message: str = "Invalid email or password.") -> None:
        super().__init__(message)
