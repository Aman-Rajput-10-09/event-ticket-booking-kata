from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest

from app.application.ports.clock import IClock
from app.application.ports.event_repository import IEventRepository
from app.application.use_cases.create_event import CreateEvent, CreateEventInput
from app.application.use_cases.delete_event import DeleteEvent
from app.application.use_cases.list_upcoming_events import ListUpcomingEvents
from app.application.use_cases.search_events import SearchEvents, SearchEventsInput
from app.application.use_cases.update_event import UpdateEvent, UpdateEventInput
from app.domain.entities.event import Event
from app.domain.exceptions.event import (
    DuplicateEventCodeError,
    EventNotFoundError,
    InvalidEventDataError,
)

FIXED_NOW = datetime(2026, 12, 13, 12, 0, 0, tzinfo=timezone.utc)


@pytest.fixture
def fake_clock() -> MagicMock:
    """Deterministic IClock returning FIXED_NOW."""
    clock = MagicMock(spec=IClock)
    clock.now.return_value = FIXED_NOW
    return clock


@pytest.fixture
def sample_event() -> Event:
    """Deterministic upcoming Event entity."""
    return Event(
        id=uuid4(),
        event_code="CONF-2026",
        name="Python Summit",
        venue="Convention Center",
        category="conference",
        date_time=FIXED_NOW + timedelta(days=7),
        ticket_price=Decimal("49.99"),
        seats_available=100,
    )


@pytest.fixture
def mock_event_repository() -> AsyncMock:
    """Mocked IEventRepository port with sensible defaults."""
    repo = AsyncMock(spec=IEventRepository)
    repo.get_by_code.return_value = None
    repo.get_by_id.return_value = None
    repo.create.side_effect = lambda event: event
    repo.update.side_effect = lambda event: event
    repo.list_upcoming.return_value = []
    repo.search.return_value = []
    return repo


# --- CreateEvent ---


async def test_create_event_persists_valid_event(
    mock_event_repository: AsyncMock,
    fake_clock: MagicMock,
) -> None:
    use_case = CreateEvent(event_repository=mock_event_repository, clock=fake_clock)
    payload = CreateEventInput(
        event_code="  conf-2026 ",
        name="  Python Summit ",
        venue=" Convention Center ",
        category=" conference ",
        date_time=FIXED_NOW + timedelta(days=5),
        ticket_price=Decimal("49.99"),
        seats_available=100,
    )

    created = await use_case.execute(payload)

    assert isinstance(created.id, UUID)
    assert created.event_code == "CONF-2026"
    assert created.name == "Python Summit"
    assert created.venue == "Convention Center"
    assert created.category == "conference"
    assert created.ticket_price == Decimal("49.99")
    assert created.seats_available == 100
    mock_event_repository.get_by_code.assert_awaited_once_with("CONF-2026")
    mock_event_repository.create.assert_awaited_once_with(created)


async def test_create_event_allows_zero_price_and_zero_seats(
    mock_event_repository: AsyncMock,
    fake_clock: MagicMock,
) -> None:
    use_case = CreateEvent(event_repository=mock_event_repository, clock=fake_clock)
    payload = CreateEventInput(
        event_code="FREE-001",
        name="Community Meetup",
        venue="Town Hall",
        category="conference",
        date_time=FIXED_NOW + timedelta(days=1),
        ticket_price=Decimal("0.00"),
        seats_available=0,
    )

    created = await use_case.execute(payload)

    assert created.ticket_price == Decimal("0.00")
    assert created.seats_available == 0


