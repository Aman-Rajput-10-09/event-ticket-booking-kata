from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from app.domain.entities.booking import BookingStatus


class BookTicketsRequest(BaseModel):
    """Request body for booking tickets for an event."""

    tickets: StrictInt = Field(ge=1)


class AddSeatsRequest(BaseModel):
    """Request body for adding seats to an event."""

    seats: StrictInt = Field(ge=1)


class BookingResponse(BaseModel):
    """Serialized booking representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    event_id: UUID
    tickets: int
    total_price: Decimal
    booked_at: datetime
    status: BookingStatus
