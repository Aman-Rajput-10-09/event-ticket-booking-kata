from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.event import Event
from app.domain.entities.user import User, UserRole
from app.infrastructure.db.models.booking import BookingModel
from app.infrastructure.db.models.event import EventModel
from app.infrastructure.repositories.event_repository import PostgresEventRepository
from app.infrastructure.repositories.user_repository import PostgresUserRepository
from app.infrastructure.security.password_hasher import Argon2PasswordHasher

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"
EVENTS_URL = "/api/events"
MY_BOOKINGS_URL = "/api/bookings/me"


async def _register_and_login_user(
    async_client: AsyncClient,
    email: str = "user@mock.com",
    password: str = "StrongPassword123",
) -> str:
    reg_resp = await async_client.post(
        REGISTER_URL,
        json={"email": email, "full_name": "Regular User", "password": password},
    )
    assert reg_resp.status_code == 201
    login_resp = await async_client.post(
        LOGIN_URL,
        json={"email": email, "password": password},
    )
    assert login_resp.status_code == 200
    return login_resp.json()["access_token"]


async def _seed_and_login_admin(
    async_client: AsyncClient,
    db_session: AsyncSession,
    email: str = "admin@mock.com",
    password: str = "AdminPassword123",
) -> str:
    repo = PostgresUserRepository(db_session)
    admin = User(
        id=uuid4(),
        email=email,
        full_name="Admin User",
        hashed_password=Argon2PasswordHasher().hash(password),
        role=UserRole.ADMIN,
    )
    await repo.create(admin)

    login_resp = await async_client.post(
        LOGIN_URL,
        json={"email": email, "password": password},
    )
    assert login_resp.status_code == 200
    return login_resp.json()["access_token"]


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _event_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "event_code": f"EVT-{uuid4().hex[:8].upper()}",
        "name": "Python Summit",
        "venue": "Convention Center",
        "category": "conference",
        "date_time": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
        "ticket_price": "50.00",
        "seats_available": 10,
    }
    payload.update(overrides)
    return payload


async def _create_event_as_admin(
    async_client: AsyncClient,
    admin_token: str,
    **overrides: object,
) -> dict[str, object]:
    resp = await async_client.post(
        EVENTS_URL,
        json=_event_payload(**overrides),
        headers=_auth_header(admin_token),
    )
    assert resp.status_code == 201
    return resp.json()


# --- Authentication (401 on all 4 booking/seat routes) ---


@pytest.mark.parametrize(
    ("method", "url", "json_body"),
    [
        ("POST", f"{EVENTS_URL}/{uuid4()}/book", {"tickets": 1}),
        ("POST", f"{EVENTS_URL}/{uuid4()}/add-seats", {"seats": 5}),
        ("GET", MY_BOOKINGS_URL, None),
        ("POST", f"/api/bookings/{uuid4()}/cancel", None),
    ],
)
async def test_booking_routes_require_authentication(
    async_client: AsyncClient,
    method: str,
    url: str,
    json_body: dict[str, object] | None,
) -> None:
    response = await async_client.request(method, url, json=json_body)
    assert response.status_code == 401


# --- Add Seats (Admin only) ---


