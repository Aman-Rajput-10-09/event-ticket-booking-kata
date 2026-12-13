from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.ports.clock import IClock
from app.application.ports.event_repository import IEventRepository
from app.application.use_cases.create_event import CreateEvent
from app.application.use_cases.delete_event import DeleteEvent
from app.application.use_cases.list_upcoming_events import ListUpcomingEvents
from app.application.use_cases.search_events import SearchEvents
from app.application.use_cases.update_event import UpdateEvent
from app.infrastructure.db.session import get_db_session
from app.infrastructure.repositories.event_repository import PostgresEventRepository
from app.infrastructure.time.clock import SystemClock


def get_event_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> IEventRepository:
    """Provide the PostgreSQL event repository for the current request session."""
    return PostgresEventRepository(session)


def get_clock() -> IClock:
    """Provide the UTC system clock."""
    return SystemClock()


def get_create_event_use_case(
    event_repository: Annotated[IEventRepository, Depends(get_event_repository)],
    clock: Annotated[IClock, Depends(get_clock)],
) -> CreateEvent:
    """Provide the CreateEvent use case."""
    return CreateEvent(event_repository=event_repository, clock=clock)


def get_list_upcoming_events_use_case(
    event_repository: Annotated[IEventRepository, Depends(get_event_repository)],
    clock: Annotated[IClock, Depends(get_clock)],
) -> ListUpcomingEvents:
    """Provide the ListUpcomingEvents use case."""
    return ListUpcomingEvents(event_repository=event_repository, clock=clock)


def get_search_events_use_case(
    event_repository: Annotated[IEventRepository, Depends(get_event_repository)],
) -> SearchEvents:
    """Provide the SearchEvents use case."""
    return SearchEvents(event_repository=event_repository)


def get_update_event_use_case(
    event_repository: Annotated[IEventRepository, Depends(get_event_repository)],
    clock: Annotated[IClock, Depends(get_clock)],
) -> UpdateEvent:
    """Provide the UpdateEvent use case."""
    return UpdateEvent(event_repository=event_repository, clock=clock)


def get_delete_event_use_case(
    event_repository: Annotated[IEventRepository, Depends(get_event_repository)],
) -> DeleteEvent:
    """Provide the DeleteEvent use case."""
    return DeleteEvent(event_repository=event_repository)
