from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.application.ports.booking_repository import IBookingRepository
from app.application.ports.clock import IClock
from app.application.ports.event_repository import IEventRepository
from app.application.ports.unit_of_work import IUnitOfWork
from app.application.use_cases.add_seats import AddSeats, AddSeatsInput
from app.application.use_cases.book_tickets import BookTickets, BookTicketsInput
from app.application.use_cases.cancel_booking import CancelBooking, CancelBookingInput
from app.application.use_cases.get_my_bookings import GetMyBookings
from app.domain.entities.booking import Booking, BookingStatus
from app.domain.entities.event import Event
from app.domain.exceptions.booking import (
    BookingAlreadyCancelledError,
    BookingNotFoundError,
    InsufficientSeatsError,
    InvalidTicketCountError,
    PastEventBookingError,
    PastEventCancellationError,
    UnauthorizedCancellationError,
)
from app.domain.exceptions.event import EventNotFoundError

FIXED_NOW = datetime(2030, 1, 15, 12, 0, tzinfo=timezone.utc)
USER_ID = uuid4()
OTHER_USER_ID = uuid4()


@pytest.fixture
def fake_clock() -> MagicMock:
    clock = MagicMock(spec=IClock)
    clock.now.return_value = FIXED_NOW
    return clock


@pytest.fixture
def mock_event_repo() -> AsyncMock:
    return AsyncMock(spec=IEventRepository)


@pytest.fixture
def mock_booking_repo() -> AsyncMock:
    return AsyncMock(spec=IBookingRepository)


@pytest.fixture
def mock_uow(
    mock_event_repo: AsyncMock,
    mock_booking_repo: AsyncMock,
) -> MagicMock:
    uow = MagicMock(spec=IUnitOfWork)
    uow.events = mock_event_repo
    uow.bookings = mock_booking_repo
    uow.__aenter__ = AsyncMock(return_value=uow)
    uow.__aexit__ = AsyncMock(return_value=None)
    uow.commit = AsyncMock()
    uow.rollback = AsyncMock()
    return uow


@pytest.fixture
def sample_event() -> Event:
    return Event(
        id=uuid4(),
        event_code="CONF-2030",
        name="Python Summit",
        venue="Convention Center",
        category="conference",
        date_time=FIXED_NOW + timedelta(days=5),
        ticket_price=Decimal("49.99"),
        seats_available=10,
        created_at=FIXED_NOW - timedelta(days=1),
    )


@pytest.fixture
def sample_booking(sample_event: Event) -> Booking:
    return Booking(
        id=uuid4(),
        user_id=USER_ID,
        event_id=sample_event.id,
        tickets=2,
        total_price=Decimal("99.98"),
        booked_at=FIXED_NOW,
        status=BookingStatus.CONFIRMED,
    )


# --- BookTickets ---


async def test_book_tickets_locks_event_decrements_seats_snapshots_price_and_commits(
    mock_uow: MagicMock,
    fake_clock: MagicMock,
    sample_event: Event,
) -> None:
    mock_uow.events.get_by_id_for_update.return_value = sample_event
    mock_uow.events.update.side_effect = lambda ev: ev
    mock_uow.bookings.create.side_effect = lambda b: b

    use_case = BookTickets(uow=mock_uow, clock=fake_clock)
    booking = await use_case.execute(
        BookTicketsInput(user_id=USER_ID, event_id=sample_event.id, tickets=3)
    )

    mock_uow.__aenter__.assert_awaited_once()
    mock_uow.events.get_by_id_for_update.assert_awaited_once_with(sample_event.id)
    updated_event = mock_uow.events.update.call_args.args[0]
    assert updated_event.seats_available == 7

    assert booking.user_id == USER_ID
    assert booking.event_id == sample_event.id
    assert booking.tickets == 3
    assert booking.total_price == Decimal("149.97")
    assert booking.booked_at == FIXED_NOW
    assert booking.status is BookingStatus.CONFIRMED

    mock_uow.bookings.create.assert_awaited_once_with(booking)
    mock_uow.commit.assert_awaited_once()
    mock_uow.rollback.assert_not_awaited()


