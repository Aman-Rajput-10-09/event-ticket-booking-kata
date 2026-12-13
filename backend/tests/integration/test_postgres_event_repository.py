from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.ports.event_repository import IEventRepository
from app.domain.entities.event import Event
from app.domain.exceptions.event import DuplicateEventCodeError

FIXED_NOW = datetime(2030, 1, 15, 12, 0, tzinfo=timezone.utc)


def _make_event(
    *,
    event_code: str = "CONF-2030",
    name: str = "Python Summit",
    venue: str = "Convention Center",
    category: str = "conference",
    date_time: datetime = datetime(2030, 6, 15, 18, 0, tzinfo=timezone.utc),
    ticket_price: Decimal = Decimal("49.99"),
    seats_available: int = 100,
) -> Event:
    return Event(
        id=uuid4(),
        event_code=event_code,
        name=name,
        venue=venue,
        category=category,
        date_time=date_time,
        ticket_price=ticket_price,
        seats_available=seats_available,
        created_at=FIXED_NOW,
    )


@pytest.fixture
def event_repository(db_session: AsyncSession) -> IEventRepository:
    """Provide a PostgresEventRepository wired to the isolated test database."""
    # Imported inside fixture so missing adapter does not break pytest collection at RED.
    from app.infrastructure.repositories.event_repository import PostgresEventRepository

    return PostgresEventRepository(session=db_session)


def test_postgres_event_repository_implements_port(
    event_repository: IEventRepository,
) -> None:
    assert isinstance(event_repository, IEventRepository)


async def test_create_and_get_by_id_round_trips_decimal_and_timezone(
    event_repository: IEventRepository,
) -> None:
    event = _make_event(
        ticket_price=Decimal("49.99"),
        date_time=datetime(2030, 6, 15, 18, 30, tzinfo=timezone.utc),
    )

    created = await event_repository.create(event)
    fetched = await event_repository.get_by_id(event.id)

    assert isinstance(created, Event)
    assert created == event
    assert isinstance(fetched, Event)
    assert fetched == event
    assert fetched.ticket_price == Decimal("49.99")
    assert fetched.date_time.tzinfo is not None
    assert fetched.date_time == event.date_time


async def test_get_by_code_and_missing_lookups(
    event_repository: IEventRepository,
) -> None:
    event = _make_event(event_code="CODE-001")
    await event_repository.create(event)

    fetched = await event_repository.get_by_code("CODE-001")

    assert fetched == event
    assert await event_repository.get_by_code("MISSING-999") is None
    assert await event_repository.get_by_id(uuid4()) is None


async def test_create_commits_event_to_database(
    event_repository: IEventRepository,
    db_session: AsyncSession,
) -> None:
    from app.infrastructure.repositories.event_repository import PostgresEventRepository

    event = _make_event(event_code="PERSIST-001")
    await event_repository.create(event)

    async with AsyncSession(bind=db_session.bind) as another_session:
        another_repo = PostgresEventRepository(another_session)
        fetched = await another_repo.get_by_id(event.id)

    assert fetched == event


async def test_create_duplicate_event_code_raises_and_preserves_session(
    event_repository: IEventRepository,
) -> None:
    first = _make_event(event_code="DUP-001")
    second = _make_event(event_code="DUP-001", name="Other Event")

    await event_repository.create(first)

    with pytest.raises(DuplicateEventCodeError):
        await event_repository.create(second)

    assert await event_repository.get_by_id(first.id) == first
    assert await event_repository.get_by_id(second.id) is None


