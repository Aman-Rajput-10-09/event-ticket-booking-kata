from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
import sqlalchemy as sa
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.user import User, UserRole
from app.infrastructure.repositories.user_repository import PostgresUserRepository
from app.infrastructure.security.password_hasher import Argon2PasswordHasher

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"
EVENTS_URL = "/api/events"
EVENTS_SEARCH_URL = "/api/events/search"


def _future_iso(days: int = 30) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def _event_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "event_code": "CONF-2030",
        "name": "Python Summit",
        "venue": "Convention Center",
        "category": "conference",
        "date_time": "2030-06-15T18:00:00Z",
        "ticket_price": "49.99",
        "seats_available": 100,
    }
    payload.update(overrides)
    return payload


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


# --- Auth & RBAC (401 on all 5 routes, 403 on all 3 writes) ---


@pytest.mark.parametrize(
    ("method", "url", "json_body"),
    [
        ("POST", EVENTS_URL, _event_payload()),
        ("GET", EVENTS_URL, None),
        ("GET", EVENTS_SEARCH_URL, None),
        ("PUT", f"{EVENTS_URL}/{uuid4()}", _event_payload()),
        ("DELETE", f"{EVENTS_URL}/{uuid4()}", None),
    ],
)
async def test_event_routes_require_authentication(
    async_client: AsyncClient,
    method: str,
    url: str,
    json_body: dict[str, object] | None,
) -> None:
    response = await async_client.request(method, url, json=json_body)
    assert response.status_code == 401


@pytest.mark.parametrize(
    ("method", "url", "json_body"),
    [
        ("POST", EVENTS_URL, _event_payload()),
        ("PUT", f"{EVENTS_URL}/{uuid4()}", _event_payload()),
        ("DELETE", f"{EVENTS_URL}/{uuid4()}", None),
    ],
)
async def test_event_write_routes_require_admin_role(
    async_client: AsyncClient,
    method: str,
    url: str,
    json_body: dict[str, object] | None,
) -> None:
    user_token = await _register_and_login_user(async_client)
    response = await async_client.request(
        method,
        url,
        json=json_body,
        headers=_auth_header(user_token),
    )
    assert response.status_code == 403


# --- POST /api/events ---


async def test_create_event_as_admin_returns_201(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin_token = await _seed_and_login_admin(async_client, db_session)

    response = await async_client.post(
        EVENTS_URL,
        json=_event_payload(),
        headers=_auth_header(admin_token),
    )

    assert response.status_code == 201
    body = response.json()
    assert "id" in body
    assert body["event_code"] == "CONF-2030"
    assert body["name"] == "Python Summit"
    assert body["venue"] == "Convention Center"
    assert body["category"] == "conference"
    assert body["seats_available"] == 100
    assert str(body["ticket_price"]) == "49.99"
    assert "created_at" in body


async def test_create_event_duplicate_normalized_code_returns_409(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin_token = await _seed_and_login_admin(async_client, db_session)

    first = await async_client.post(
        EVENTS_URL,
        json=_event_payload(event_code="CONF-2030"),
        headers=_auth_header(admin_token),
    )
    assert first.status_code == 201

    duplicate = await async_client.post(
        EVENTS_URL,
        json=_event_payload(event_code="  conf-2030  ", name="Duplicate Summit"),
        headers=_auth_header(admin_token),
    )
    assert duplicate.status_code == 409
    assert "detail" in duplicate.json()


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"ticket_price": "-1.00"}, id="negative_price"),
        pytest.param({"seats_available": -1}, id="negative_seats"),
        pytest.param({"date_time": "2020-01-01T12:00:00Z"}, id="past_date"),
        pytest.param({"date_time": "2030-06-15T18:00:00"}, id="naive_date"),
    ],
)
async def test_create_event_invalid_payload_returns_422(
    async_client: AsyncClient,
    db_session: AsyncSession,
    overrides: dict[str, object],
) -> None:
    admin_token = await _seed_and_login_admin(async_client, db_session)

    response = await async_client.post(
        EVENTS_URL,
        json=_event_payload(**overrides),
        headers=_auth_header(admin_token),
    )
    assert response.status_code == 422


# --- GET /api/events ---