async def test_add_seats_requires_admin_role(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin_token = await _seed_and_login_admin(async_client, db_session)
    user_token = await _register_and_login_user(async_client)
    event = await _create_event_as_admin(async_client, admin_token, seats_available=5)

    resp = await async_client.post(
        f"{EVENTS_URL}/{event['id']}/add-seats",
        json={"seats": 10},
        headers=_auth_header(user_token),
    )
    assert resp.status_code == 403

    seats_in_db = await db_session.scalar(
        sa.select(EventModel.seats_available).where(EventModel.id == UUID(str(event["id"])))
    )
    assert seats_in_db == 5


async def test_add_seats_as_admin_updates_seats_and_handles_errors(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin_token = await _seed_and_login_admin(async_client, db_session)
    event = await _create_event_as_admin(async_client, admin_token, seats_available=5)

    ok_resp = await async_client.post(
        f"{EVENTS_URL}/{event['id']}/add-seats",
        json={"seats": 10},
        headers=_auth_header(admin_token),
    )
    assert ok_resp.status_code == 200
    assert ok_resp.json()["seats_available"] == 15

    missing_resp = await async_client.post(
        f"{EVENTS_URL}/{uuid4()}/add-seats",
        json={"seats": 5},
        headers=_auth_header(admin_token),
    )
    assert missing_resp.status_code == 404

    for invalid_seats in (0, -3):
        bad_resp = await async_client.post(
            f"{EVENTS_URL}/{event['id']}/add-seats",
            json={"seats": invalid_seats},
            headers=_auth_header(admin_token),
        )
        assert bad_resp.status_code == 422

    seats_in_db = await db_session.scalar(
        sa.select(EventModel.seats_available).where(EventModel.id == UUID(str(event["id"])))
    )
    assert seats_in_db == 15


# --- Book Tickets ---


async def test_book_tickets_happy_path_and_rejection_cases(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin_token = await _seed_and_login_admin(async_client, db_session)
    user_token = await _register_and_login_user(async_client)
    event = await _create_event_as_admin(
        async_client,
        admin_token,
        ticket_price="49.99",
        seats_available=5,
    )

    book_resp = await async_client.post(
        f"{EVENTS_URL}/{event['id']}/book",
        json={"tickets": 2},
        headers=_auth_header(user_token),
    )
    assert book_resp.status_code == 201
    body = book_resp.json()
    assert body["event_id"] == event["id"]
    assert body["tickets"] == 2
    assert Decimal(str(body["total_price"])) == Decimal("99.98")
    assert body["status"] == "confirmed"

    # Missing event -> 404
    missing_resp = await async_client.post(
        f"{EVENTS_URL}/{uuid4()}/book",
        json={"tickets": 1},
        headers=_auth_header(user_token),
    )
    assert missing_resp.status_code == 404

    # Invalid ticket counts -> 422
    for invalid_tickets in (0, -2):
        invalid_resp = await async_client.post(
            f"{EVENTS_URL}/{event['id']}/book",
            json={"tickets": invalid_tickets},
            headers=_auth_header(user_token),
        )
        assert invalid_resp.status_code == 422

    # Insufficient seats -> 409
    insufficient_resp = await async_client.post(
        f"{EVENTS_URL}/{event['id']}/book",
        json={"tickets": 10},
        headers=_auth_header(user_token),
    )
    assert insufficient_resp.status_code == 409

    # Started/past event -> 400
    past_event = Event(
        id=uuid4(),
        event_code="PAST-2020",
        name="Past Show",
        venue="Old Hall",
        category="music",
        date_time=datetime.now(timezone.utc) - timedelta(hours=2),
        ticket_price=Decimal("25.00"),
        seats_available=10,
    )
    await PostgresEventRepository(db_session).create(past_event)

    past_resp = await async_client.post(
        f"{EVENTS_URL}/{past_event.id}/book",
        json={"tickets": 1},
        headers=_auth_header(user_token),
    )
    assert past_resp.status_code == 400

    # Verify rejected requests left state unchanged (3 seats remain, 1 booking total)
    remaining = await db_session.scalar(
        sa.select(EventModel.seats_available).where(EventModel.id == UUID(str(event["id"])))
    )
    booking_count = await db_session.scalar(
        sa.select(sa.func.count()).select_from(BookingModel)
    )
    assert remaining == 3
    assert booking_count == 1


# --- My Bookings & Price Snapshot ---


async def test_my_bookings_shows_only_callers_records_with_original_total_after_price_edit(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin_token = await _seed_and_login_admin(async_client, db_session)
    user_a_token = await _register_and_login_user(async_client, email="usera@mock.com")
    user_b_token = await _register_and_login_user(async_client, email="userb@mock.com")

    event = await _create_event_as_admin(
        async_client,
        admin_token,
        event_code="SNAP-2030",
        ticket_price="50.00",
        seats_available=10,
    )

    resp_a = await async_client.post(
        f"{EVENTS_URL}/{event['id']}/book",
        json={"tickets": 2},
        headers=_auth_header(user_a_token),
    )
    assert resp_a.status_code == 201

    resp_b = await async_client.post(
        f"{EVENTS_URL}/{event['id']}/book",
        json={"tickets": 1},
        headers=_auth_header(user_b_token),
    )
    assert resp_b.status_code == 201

    # Admin updates event ticket_price from 50.00 to 85.00
    update_resp = await async_client.put(
        f"{EVENTS_URL}/{event['id']}",
        json=_event_payload(
            event_code="SNAP-2030",
            ticket_price="85.00",
            seats_available=7,
        ),
        headers=_auth_header(admin_token),
    )
    assert update_resp.status_code == 200

    my_resp = await async_client.get(
        MY_BOOKINGS_URL,
        headers=_auth_header(user_a_token),
    )
    assert my_resp.status_code == 200
    bookings = my_resp.json()
    assert len(bookings) == 1
    assert bookings[0]["id"] == resp_a.json()["id"]
    assert Decimal(str(bookings[0]["total_price"])) == Decimal("100.00")


# --- Cancel Booking ---


async def test_cancel_booking_authorization_restores_seats_once_and_rejects_invalid_cases(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin_token = await _seed_and_login_admin(async_client, db_session)
    owner_token = await _register_and_login_user(async_client, email="owner@mock.com")
    other_token = await _register_and_login_user(async_client, email="other@mock.com")

    event = await _create_event_as_admin(async_client, admin_token, seats_available=10)
    book_resp = await async_client.post(
        f"{EVENTS_URL}/{event['id']}/book",
        json={"tickets": 4},
        headers=_auth_header(owner_token),
    )
    assert book_resp.status_code == 201
    booking_id = book_resp.json()["id"]

    # Non-owner -> 403
    forbidden_resp = await async_client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=_auth_header(other_token),
    )
    assert forbidden_resp.status_code == 403

    # Missing booking -> 404
    missing_resp = await async_client.post(
        f"/api/bookings/{uuid4()}/cancel",
        headers=_auth_header(owner_token),
    )
    assert missing_resp.status_code == 404

    # Owner cancels -> 200 and seats restored once
    cancel_resp = await async_client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=_auth_header(owner_token),
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"

    seats_after_cancel = await db_session.scalar(
        sa.select(EventModel.seats_available).where(EventModel.id == UUID(str(event["id"])))
    )
    assert seats_after_cancel == 10

    # Repeat cancellation -> 409, seats still 10
    repeat_resp = await async_client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers=_auth_header(owner_token),
    )
    assert repeat_resp.status_code == 409

    seats_after_repeat = await db_session.scalar(
        sa.select(EventModel.seats_available).where(EventModel.id == UUID(str(event["id"])))
    )
    assert seats_after_repeat == 10

    # Started event cancellation -> 400, booking remains confirmed and seats unchanged
    second_book = await async_client.post(
        f"{EVENTS_URL}/{event['id']}/book",
        json={"tickets": 2},
        headers=_auth_header(owner_token),
    )
    assert second_book.status_code == 201
    second_booking_id = second_book.json()["id"]

    await db_session.execute(
        sa.update(EventModel)
        .where(EventModel.id == UUID(str(event["id"])))
        .values(date_time=datetime.now(timezone.utc) - timedelta(hours=1))
    )
    await db_session.commit()

    past_cancel_resp = await async_client.post(
        f"/api/bookings/{second_booking_id}/cancel",
        headers=_auth_header(owner_token),
    )
    assert past_cancel_resp.status_code == 400

    persisted_status = await db_session.scalar(
        sa.select(BookingModel.status).where(BookingModel.id == UUID(str(second_booking_id)))
    )
    persisted_seats = await db_session.scalar(
        sa.select(EventModel.seats_available).where(EventModel.id == UUID(str(event["id"])))
    )
    assert persisted_status == "confirmed"
    assert persisted_seats == 8


# --- Event Deletion with Existing Bookings (409 Conflict vs 204 No Content) ---


async def test_delete_event_with_existing_bookings_returns_409_and_preserves_history(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin_token = await _seed_and_login_admin(async_client, db_session)
    user_token = await _register_and_login_user(async_client)
    event = await _create_event_as_admin(async_client, admin_token, seats_available=5)

    book_resp = await async_client.post(
        f"{EVENTS_URL}/{event['id']}/book",
        json={"tickets": 2},
        headers=_auth_header(user_token),
    )
    assert book_resp.status_code == 201

    delete_resp = await async_client.delete(
        f"{EVENTS_URL}/{event['id']}",
        headers=_auth_header(admin_token),
    )
    assert delete_resp.status_code == 409

    event_exists = await db_session.scalar(
        sa.select(sa.func.count())
        .select_from(EventModel)
        .where(EventModel.id == UUID(str(event["id"])))
    )
    booking_exists = await db_session.scalar(
        sa.select(sa.func.count())
        .select_from(BookingModel)
        .where(BookingModel.event_id == UUID(str(event["id"])))
    )
    assert event_exists == 1
    assert booking_exists == 1


async def test_delete_event_without_bookings_returns_204(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin_token = await _seed_and_login_admin(async_client, db_session)
    event = await _create_event_as_admin(async_client, admin_token, seats_available=5)

    delete_resp = await async_client.delete(
        f"{EVENTS_URL}/{event['id']}",
        headers=_auth_header(admin_token),
    )
    assert delete_resp.status_code == 204
