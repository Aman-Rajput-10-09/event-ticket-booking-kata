from datetime import datetime, timezone

from app.application.ports.clock import IClock


class SystemClock(IClock):
    """Production clock returning the current UTC datetime."""

    def now(self) -> datetime:
        """Return the current timezone-aware UTC datetime."""
        return datetime.now(timezone.utc)
