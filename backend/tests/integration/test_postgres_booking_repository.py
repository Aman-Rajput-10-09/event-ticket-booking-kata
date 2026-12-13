import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.application.ports.booking_repository import IBookingRepository
from app.application.use_cases.add_seats import AddSeats, AddSeatsInput
from app.application.use_cases.book_tickets import BookTickets, BookTicketsInput
from app.application.use_cases.cancel_booking import CancelBooking, CancelBookingInput
from app.domain.entities.booking import Booking, BookingStatus
from app.domain.entities.event import Event
from app.domain.entities.user import User, UserRole
from app.domain.exceptions.booking import InsufficientSeatsError
from app.infrastructure.db.models.booking import BookingModel
from app.infrastructure.db.models.event import EventModel
from app.infrastructure.repositories.event_repository import PostgresEventRepository
from app.infrastructure.repositories.user_repository import PostgresUserRepository
from app.infrastructure.security.password_hasher import Argon2PasswordHasher
from app.infrastructure.time.clock import SystemClock

FIXED_NOW = datetime(2030, 1, 15, 12, 30, tzinfo=timezone.utc)


def _session_factory(db_session: AsyncSession) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(
        bind=db_session.bind,
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def _seed_user(
    db_session: AsyncSession,
    *,
    email: str | None = None,
    role: UserRole = UserRole.USER,
) -> User:
    repo = PostgresUserRepository(db_session)
    user = User(
        id=uuid4(),
        email=email or f"user-{uuid4().hex[:8]}@mock.com",
        full_name="Test User",
        hashed_password=Argon2PasswordHasher().hash("StrongPassword123"),
        role=role,
    )
    return await repo.create(user)


async def _seed_event(
    db_session: AsyncSession,
    *,
    seats_available: int = 10,
    ticket_price: Decimal = Decimal("49.99"),
    date_time: datetime | None = None,
) -> Event:
    repo = PostgresEventRepository(db_session)
    event = Event(
        id=uuid4(),
        event_code=f"EVT-{uuid4().hex[:8].upper()}",
        name="Summit 2030",
        venue="Main Hall",
        category="conference",
        date_time=date_time or (datetime.now(timezone.utc) + timedelta(days=30)),
        ticket_price=ticket_price,
        seats_available=seats_available,
        created_at=FIXED_NOW,
    )
    return await repo.create(event)


def _make_booking(
    *,
    user_id: UUID,
    event_id: UUID,
    tickets: int = 3,
    total_price: Decimal = Decimal("149.97"),
    booked_at: datetime = FIXED_NOW,
    status: BookingStatus = BookingStatus.CONFIRMED,
) -> Booking:
    return Booking(
        id=uuid4(),
        user_id=user_id,
        event_id=event_id,
        tickets=tickets,
        total_price=total_price,
        booked_at=booked_at,
        status=status,
    )


@pytest.fixture
def booking_repository(db_session: AsyncSession) -> IBookingRepository:
    from app.infrastructure.repositories.booking_repository import PostgresBookingRepository

    return PostgresBookingRepository(session=db_session)


def test_postgres_booking_repository_implements_port(
    booking_repository: IBookingRepository,
) -> None:
    assert isinstance(booking_repository, IBookingRepository)


async def test_create_and_get_by_id_persists_fk_timezone_status_and_decimal_from_fresh_session(
    db_session: AsyncSession,
) -> None:
    from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
    from app.infrastructure.repositories.booking_repository import PostgresBookingRepository

    user = await _seed_user(db_session)
    event = await _seed_event(db_session, ticket_price=Decimal("49.99"))
    booking = _make_booking(
        user_id=user.id,
        event_id=event.id,
        tickets=3,
        total_price=Decimal("149.97"),
        booked_at=FIXED_NOW,
        status=BookingStatus.CONFIRMED,
    )

    uow = SqlAlchemyUnitOfWork(_session_factory(db_session))
    async with uow:
        created = await uow.bookings.create(booking)
        await uow.commit()

    assert created == booking

    async with _session_factory(db_session)() as fresh_session:
        fresh_repo = PostgresBookingRepository(fresh_session)
        fetched = await fresh_repo.get_by_id(booking.id)
        assert await fresh_repo.get_by_id(uuid4()) is None

    assert fetched is not None
    assert fetched.user_id == user.id
    assert fetched.event_id == event.id
    assert fetched.tickets == 3
    assert fetched.total_price == Decimal("149.97")
    assert fetched.booked_at.tzinfo is not None
    assert fetched.booked_at == FIXED_NOW
    assert fetched.status == BookingStatus.CONFIRMED


async def test_create_rejects_missing_foreign_keys(
    db_session: AsyncSession,
) -> None:
    from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork

    user = await _seed_user(db_session)
    event = await _seed_event(db_session)

    uow = SqlAlchemyUnitOfWork(_session_factory(db_session))
    with pytest.raises(IntegrityError):
        async with uow:
            await uow.bookings.create(
                _make_booking(user_id=uuid4(), event_id=event.id)
            )
            await uow.commit()

    uow2 = SqlAlchemyUnitOfWork(_session_factory(db_session))
    with pytest.raises(IntegrityError):
        async with uow2:
            await uow2.bookings.create(
                _make_booking(user_id=user.id, event_id=uuid4())
            )
            await uow2.commit()


async def test_update_status_persists_to_fresh_session(
    db_session: AsyncSession,
) -> None:
    from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
    from app.infrastructure.repositories.booking_repository import PostgresBookingRepository

    user = await _seed_user(db_session)
    event = await _seed_event(db_session)
    booking = _make_booking(user_id=user.id, event_id=event.id)

    uow = SqlAlchemyUnitOfWork(_session_factory(db_session))
    async with uow:
        await uow.bookings.create(booking)
        await uow.commit()

    booking.status = BookingStatus.CANCELLED
    uow_update = SqlAlchemyUnitOfWork(_session_factory(db_session))
    async with uow_update:
        updated = await uow_update.bookings.update(booking)
        await uow_update.commit()

    assert updated.status == BookingStatus.CANCELLED

    async with _session_factory(db_session)() as fresh_session:
        fetched = await PostgresBookingRepository(fresh_session).get_by_id(booking.id)

    assert fetched is not None
    assert fetched.status == BookingStatus.CANCELLED


async def test_list_by_user_returns_only_target_users_bookings(
    db_session: AsyncSession,
) -> None:
    from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
    from app.infrastructure.repositories.booking_repository import PostgresBookingRepository

    user_a = await _seed_user(db_session, email="a@mock.com")
    user_b = await _seed_user(db_session, email="b@mock.com")
    event = await _seed_event(db_session)

    booking_a1 = _make_booking(user_id=user_a.id, event_id=event.id, tickets=1, total_price=Decimal("49.99"))
    booking_a2 = _make_booking(user_id=user_a.id, event_id=event.id, tickets=2, total_price=Decimal("99.98"))
    booking_b1 = _make_booking(user_id=user_b.id, event_id=event.id, tickets=1, total_price=Decimal("49.99"))

    uow = SqlAlchemyUnitOfWork(_session_factory(db_session))
    async with uow:
        await uow.bookings.create(booking_a1)
        await uow.bookings.create(booking_a2)
        await uow.bookings.create(booking_b1)
        await uow.commit()

    async with _session_factory(db_session)() as fresh_session:
        repo = PostgresBookingRepository(fresh_session)
        user_a_bookings = await repo.list_by_user(user_a.id)
        unknown_bookings = await repo.list_by_user(uuid4())

    assert {b.id for b in user_a_bookings} == {booking_a1.id, booking_a2.id}
    assert unknown_bookings == []


async def test_uow_shares_single_session_and_rolls_back_on_exception(
    db_session: AsyncSession,
) -> None:
    from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork

    user = await _seed_user(db_session)
    event = await _seed_event(db_session, seats_available=10)
    booking = _make_booking(user_id=user.id, event_id=event.id, tickets=2)

    uow = SqlAlchemyUnitOfWork(_session_factory(db_session))
    with pytest.raises(RuntimeError, match="boom"):
        async with uow:
            assert uow.events._session is uow.bookings._session
            locked_event = await uow.events.get_by_id_for_update(event.id)
            assert locked_event is not None
            locked_event.seats_available = 8
            await uow.events.update(locked_event)
            await uow.bookings.create(booking)
            raise RuntimeError("boom")

    async with _session_factory(db_session)() as fresh_session:
        persisted_event = await PostgresEventRepository(fresh_session).get_by_id(event.id)
        booking_count = await fresh_session.scalar(
            sa.select(sa.func.count()).select_from(BookingModel)
        )

    assert persisted_event is not None
    assert persisted_event.seats_available == 10
    assert booking_count == 0


async def test_book_tickets_rolls_back_seat_decrement_when_second_write_fails(
    db_session: AsyncSession,
) -> None:
    from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork

    event = await _seed_event(db_session, seats_available=10)
    use_case = BookTickets(
        uow=SqlAlchemyUnitOfWork(_session_factory(db_session)),
        clock=SystemClock(),
    )

    # Non-existent user_id causes a real PostgreSQL FK violation on the second write
    # (bookings.create) after events.update has already executed.
    with pytest.raises(IntegrityError):
        await use_case.execute(
            BookTicketsInput(user_id=uuid4(), event_id=event.id, tickets=3)
        )

    async with _session_factory(db_session)() as fresh_session:
        persisted_event = await PostgresEventRepository(fresh_session).get_by_id(event.id)
        booking_count = await fresh_session.scalar(
            sa.select(sa.func.count())
            .select_from(BookingModel)
            .where(BookingModel.event_id == event.id)
        )

    assert persisted_event is not None
    assert persisted_event.seats_available == 10
    assert booking_count == 0


async def test_cancel_booking_rolls_back_status_when_second_write_fails(
    db_session: AsyncSession,
) -> None:
    from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
    from app.infrastructure.repositories.booking_repository import PostgresBookingRepository

    user = await _seed_user(db_session)
    event = await _seed_event(db_session, seats_available=8)
    booking = _make_booking(user_id=user.id, event_id=event.id, tickets=2)

    uow = SqlAlchemyUnitOfWork(_session_factory(db_session))
    async with uow:
        await uow.bookings.create(booking)
        await uow.commit()

    # Release any implicit read transaction on db_session (e.g. from refresh())
    # so ALTER TABLE can acquire ACCESS EXCLUSIVE lock without blocking.
    await db_session.rollback()

    # Force a real PostgreSQL CHECK constraint failure on the second write (events.update)
    # when cancellation attempts to restore seats_available from 8 to 10.
    async with _session_factory(db_session)() as ddl_session:
        await ddl_session.execute(
            sa.text(
                "ALTER TABLE events ADD CONSTRAINT ck_test_fail_seat_restore "
                "CHECK (seats_available <= 8)"
            )
        )
        await ddl_session.commit()

    try:
        use_case = CancelBooking(
            uow=SqlAlchemyUnitOfWork(_session_factory(db_session)),
            clock=SystemClock(),
        )
        with pytest.raises(IntegrityError):
            await use_case.execute(
                CancelBookingInput(booking_id=booking.id, user_id=user.id)
            )
    finally:
        async with _session_factory(db_session)() as ddl_session:
            await ddl_session.execute(
                sa.text(
                    "ALTER TABLE events DROP CONSTRAINT IF EXISTS ck_test_fail_seat_restore"
                )
            )
            await ddl_session.commit()

    async with _session_factory(db_session)() as fresh_session:
        persisted_booking = await PostgresBookingRepository(fresh_session).get_by_id(
            booking.id
        )
        persisted_event = await PostgresEventRepository(fresh_session).get_by_id(event.id)

    assert persisted_booking is not None
    assert persisted_booking.status == BookingStatus.CONFIRMED
    assert persisted_event is not None
    assert persisted_event.seats_available == 8


async def test_event_get_by_id_for_update_locks_row_until_transaction_ends(
    db_session: AsyncSession,
) -> None:
    from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork

    event = await _seed_event(db_session, seats_available=5)
    factory = _session_factory(db_session)

    uow1 = SqlAlchemyUnitOfWork(factory)
    async with uow1:
        locked = await uow1.events.get_by_id_for_update(event.id)
        assert locked is not None

        async with factory() as competing_session:
            with pytest.raises(OperationalError):
                await competing_session.execute(
                    sa.select(EventModel.id)
                    .where(EventModel.id == event.id)
                    .with_for_update(nowait=True)
                )

        await uow1.commit()

    async with factory() as after_session:
        row = (
            await after_session.execute(
                sa.select(EventModel.id)
                .where(EventModel.id == event.id)
                .with_for_update(nowait=True)
            )
        ).scalar_one()
        assert row == event.id


async def test_booking_get_by_id_for_update_locks_row_until_transaction_ends(
    db_session: AsyncSession,
) -> None:
    from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork

    user = await _seed_user(db_session)
    event = await _seed_event(db_session, seats_available=5)
    booking = _make_booking(user_id=user.id, event_id=event.id, tickets=1)
    factory = _session_factory(db_session)

    seed_uow = SqlAlchemyUnitOfWork(factory)
    async with seed_uow:
        await seed_uow.bookings.create(booking)
        await seed_uow.commit()

    uow1 = SqlAlchemyUnitOfWork(factory)
    async with uow1:
        locked = await uow1.bookings.get_by_id_for_update(booking.id)
        assert locked is not None

        async with factory() as competing_session:
            with pytest.raises(OperationalError):
                await competing_session.execute(
                    sa.select(BookingModel.id)
                    .where(BookingModel.id == booking.id)
                    .with_for_update(nowait=True)
                )

        await uow1.commit()

    async with factory() as after_session:
        row = (
            await after_session.execute(
                sa.select(BookingModel.id)
                .where(BookingModel.id == booking.id)
                .with_for_update(nowait=True)
            )
        ).scalar_one()
        assert row == booking.id


async def test_concurrent_last_seat_bookings_allow_only_one_winner(
    db_session: AsyncSession,
) -> None:
    from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork

    user_1 = await _seed_user(db_session, email="winner@mock.com")
    user_2 = await _seed_user(db_session, email="runnerup@mock.com")
    event = await _seed_event(db_session, seats_available=1)
    factory = _session_factory(db_session)
    clock = SystemClock()

    async def attempt_book(user_id: UUID) -> Booking:
        use_case = BookTickets(
            uow=SqlAlchemyUnitOfWork(factory),
            clock=clock,
        )
        return await use_case.execute(
            BookTicketsInput(user_id=user_id, event_id=event.id, tickets=1)
        )

    results = await asyncio.gather(
        attempt_book(user_1.id),
        attempt_book(user_2.id),
        return_exceptions=True,
    )

    successes = [r for r in results if isinstance(r, Booking)]
    failures = [r for r in results if isinstance(r, InsufficientSeatsError)]

    assert len(successes) == 1
    assert len(failures) == 1
    assert successes[0].status == BookingStatus.CONFIRMED

    async with factory() as fresh_session:
        persisted_event = await PostgresEventRepository(fresh_session).get_by_id(event.id)
        booking_count = await fresh_session.scalar(
            sa.select(sa.func.count())
            .select_from(BookingModel)
            .where(BookingModel.event_id == event.id)
        )

    assert persisted_event is not None
    assert persisted_event.seats_available == 0
    assert booking_count == 1


async def test_add_seats_and_cancel_booking_persist_via_uow(
    db_session: AsyncSession,
) -> None:
    from app.infrastructure.db.unit_of_work import SqlAlchemyUnitOfWork
    from app.infrastructure.repositories.booking_repository import PostgresBookingRepository

    user = await _seed_user(db_session)
    event = await _seed_event(db_session, seats_available=4)
    factory = _session_factory(db_session)
    clock = SystemClock()

    updated_event = await AddSeats(uow=SqlAlchemyUnitOfWork(factory)).execute(
        AddSeatsInput(event_id=event.id, seats=6)
    )
    assert updated_event.seats_available == 10

    booking = await BookTickets(
        uow=SqlAlchemyUnitOfWork(factory),
        clock=clock,
    ).execute(BookTicketsInput(user_id=user.id, event_id=event.id, tickets=3))

    cancelled = await CancelBooking(
        uow=SqlAlchemyUnitOfWork(factory),
        clock=clock,
    ).execute(CancelBookingInput(booking_id=booking.id, user_id=user.id))

    assert cancelled.status == BookingStatus.CANCELLED

    async with factory() as fresh_session:
        persisted_event = await PostgresEventRepository(fresh_session).get_by_id(event.id)
        persisted_booking = await PostgresBookingRepository(fresh_session).get_by_id(
            booking.id
        )

    assert persisted_event is not None
    assert persisted_event.seats_available == 10
    assert persisted_booking is not None
    assert persisted_booking.status == BookingStatus.CANCELLED
