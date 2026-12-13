from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi import Depends
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.user import User, UserRole
from app.infrastructure.repositories.user_repository import PostgresUserRepository
from app.infrastructure.security.password_hasher import Argon2PasswordHasher
from app.infrastructure.security.token_service import JWTTokenService
from app.main import app
from app.presentation.dependencies.auth import get_current_user, require_admin

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"


@pytest.fixture
def auth_guard_routes() -> Iterator[None]:
    """Mount temporary routes to test get_current_user and require_admin."""
    routes_before = list(app.router.routes)

    @app.get("/_test/protected")
    async def protected_probe(
        current_user: User = Depends(get_current_user),
    ) -> dict[str, str]:
        return {"id": str(current_user.id), "role": current_user.role.value}

    @app.get("/_test/admin")
    async def admin_probe(
        current_user: User = Depends(require_admin),
    ) -> dict[str, str]:
        return {"id": str(current_user.id), "role": current_user.role.value}

    yield

    app.router.routes[:] = routes_before


# --- POST /api/auth/register ---


async def test_register_returns_201_and_excludes_password(
    async_client: AsyncClient,
) -> None:
    response = await async_client.post(
        REGISTER_URL,
        json={
            "email": "aman@mock.com",
            "full_name": "Aman Anand",
            "password": "StrongPassword123",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "aman@mock.com"
    assert body["full_name"] == "Aman Anand"
    assert body["role"] == "user"
    assert "id" in body
    assert "created_at" in body
    assert "password" not in body
    assert "hashed_password" not in body


async def test_register_prevents_role_escalation(
    async_client: AsyncClient,
) -> None:
    response = await async_client.post(
        REGISTER_URL,
        json={
            "email": "escalate@mock.com",
            "full_name": "Regular User",
            "password": "StrongPassword123",
            "role": "admin",
        },
    )

    assert response.status_code == 201
    assert response.json()["role"] == "user"


async def test_register_duplicate_email_returns_409(
    async_client: AsyncClient,
) -> None:
    payload = {
        "email": "dup@mock.com",
        "full_name": "Aman Anand",
        "password": "StrongPassword123",
    }
    first = await async_client.post(REGISTER_URL, json=payload)
    assert first.status_code == 201

    second = await async_client.post(
        REGISTER_URL,
        json={**payload, "email": "Dup@Mock.COM"},
    )
    assert second.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param(
            {"email": "not-an-email", "full_name": "Aman", "password": "StrongPassword123"},
            id="invalid_email",
        ),
        pytest.param(
            {"email": "aman@mock.com", "full_name": "Aman", "password": "short"},
            id="short_password",
        ),
        pytest.param(
            {"email": "aman@mock.com", "full_name": "Aman", "password": ""},
            id="empty_password",
        ),
        pytest.param(
            {"email": "aman@mock.com", "full_name": "   ", "password": "StrongPassword123"},
            id="blank_full_name",
        ),
    ],
)
async def test_register_invalid_payload_returns_422(
    async_client: AsyncClient,
    payload: dict[str, str],
) -> None:
    response = await async_client.post(REGISTER_URL, json=payload)
    assert response.status_code == 422


# --- POST /api/auth/login ---