@pytest.mark.parametrize("bad_tickets", [0, -1, -10, True, 1.5])
async def test_book_tickets_rejects_invalid_ticket_count(
    mock_uow: MagicMock,
    fake_clock: MagicMock,
    sample_event: Event,
    bad_tickets: object,
) -> None:
    use_case = BookTickets(uow=mock_uow, clock=fake_clock)

    with pytest.raises(InvalidTicketCountError):
        await use_case.execute(
            BookTicketsInput(
                user_id=USER_ID,
                event_id=sample_event.id,
                tickets=bad_tickets,  # type: ignore[arg-type]
            )
        )

    mock_uow.events.get_by_id_for_update.assert_not_awaited()
    mock_uow.bookings.create.assert_not_awaited()
    mock_uow.commit.assert_not_awaited()


async def test_book_tickets_raises_not_found_when_event_missing(
    mock_uow: MagicMock,
    fake_clock: MagicMock,
) -> None:
    mock_uow.events.get_by_id_for_update.return_value = None
    use_case = BookTickets(uow=mock_uow, clock=fake_clock)

    with pytest.raises(EventNotFoundError):
        await use_case.execute(
            BookTicketsInput(user_id=USER_ID, event_id=uuid4(), tickets=2)
        )

    mock_uow.bookings.create.assert_not_awaited()
    mock_uow.commit.assert_not_awaited()


@pytest.mark.parametrize(
    "event_dt",
    [
        pytest.param(FIXED_NOW, id="at_cutoff"),
        pytest.param(FIXED_NOW - timedelta(minutes=1), id="past_event"),
    ],
)
async def test_book_tickets_rejects_past_or_started_event(
    mock_uow: MagicMock,
    fake_clock: MagicMock,
    sample_event: Event,
    event_dt: datetime,
) -> None:
    sample_event.date_time = event_dt
    mock_uow.events.get_by_id_for_update.return_value = sample_event
    use_case = BookTickets(uow=mock_uow, clock=fake_clock)

    with pytest.raises(PastEventBookingError):
        await use_case.execute(
            BookTicketsInput(user_id=USER_ID, event_id=sample_event.id, tickets=2)
        )

    assert sample_event.seats_available == 10
    mock_uow.events.update.assert_not_awaited()
    mock_uow.bookings.create.assert_not_awaited()
    mock_uow.commit.assert_not_awaited()


async def test_book_tickets_rejects_insufficient_seats_without_mutating(
    mock_uow: MagicMock,
    fake_clock: MagicMock,
    sample_event: Event,
) -> None:
    mock_uow.events.get_by_id_for_update.return_value = sample_event
    use_case = BookTickets(uow=mock_uow, clock=fake_clock)

    with pytest.raises(InsufficientSeatsError):
        await use_case.execute(
            BookTicketsInput(user_id=USER_ID, event_id=sample_event.id, tickets=11)
        )

    assert sample_event.seats_available == 10
    mock_uow.events.update.assert_not_awaited()
    mock_uow.bookings.create.assert_not_awaited()
    mock_uow.commit.assert_not_awaited()


async def test_book_tickets_rolls_back_transaction_when_booking_create_fails(
    mock_uow: MagicMock,
    fake_clock: MagicMock,
    sample_event: Event,
) -> None:
    mock_uow.events.get_by_id_for_update.return_value = sample_event
    mock_uow.events.update.side_effect = lambda ev: ev
    mock_uow.bookings.create.side_effect = RuntimeError("db write failed")
    use_case = BookTickets(uow=mock_uow, clock=fake_clock)

    with pytest.raises(RuntimeError, match="db write failed"):
        await use_case.execute(
            BookTicketsInput(user_id=USER_ID, event_id=sample_event.id, tickets=2)
        )

    mock_uow.commit.assert_not_awaited()
    exit_exc_type = mock_uow.__aexit__.call_args.args[0]
    assert exit_exc_type is RuntimeError


