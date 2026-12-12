from abc import ABC, abstractmethod


class IPasswordHasher(ABC):
    """Port defining password hashing and verification operations."""

    @abstractmethod
    def hash(self, plain_password: str) -> str:
        """Hash a plain-text password into a secure digest."""

    @abstractmethod
    def verify(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a plain-text password against a stored digest."""
