from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class EventPayload(BaseModel):
    """Shared request payload fields for creating or updating an event."""

    event_code: str
    name: str
    venue: str
    category: str
    date_time: datetime
    ticket_price: Decimal
    seats_available: int


class CreateEventRequest(EventPayload):
    """Request body for creating a new event."""


class UpdateEventRequest(EventPayload):
    """Request body for updating an existing event."""


class EventResponse(BaseModel):
    """Serialized event representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    event_code: str
    name: str
    venue: str
    category: str
    date_time: datetime
    ticket_price: Decimal
    seats_available: int
    created_at: datetime