# --- AddSeats ---


async def test_add_seats_locks_event_increments_seats_and_commits(
    mock_uow: MagicMock,
    sample_event: Event,
) -> None:
    mock_uow.events.get_by_id_for_update.return_value = sample_event
    mock_uow.events.update.side_effect = lambda ev: ev

    use_case = AddSeats(uow=mock_uow)
    updated = await use_case.execute(AddSeatsInput(event_id=sample_event.id, seats=15))

    mock_uow.events.get_by_id_for_update.assert_awaited_once_with(sample_event.id)
    assert updated.seats_available == 25
    mock_uow.events.update.assert_awaited_once()
    mock_uow.commit.assert_awaited_once()


@pytest.mark.parametrize("bad_seats", [0, -3, True, 2.5])
async def test_add_seats_rejects_invalid_seat_count(
    mock_uow: MagicMock,
    sample_event: Event,
    bad_seats: object,
) -> None:
    use_case = AddSeats(uow=mock_uow)

    with pytest.raises(InvalidTicketCountError):
        await use_case.execute(
            AddSeatsInput(
                event_id=sample_event.id,
                seats=bad_seats,  # type: ignore[arg-type]
            )
        )

    mock_uow.events.get_by_id_for_update.assert_not_awaited()
    mock_uow.commit.assert_not_awaited()


async def test_add_seats_raises_not_found_when_event_missing(
    mock_uow: MagicMock,
) -> None:
    mock_uow.events.get_by_id_for_update.return_value = None
    use_case = AddSeats(uow=mock_uow)

    with pytest.raises(EventNotFoundError):
        await use_case.execute(AddSeatsInput(event_id=uuid4(), seats=5))

    mock_uow.events.update.assert_not_awaited()
    mock_uow.commit.assert_not_awaited()


# --- GetMyBookings ---


async def test_get_my_bookings_returns_only_requesting_users_bookings(
    mock_booking_repo: AsyncMock,
    sample_booking: Booking,
) -> None:
    mock_booking_repo.list_by_user.return_value = [sample_booking]
    use_case = GetMyBookings(booking_repository=mock_booking_repo)

    bookings = await use_case.execute(USER_ID)

    assert bookings == [sample_booking]
    mock_booking_repo.list_by_user.assert_awaited_once_with(USER_ID)


# --- CancelBooking ---


async def test_cancel_booking_marks_cancelled_restores_seats_and_commits(
    mock_uow: MagicMock,
    fake_clock: MagicMock,
    sample_event: Event,
    sample_booking: Booking,
) -> None:
    mock_uow.bookings.get_by_id_for_update.return_value = sample_booking
    mock_uow.events.get_by_id_for_update.return_value = sample_event
    mock_uow.bookings.update.side_effect = lambda b: b
    mock_uow.events.update.side_effect = lambda ev: ev

    use_case = CancelBooking(uow=mock_uow, clock=fake_clock)
    cancelled = await use_case.execute(
        CancelBookingInput(booking_id=sample_booking.id, user_id=USER_ID)
    )

    mock_uow.bookings.get_by_id_for_update.assert_awaited_once_with(sample_booking.id)
    mock_uow.events.get_by_id_for_update.assert_awaited_once_with(sample_event.id)
    assert cancelled.status is BookingStatus.CANCELLED
    updated_event = mock_uow.events.update.call_args.args[0]
    assert updated_event.seats_available == 12
    mock_uow.bookings.update.assert_awaited_once()
    mock_uow.events.update.assert_awaited_once()
    mock_uow.commit.assert_awaited_once()


