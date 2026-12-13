from abc import ABC, abstractmethod
from datetime import datetime


class IClock(ABC):
    """Port abstracting current UTC time for deterministic testing."""

    @abstractmethod
    def now(self) -> datetime:
        """Return the current timezone-aware UTC datetime."""