async def test_list_upcoming_events_includes_sold_out_and_excludes_past(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin_token = await _seed_and_login_admin(async_client, db_session)
    user_token = await _register_and_login_user(async_client)

    open_resp = await async_client.post(
        EVENTS_URL,
        json=_event_payload(
            event_code="OPEN-001",
            date_time=_future_iso(days=10),
            seats_available=25,
        ),
        headers=_auth_header(admin_token),
    )
    assert open_resp.status_code == 201

    sold_out_resp = await async_client.post(
        EVENTS_URL,
        json=_event_payload(
            event_code="SOLD-001",
            date_time=_future_iso(days=20),
            seats_available=0,
        ),
        headers=_auth_header(admin_token),
    )
    assert sold_out_resp.status_code == 201

    past_id = uuid4()
    past_dt = datetime.now(timezone.utc) - timedelta(days=1)
    await db_session.execute(
        sa.text(
            """
            INSERT INTO events (id, event_code, name, venue, category, date_time, ticket_price, seats_available, created_at)
            VALUES (:id, :code, :name, :venue, :category, :date_time, :price, :seats, :created_at)
            """
        ),
        {
            "id": past_id,
            "code": "PAST-001",
            "name": "Past Event",
            "venue": "Old Hall",
            "category": "conference",
            "date_time": past_dt,
            "price": 10.00,
            "seats": 10,
            "created_at": past_dt,
        },
    )
    await db_session.commit()

    response = await async_client.get(
        EVENTS_URL,
        headers=_auth_header(user_token),
    )
    assert response.status_code == 200
    returned_codes = {item["event_code"] for item in response.json()}
    assert returned_codes == {"OPEN-001", "SOLD-001"}


# --- GET /api/events/search ---


async def test_search_events_single_combined_and_empty_results(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin_token = await _seed_and_login_admin(async_client, db_session)
    user_token = await _register_and_login_user(async_client)

    fixtures = [
        _event_payload(
            event_code="SRCH-1",
            name="Tech Conf",
            venue="Hall A",
            category="conference",
            date_time="2030-05-10T10:00:00Z",
            ticket_price="50.00",
        ),
        _event_payload(
            event_code="SRCH-2",
            name="Tech Expo",
            venue="Hall B",
            category="conference",
            date_time="2030-06-10T10:00:00Z",
            ticket_price="120.00",
        ),
        _event_payload(
            event_code="SRCH-3",
            name="Jazz Night",
            venue="Hall A",
            category="concert",
            date_time="2030-07-10T20:00:00Z",
            ticket_price="50.00",
        ),
    ]
    for item in fixtures:
        resp = await async_client.post(
            EVENTS_URL,
            json=item,
            headers=_auth_header(admin_token),
        )
        assert resp.status_code == 201

    by_name = await async_client.get(
        EVENTS_SEARCH_URL,
        params={"name": "Jazz Night"},
        headers=_auth_header(user_token),
    )
    assert by_name.status_code == 200
    assert [e["event_code"] for e in by_name.json()] == ["SRCH-3"]

    by_venue = await async_client.get(
        EVENTS_SEARCH_URL,
        params={"venue": "Hall A"},
        headers=_auth_header(user_token),
    )
    assert by_venue.status_code == 200
    assert {e["event_code"] for e in by_venue.json()} == {"SRCH-1", "SRCH-3"}

    by_category = await async_client.get(
        EVENTS_SEARCH_URL,
        params={"category": "conference"},
        headers=_auth_header(user_token),
    )
    assert by_category.status_code == 200
    assert {e["event_code"] for e in by_category.json()} == {"SRCH-1", "SRCH-2"}

    by_date = await async_client.get(
        EVENTS_SEARCH_URL,
        params={
            "date_from": "2030-06-01T00:00:00Z",
            "date_to": "2030-07-31T23:59:59Z",
        },
        headers=_auth_header(user_token),
    )
    assert by_date.status_code == 200
    assert {e["event_code"] for e in by_date.json()} == {"SRCH-2", "SRCH-3"}

    by_price = await async_client.get(
        EVENTS_SEARCH_URL,
        params={"min_price": "40.00", "max_price": "60.00"},
        headers=_auth_header(user_token),
    )
    assert by_price.status_code == 200
    assert {e["event_code"] for e in by_price.json()} == {"SRCH-1", "SRCH-3"}

    combined = await async_client.get(
        EVENTS_SEARCH_URL,
        params={
            "venue": "Hall A",
            "category": "conference",
            "max_price": "80.00",
        },
        headers=_auth_header(user_token),
    )
    assert combined.status_code == 200
    assert [e["event_code"] for e in combined.json()] == ["SRCH-1"]

    empty = await async_client.get(
        EVENTS_SEARCH_URL,
        params={"category": "nonexistent"},
        headers=_auth_header(user_token),
    )
    assert empty.status_code == 200
    assert empty.json() == []


@pytest.mark.parametrize(
    "params",
    [
        pytest.param({"min_price": "100.00", "max_price": "50.00"}, id="reversed_price"),
        pytest.param({"min_price": "-1.00"}, id="negative_min_price"),
        pytest.param({"max_price": "-5.00"}, id="negative_max_price"),
        pytest.param(
            {"date_from": "2030-08-01T00:00:00Z", "date_to": "2030-07-01T00:00:00Z"},
            id="reversed_dates",
        ),
        pytest.param({"date_from": "2030-06-01T00:00:00"}, id="naive_date_from"),
        pytest.param({"date_to": "2030-07-01T00:00:00"}, id="naive_date_to"),
    ],
)
async def test_search_events_invalid_ranges_return_422(
    async_client: AsyncClient,
    params: dict[str, str],
) -> None:
    user_token = await _register_and_login_user(async_client)

    response = await async_client.get(
        EVENTS_SEARCH_URL,
        params=params,
        headers=_auth_header(user_token),
    )
    assert response.status_code == 422


# --- PUT /api/events/{id} ---


async def test_update_event_keeps_own_code_and_rejects_missing_or_collision(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin_token = await _seed_and_login_admin(async_client, db_session)
    user_token = await _register_and_login_user(async_client)

    first_resp = await async_client.post(
        EVENTS_URL,
        json=_event_payload(event_code="UPD-A", name="Event A"),
        headers=_auth_header(admin_token),
    )
    second_resp = await async_client.post(
        EVENTS_URL,
        json=_event_payload(event_code="UPD-B", name="Event B"),
        headers=_auth_header(admin_token),
    )
    assert first_resp.status_code == 201
    assert second_resp.status_code == 201
    first_id = first_resp.json()["id"]

    # Keeping its own code succeeds (200).
    own_code_resp = await async_client.put(
        f"{EVENTS_URL}/{first_id}",
        json=_event_payload(
            event_code="UPD-A",
            name="Event A Updated",
            seats_available=75,
        ),
        headers=_auth_header(admin_token),
    )
    assert own_code_resp.status_code == 200
    assert own_code_resp.json()["name"] == "Event A Updated"
    assert own_code_resp.json()["seats_available"] == 75

    # Missing UUID returns 404.
    missing_resp = await async_client.put(
        f"{EVENTS_URL}/{uuid4()}",
        json=_event_payload(event_code="NEW-999"),
        headers=_auth_header(admin_token),
    )
    assert missing_resp.status_code == 404

    # Colliding code from another event returns 409 and leaves original row intact.
    collision_resp = await async_client.put(
        f"{EVENTS_URL}/{first_id}",
        json=_event_payload(event_code="UPD-B", name="Should Not Persist"),
        headers=_auth_header(admin_token),
    )
    assert collision_resp.status_code == 409

    list_resp = await async_client.get(EVENTS_URL, headers=_auth_header(user_token))
    assert list_resp.status_code == 200
    by_id = {item["id"]: item for item in list_resp.json()}
    assert by_id[first_id]["event_code"] == "UPD-A"
    assert by_id[first_id]["name"] == "Event A Updated"


# --- DELETE /api/events/{id} ---
# Note: Deletion-with-bookings behavior is deferred to Phase 3 when the bookings schema arrives.


async def test_delete_event_returns_204_and_subsequent_delete_returns_404(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    admin_token = await _seed_and_login_admin(async_client, db_session)

    create_resp = await async_client.post(
        EVENTS_URL,
        json=_event_payload(event_code="DEL-100"),
        headers=_auth_header(admin_token),
    )
    assert create_resp.status_code == 201
    event_id = create_resp.json()["id"]

    delete_resp = await async_client.delete(
        f"{EVENTS_URL}/{event_id}",
        headers=_auth_header(admin_token),
    )
    assert delete_resp.status_code == 204

    second_delete_resp = await async_client.delete(
        f"{EVENTS_URL}/{event_id}",
        headers=_auth_header(admin_token),
    )
    assert second_delete_resp.status_code == 404
