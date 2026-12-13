from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from uuid import UUID


class BookingStatus(str, Enum):
    """Lifecycle status of a ticket booking."""

    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


@dataclass(slots=True)
class Booking:
    """Pure domain entity representing a user's ticket booking for an event."""

    id: UUID
    user_id: UUID
    event_id: UUID
    tickets: int
    total_price: Decimal
    booked_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    status: BookingStatus = BookingStatus.CONFIRMED