async def test_create_event_rejects_duplicate_event_code(
    mock_event_repository: AsyncMock,
    fake_clock: MagicMock,
    sample_event: Event,
) -> None:
    mock_event_repository.get_by_code.return_value = sample_event
    use_case = CreateEvent(event_repository=mock_event_repository, clock=fake_clock)
    payload = CreateEventInput(
        event_code="conf-2026",
        name="Another Event",
        venue="Hall B",
        category="concert",
        date_time=FIXED_NOW + timedelta(days=3),
        ticket_price=Decimal("20.00"),
        seats_available=50,
    )

    with pytest.raises(DuplicateEventCodeError):
        await use_case.execute(payload)

    mock_event_repository.create.assert_not_awaited()


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"ticket_price": Decimal("-0.01")}, id="negative_price"),
        pytest.param({"seats_available": -1}, id="negative_seats"),
        pytest.param({"date_time": FIXED_NOW}, id="present_timestamp"),
        pytest.param({"date_time": FIXED_NOW - timedelta(minutes=1)}, id="past_timestamp"),
    ],
)
async def test_create_event_rejects_invalid_data(
    mock_event_repository: AsyncMock,
    fake_clock: MagicMock,
    overrides: dict[str, object],
) -> None:
    use_case = CreateEvent(event_repository=mock_event_repository, clock=fake_clock)
    data = {
        "event_code": "EVT-100",
        "name": "Valid Name",
        "venue": "Valid Venue",
        "category": "concert",
        "date_time": FIXED_NOW + timedelta(days=2),
        "ticket_price": Decimal("10.00"),
        "seats_available": 10,
        **overrides,
    }

    with pytest.raises(InvalidEventDataError):
        await use_case.execute(CreateEventInput(**data))  # type: ignore[arg-type]

    mock_event_repository.create.assert_not_awaited()


# --- ListUpcomingEvents ---


async def test_list_upcoming_events_uses_clock_and_includes_sold_out(
    mock_event_repository: AsyncMock,
    fake_clock: MagicMock,
    sample_event: Event,
) -> None:
    sold_out_upcoming = Event(
        id=uuid4(),
        event_code="SOLD-001",
        name="Sold Out Show",
        venue="Arena",
        category="concert",
        date_time=FIXED_NOW + timedelta(days=2),
        ticket_price=Decimal("99.00"),
        seats_available=0,
    )
    mock_event_repository.list_upcoming.return_value = [sample_event, sold_out_upcoming]
    use_case = ListUpcomingEvents(event_repository=mock_event_repository, clock=fake_clock)

    events = await use_case.execute()

    assert events == [sample_event, sold_out_upcoming]
    mock_event_repository.list_upcoming.assert_awaited_once_with(FIXED_NOW)


# --- SearchEvents ---


async def test_search_events_forwards_filters_to_repository(
    mock_event_repository: AsyncMock,
    sample_event: Event,
) -> None:
    mock_event_repository.search.return_value = [sample_event]
    use_case = SearchEvents(event_repository=mock_event_repository)
    filters = SearchEventsInput(
        name="Python",
        venue="Convention",
        category="conference",
        date_from=FIXED_NOW,
        date_to=FIXED_NOW + timedelta(days=30),
        min_price=Decimal("10.00"),
        max_price=Decimal("100.00"),
    )

    results = await use_case.execute(filters)

    assert results == [sample_event]
    mock_event_repository.search.assert_awaited_once_with(
        name="Python",
        venue="Convention",
        category="conference",
        date_from=FIXED_NOW,
        date_to=FIXED_NOW + timedelta(days=30),
        min_price=Decimal("10.00"),
        max_price=Decimal("100.00"),
    )


@pytest.mark.parametrize(
    "filters",
    [
        pytest.param(
            SearchEventsInput(min_price=Decimal("50.00"), max_price=Decimal("10.00")),
            id="min_price_gt_max_price",
        ),
        pytest.param(
            SearchEventsInput(min_price=Decimal("-1.00")),
            id="negative_min_price",
        ),
        pytest.param(
            SearchEventsInput(max_price=Decimal("-5.00")),
            id="negative_max_price",
        ),
        pytest.param(
            SearchEventsInput(
                date_from=FIXED_NOW + timedelta(days=5),
                date_to=FIXED_NOW + timedelta(days=1),
            ),
            id="date_from_gt_date_to",
        ),
    ],
)
async def test_search_events_rejects_invalid_ranges(
    mock_event_repository: AsyncMock,
    filters: SearchEventsInput,
) -> None:
    use_case = SearchEvents(event_repository=mock_event_repository)

    with pytest.raises(InvalidEventDataError):
        await use_case.execute(filters)

    mock_event_repository.search.assert_not_awaited()


# --- UpdateEvent ---


async def test_update_event_allows_keeping_own_event_code(
    mock_event_repository: AsyncMock,
    fake_clock: MagicMock,
    sample_event: Event,
) -> None:
    mock_event_repository.get_by_id.return_value = sample_event
    mock_event_repository.get_by_code.return_value = sample_event
    use_case = UpdateEvent(event_repository=mock_event_repository, clock=fake_clock)
    payload = UpdateEventInput(
        event_id=sample_event.id,
        event_code=sample_event.event_code,
        name="Python Summit Updated",
        venue="Main Hall",
        category="conference",
        date_time=FIXED_NOW + timedelta(days=14),
        ticket_price=Decimal("59.99"),
        seats_available=120,
    )

    updated = await use_case.execute(payload)

    assert updated.id == sample_event.id
    assert updated.name == "Python Summit Updated"
    assert updated.ticket_price == Decimal("59.99")
    mock_event_repository.update.assert_awaited_once()