async def test_update_persists_changes_and_rejects_duplicate_code(
    event_repository: IEventRepository,
) -> None:
    first = _make_event(event_code="UPD-001", name="Original Name")
    second = _make_event(event_code="UPD-002", name="Second Event")
    await event_repository.create(first)
    await event_repository.create(second)

    updated = Event(
        id=first.id,
        event_code="UPD-001",
        name="Updated Name",
        venue="New Venue",
        category="workshop",
        date_time=datetime(2030, 8, 1, 19, 0, tzinfo=timezone.utc),
        ticket_price=Decimal("75.50"),
        seats_available=25,
        created_at=first.created_at,
    )
    saved = await event_repository.update(updated)
    assert saved == updated
    assert await event_repository.get_by_id(first.id) == updated

    colliding = Event(
        id=first.id,
        event_code="UPD-002",
        name="Should Fail",
        venue=updated.venue,
        category=updated.category,
        date_time=updated.date_time,
        ticket_price=updated.ticket_price,
        seats_available=updated.seats_available,
        created_at=updated.created_at,
    )
    with pytest.raises(DuplicateEventCodeError):
        await event_repository.update(colliding)

    assert await event_repository.get_by_id(first.id) == updated
    assert await event_repository.get_by_id(second.id) == second


async def test_delete_removes_event(
    event_repository: IEventRepository,
) -> None:
    event = _make_event(event_code="DEL-001")
    await event_repository.create(event)

    await event_repository.delete(event.id)

    assert await event_repository.get_by_id(event.id) is None


async def test_list_upcoming_excludes_at_or_before_cutoff_and_includes_sold_out(
    event_repository: IEventRepository,
) -> None:
    past = _make_event(
        event_code="PAST-001",
        date_time=FIXED_NOW - timedelta(hours=1),
    )
    at_cutoff = _make_event(
        event_code="NOW-001",
        date_time=FIXED_NOW,
    )
    future_open = _make_event(
        event_code="FUT-001",
        date_time=FIXED_NOW + timedelta(days=1),
        seats_available=50,
    )
    future_sold_out = _make_event(
        event_code="FUT-002",
        date_time=FIXED_NOW + timedelta(days=2),
        seats_available=0,
    )

    for ev in (past, at_cutoff, future_open, future_sold_out):
        await event_repository.create(ev)

    upcoming = await event_repository.list_upcoming(FIXED_NOW)

    assert {ev.id for ev in upcoming} == {future_open.id, future_sold_out.id}


async def test_search_single_and_combined_filters(
    event_repository: IEventRepository,
) -> None:
    event_a = _make_event(
        event_code="SRCH-A",
        name="Tech Conf",
        venue="Hall A",
        category="conference",
        date_time=datetime(2030, 5, 10, 10, 0, tzinfo=timezone.utc),
        ticket_price=Decimal("50.00"),
    )
    event_b = _make_event(
        event_code="SRCH-B",
        name="Tech Expo",
        venue="Hall B",
        category="conference",
        date_time=datetime(2030, 6, 10, 10, 0, tzinfo=timezone.utc),
        ticket_price=Decimal("120.00"),
    )
    event_c = _make_event(
        event_code="SRCH-C",
        name="Jazz Night",
        venue="Hall A",
        category="concert",
        date_time=datetime(2030, 7, 10, 20, 0, tzinfo=timezone.utc),
        ticket_price=Decimal("50.00"),
    )

    for ev in (event_a, event_b, event_c):
        await event_repository.create(ev)

    assert [e.id for e in await event_repository.search(name="Jazz Night")] == [event_c.id]
    assert {e.id for e in await event_repository.search(venue="Hall A")} == {
        event_a.id,
        event_c.id,
    }
    assert {e.id for e in await event_repository.search(category="conference")} == {
        event_a.id,
        event_b.id,
    }
    assert {
        e.id
        for e in await event_repository.search(
            date_from=datetime(2030, 6, 1, 0, 0, tzinfo=timezone.utc),
            date_to=datetime(2030, 7, 31, 23, 59, tzinfo=timezone.utc),
        )
    } == {event_b.id, event_c.id}
    assert {
        e.id
        for e in await event_repository.search(
            min_price=Decimal("40.00"),
            max_price=Decimal("60.00"),
        )
    } == {event_a.id, event_c.id}

    # Combined filters must narrow down to only event_a.
    combined = await event_repository.search(
        venue="Hall A",
        category="conference",
        max_price=Decimal("80.00"),
    )
    assert [e.id for e in combined] == [event_a.id]
    assert await event_repository.search(category="nonexistent") == []