async def test_login_returns_200_with_bearer_token(
    async_client: AsyncClient,
) -> None:
    await async_client.post(
        REGISTER_URL,
        json={
            "email": "login@mock.com",
            "full_name": "Aman Anand",
            "password": "StrongPassword123",
        },
    )

    response = await async_client.post(
        LOGIN_URL,
        json={"email": "login@mock.com", "password": "StrongPassword123"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str)
    assert len(body["access_token"]) > 0


async def test_login_unknown_email_returns_401(
    async_client: AsyncClient,
) -> None:
    response = await async_client.post(
        LOGIN_URL,
        json={"email": "nobody@mock.com", "password": "StrongPassword123"},
    )
    assert response.status_code == 401


async def test_login_wrong_password_returns_401(
    async_client: AsyncClient,
) -> None:
    await async_client.post(
        REGISTER_URL,
        json={
            "email": "wrongpw@mock.com",
            "full_name": "Aman Anand",
            "password": "StrongPassword123",
        },
    )

    response = await async_client.post(
        LOGIN_URL,
        json={"email": "wrongpw@mock.com", "password": "WrongPassword999"},
    )
    assert response.status_code == 401


# --- get_current_user & require_admin ---

async def test_protected_route_returns_200_for_authenticated_user(
    async_client: AsyncClient,
    auth_guard_routes: None,
) -> None:
    reg_resp = await async_client.post(
        REGISTER_URL,
        json={
            "email": "validuser@mock.com",
            "full_name": "Valid User",
            "password": "StrongPassword123",
        },
    )
    assert reg_resp.status_code == 201

    login_resp = await async_client.post(
        LOGIN_URL,
        json={"email": "validuser@mock.com", "password": "StrongPassword123"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]

    response = await async_client.get(
        "/_test/protected",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json() == {
        "id": reg_resp.json()["id"],
        "role": "user",
    }


async def test_protected_route_returns_401_without_token(
    async_client: AsyncClient,
    auth_guard_routes: None,
) -> None:
    response = await async_client.get("/_test/protected")
    assert response.status_code == 401

async def test_protected_route_returns_401_for_non_bearer_scheme(
    async_client: AsyncClient,
    auth_guard_routes: None,
) -> None:
    response = await async_client.get(
        "/_test/protected",
        headers={"Authorization": "Basic dXNlcjpwYXNz"},
    )
    assert response.status_code == 401


async def test_protected_route_returns_401_for_malformed_token(
    async_client: AsyncClient,
    auth_guard_routes: None,
) -> None:
    response = await async_client.get(
        "/_test/protected",
        headers={"Authorization": "Bearer not.a.valid.jwt"},
    )
    assert response.status_code == 401


async def test_protected_route_returns_401_for_expired_token(
    async_client: AsyncClient,
    auth_guard_routes: None,
) -> None:
    expired_token = JWTTokenService(expire_minutes=-1).create_access_token(
        user_id=uuid4(),
        role=UserRole.USER,
    )
    response = await async_client.get(
        "/_test/protected",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert response.status_code == 401


async def test_protected_route_returns_401_for_unknown_user_token(
    async_client: AsyncClient,
    auth_guard_routes: None,
) -> None:
    ghost_token = JWTTokenService().create_access_token(
        user_id=uuid4(),
        role=UserRole.USER,
    )
    response = await async_client.get(
        "/_test/protected",
        headers={"Authorization": f"Bearer {ghost_token}"},
    )
    assert response.status_code == 401


async def test_admin_route_returns_403_for_regular_user(
    async_client: AsyncClient,
    auth_guard_routes: None,
) -> None:
    await async_client.post(
        REGISTER_URL,
        json={
            "email": "regular@mock.com",
            "full_name": "Regular User",
            "password": "StrongPassword123",
        },
    )
    login_resp = await async_client.post(
        LOGIN_URL,
        json={"email": "regular@mock.com", "password": "StrongPassword123"},
    )
    token = login_resp.json()["access_token"]

    response = await async_client.get(
        "/_test/admin",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403


async def test_admin_route_returns_200_for_admin_user(
    async_client: AsyncClient,
    db_session: AsyncSession,
    auth_guard_routes: None,
) -> None:
    repo = PostgresUserRepository(db_session)
    admin = User(
        id=uuid4(),
        email="admin@mock.com",
        full_name="Admin User",
        hashed_password=Argon2PasswordHasher().hash("AdminPassword123"),
        role=UserRole.ADMIN,
    )
    await repo.create(admin)

    login_resp = await async_client.post(
        LOGIN_URL,
        json={"email": "admin@mock.com", "password": "AdminPassword123"},
    )
    token = login_resp.json()["access_token"]

    response = await async_client.get(
        "/_test/admin",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["role"] == "admin"


@pytest.mark.asyncio
async def test_cors_allows_frontend_origin(async_client: AsyncClient) -> None:
    response = await async_client.options(
        LOGIN_URL,
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Authorization, Content-Type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"