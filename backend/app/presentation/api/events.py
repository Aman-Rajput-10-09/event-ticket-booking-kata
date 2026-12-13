from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.use_cases.create_event import (
    CreateEvent,
    CreateEventInput,
)
from app.application.use_cases.delete_event import DeleteEvent
from app.application.use_cases.list_upcoming_events import ListUpcomingEvents
from app.application.use_cases.search_events import (
    SearchEvents,
    SearchEventsInput,
)
from app.application.use_cases.update_event import (
    UpdateEvent,
    UpdateEventInput,
)
from app.domain.entities.user import User
from app.infrastructure.db.session import get_db_session
from app.presentation.dependencies.auth import get_current_user, require_admin
from app.presentation.dependencies.events import (
    get_create_event_use_case,
    get_delete_event_use_case,
    get_list_upcoming_events_use_case,
    get_search_events_use_case,
    get_update_event_use_case,
)
from app.presentation.schemas.event import (
    CreateEventRequest,
    EventResponse,
    UpdateEventRequest,
)

router = APIRouter(prefix="/api/events", tags=["Events"])


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_event(
    request: CreateEventRequest,
    use_case: Annotated[CreateEvent, Depends(get_create_event_use_case)],
    _: Annotated[User, Depends(require_admin)],
) -> EventResponse:
    """Create a new event (Admin only)."""
    data = CreateEventInput(
        event_code=request.event_code,
        name=request.name,
        venue=request.venue,
        category=request.category,
        date_time=request.date_time,
        ticket_price=request.ticket_price,
        seats_available=request.seats_available,
    )

    event = await use_case.execute(data)

    return EventResponse.model_validate(event)


@router.get(
    "",
    response_model=list[EventResponse],
    status_code=status.HTTP_200_OK,
)
async def list_upcoming_events(
    use_case: Annotated[ListUpcomingEvents, Depends(get_list_upcoming_events_use_case)],
    _: Annotated[User, Depends(get_current_user)],
) -> list[EventResponse]:
    """List all upcoming events (Authenticated users)."""
    events = await use_case.execute()

    return [
        EventResponse.model_validate(event)
        for event in events
    ]


@router.get(
    "/search",
    response_model=list[EventResponse],
    status_code=status.HTTP_200_OK,
)
async def search_events(
    use_case: Annotated[SearchEvents, Depends(get_search_events_use_case)],
    _: Annotated[User, Depends(get_current_user)],
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
) -> list[EventResponse]:
    """Search events by metadata, date range, or price range."""
    filters = SearchEventsInput(
        name=name,
        venue=venue,
        category=category,
        date_from=date_from,
        date_to=date_to,
        min_price=min_price,
        max_price=max_price,
    )

    events = await use_case.execute(filters)

    return [
        EventResponse.model_validate(event)
        for event in events
    ]


@router.put(
    "/{event_id}",
    response_model=EventResponse,
    status_code=status.HTTP_200_OK,
)
async def update_event(
    event_id: UUID,
    request: UpdateEventRequest,
    use_case: Annotated[UpdateEvent, Depends(get_update_event_use_case)],
    _: Annotated[User, Depends(require_admin)],
) -> EventResponse:
    """Update an existing event (Admin only)."""
    data = UpdateEventInput(
        event_id=event_id,
        event_code=request.event_code,
        name=request.name,
        venue=request.venue,
        category=request.category,
        date_time=request.date_time,
        ticket_price=request.ticket_price,
        seats_available=request.seats_available,
    )

    event = await use_case.execute(data)

    return EventResponse.model_validate(event)


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_event(
    event_id: UUID,
    use_case: Annotated[DeleteEvent, Depends(get_delete_event_use_case)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    _: Annotated[User, Depends(require_admin)],
) -> None:
    """Delete an existing event (Admin only)."""
    try:
        await use_case.execute(event_id)
    except IntegrityError as exc:
        await session.rollback()
        orig = exc.orig
        constraint_name = getattr(orig, "constraint_name", None) or getattr(
            getattr(orig, "__cause__", None),
            "constraint_name",
            None,
        )
        if (
            constraint_name == "bookings_event_id_fkey"
            or "bookings_event_id_fkey" in str(orig)
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete event with existing bookings.",
            ) from exc
        raise