async def test_cancel_booking_raises_not_found_when_missing(
    mock_uow: MagicMock,
    fake_clock: MagicMock,
) -> None:
    mock_uow.bookings.get_by_id_for_update.return_value = None
    use_case = CancelBooking(uow=mock_uow, clock=fake_clock)

    with pytest.raises(BookingNotFoundError):
        await use_case.execute(
            CancelBookingInput(booking_id=uuid4(), user_id=USER_ID)
        )

    mock_uow.commit.assert_not_awaited()


async def test_cancel_booking_rejects_non_owner(
    mock_uow: MagicMock,
    fake_clock: MagicMock,
    sample_booking: Booking,
) -> None:
    mock_uow.bookings.get_by_id_for_update.return_value = sample_booking
    use_case = CancelBooking(uow=mock_uow, clock=fake_clock)

    with pytest.raises(UnauthorizedCancellationError):
        await use_case.execute(
            CancelBookingInput(booking_id=sample_booking.id, user_id=OTHER_USER_ID)
        )

    assert sample_booking.status is BookingStatus.CONFIRMED
    mock_uow.bookings.update.assert_not_awaited()
    mock_uow.events.update.assert_not_awaited()
    mock_uow.commit.assert_not_awaited()


async def test_cancel_booking_rejects_double_cancellation(
    mock_uow: MagicMock,
    fake_clock: MagicMock,
    sample_event: Event,
    sample_booking: Booking,
) -> None:
    sample_booking.status = BookingStatus.CANCELLED
    mock_uow.bookings.get_by_id_for_update.return_value = sample_booking
    use_case = CancelBooking(uow=mock_uow, clock=fake_clock)

    with pytest.raises(BookingAlreadyCancelledError):
        await use_case.execute(
            CancelBookingInput(booking_id=sample_booking.id, user_id=USER_ID)
        )

    assert sample_event.seats_available == 10
    mock_uow.bookings.update.assert_not_awaited()
    mock_uow.events.update.assert_not_awaited()
    mock_uow.commit.assert_not_awaited()


@pytest.mark.parametrize(
    "event_dt",
    [
        pytest.param(FIXED_NOW, id="at_cutoff"),
        pytest.param(FIXED_NOW - timedelta(minutes=1), id="past_event"),
    ],
)
async def test_cancel_booking_rejects_after_event_start(
    mock_uow: MagicMock,
    fake_clock: MagicMock,
    sample_event: Event,
    sample_booking: Booking,
    event_dt: datetime,
) -> None:
    sample_event.date_time = event_dt
    mock_uow.bookings.get_by_id_for_update.return_value = sample_booking
    mock_uow.events.get_by_id_for_update.return_value = sample_event
    use_case = CancelBooking(uow=mock_uow, clock=fake_clock)

    with pytest.raises(PastEventCancellationError):
        await use_case.execute(
            CancelBookingInput(booking_id=sample_booking.id, user_id=USER_ID)
        )

    assert sample_booking.status is BookingStatus.CONFIRMED
    assert sample_event.seats_available == 10
    mock_uow.bookings.update.assert_not_awaited()
    mock_uow.events.update.assert_not_awaited()
    mock_uow.commit.assert_not_awaited()


async def test_cancel_booking_rolls_back_transaction_on_failure(
    mock_uow: MagicMock,
    fake_clock: MagicMock,
    sample_event: Event,
    sample_booking: Booking,
) -> None:
    mock_uow.bookings.get_by_id_for_update.return_value = sample_booking
    mock_uow.events.get_by_id_for_update.return_value = sample_event
    mock_uow.bookings.update.side_effect = lambda b: b
    mock_uow.events.update.side_effect = RuntimeError("db write failed")
    use_case = CancelBooking(uow=mock_uow, clock=fake_clock)

    with pytest.raises(RuntimeError, match="db write failed"):
        await use_case.execute(
            CancelBookingInput(booking_id=sample_booking.id, user_id=USER_ID)
        )

    mock_uow.commit.assert_not_awaited()
    exit_exc_type = mock_uow.__aexit__.call_args.args[0]
    assert exit_exc_type is RuntimeError
