from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID


@dataclass(slots=True)
class Event:
    """Pure domain entity representing a bookable event."""

    id: UUID
    event_code: str
    name: str
    venue: str
    category: str
    date_time: datetime
    ticket_price: Decimal
    seats_available: int
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
