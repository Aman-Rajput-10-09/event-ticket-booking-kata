from datetime import datetime
from decimal import Decimal

from app.domain.exceptions.event import InvalidEventDataError


def normalize_and_validate_event_fields(
    *,
    event_code: str,
    name: str,
    venue: str,
    category: str,
    date_time: datetime,
    ticket_price: Decimal,
    seats_available: int,
    now: datetime,
) -> tuple[str, str, str, str]:
    """Normalize text fields and validate event business rules."""
    normalized_code = event_code.strip().upper()
    normalized_name = name.strip()
    normalized_venue = venue.strip()
    normalized_category = category.strip()

    if not normalized_code:
        raise InvalidEventDataError("Event code cannot be empty.")
    if not normalized_name:
        raise InvalidEventDataError("Event name cannot be empty.")
    if not normalized_venue:
        raise InvalidEventDataError("Event venue cannot be empty.")
    if not normalized_category:
        raise InvalidEventDataError("Event category cannot be empty.")
    if ticket_price < 0:
        raise InvalidEventDataError("Ticket price cannot be negative.")
    if seats_available < 0:
        raise InvalidEventDataError("Available seats cannot be negative.")
    if date_time.utcoffset() is None:
        raise InvalidEventDataError("Event date must include a timezone.")
    if date_time <= now:
        raise InvalidEventDataError("Event date must be in the future.")

    return normalized_code, normalized_name, normalized_venue, normalized_category