async def test_update_event_raises_not_found_when_missing(
    mock_event_repository: AsyncMock,
    fake_clock: MagicMock,
) -> None:
    mock_event_repository.get_by_id.return_value = None
    use_case = UpdateEvent(event_repository=mock_event_repository, clock=fake_clock)
    payload = UpdateEventInput(
        event_id=uuid4(),
        event_code="MISS-001",
        name="Missing Event",
        venue="Nowhere",
        category="sports",
        date_time=FIXED_NOW + timedelta(days=3),
        ticket_price=Decimal("25.00"),
        seats_available=10,
    )

    with pytest.raises(EventNotFoundError):
        await use_case.execute(payload)

    mock_event_repository.update.assert_not_awaited()


async def test_update_event_rejects_colliding_event_code_from_another_event(
    mock_event_repository: AsyncMock,
    fake_clock: MagicMock,
    sample_event: Event,
) -> None:
    other_event = Event(
        id=uuid4(),
        event_code="TAKEN-001",
        name="Other Event",
        venue="Other Venue",
        category="theatre",
        date_time=FIXED_NOW + timedelta(days=10),
        ticket_price=Decimal("30.00"),
        seats_available=50,
    )
    mock_event_repository.get_by_id.return_value = sample_event
    mock_event_repository.get_by_code.return_value = other_event
    use_case = UpdateEvent(event_repository=mock_event_repository, clock=fake_clock)
    payload = UpdateEventInput(
        event_id=sample_event.id,
        event_code="taken-001",
        name=sample_event.name,
        venue=sample_event.venue,
        category=sample_event.category,
        date_time=sample_event.date_time,
        ticket_price=sample_event.ticket_price,
        seats_available=sample_event.seats_available,
    )

    with pytest.raises(DuplicateEventCodeError):
        await use_case.execute(payload)

    mock_event_repository.update.assert_not_awaited()


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"ticket_price": Decimal("-1.00")}, id="negative_price"),
        pytest.param({"seats_available": -5}, id="negative_seats"),
        pytest.param({"date_time": FIXED_NOW - timedelta(hours=1)}, id="past_timestamp"),
    ],
)
async def test_update_event_rejects_invalid_data(
    mock_event_repository: AsyncMock,
    fake_clock: MagicMock,
    sample_event: Event,
    overrides: dict[str, object],
) -> None:
    mock_event_repository.get_by_id.return_value = sample_event
    use_case = UpdateEvent(event_repository=mock_event_repository, clock=fake_clock)
    data = {
        "event_id": sample_event.id,
        "event_code": sample_event.event_code,
        "name": sample_event.name,
        "venue": sample_event.venue,
        "category": sample_event.category,
        "date_time": sample_event.date_time,
        "ticket_price": sample_event.ticket_price,
        "seats_available": sample_event.seats_available,
        **overrides,
    }

    with pytest.raises(InvalidEventDataError):
        await use_case.execute(UpdateEventInput(**data))  # type: ignore[arg-type]

    mock_event_repository.update.assert_not_awaited()


# --- DeleteEvent ---


async def test_delete_event_deletes_existing_event(
    mock_event_repository: AsyncMock,
    sample_event: Event,
) -> None:
    mock_event_repository.get_by_id.return_value = sample_event
    use_case = DeleteEvent(event_repository=mock_event_repository)

    await use_case.execute(sample_event.id)

    mock_event_repository.get_by_id.assert_awaited_once_with(sample_event.id)
    mock_event_repository.delete.assert_awaited_once_with(sample_event.id)


async def test_delete_event_raises_not_found_when_missing(
    mock_event_repository: AsyncMock,
) -> None:
    mock_event_repository.get_by_id.return_value = None
    use_case = DeleteEvent(event_repository=mock_event_repository)
    missing_id = uuid4()

    with pytest.raises(EventNotFoundError):
        await use_case.execute(missing_id)

    mock_event_repository.delete.assert_not_awaited()
