from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
import pytest

from app.application.ports.token_service import ITokenService, TokenPayload
from app.domain.entities.user import UserRole
from app.domain.exceptions.auth import InvalidCredentialsError
from app.infrastructure.security.token_service import JWTTokenService

TEST_SECRET = "test-jwt-secret-key-at-least-32-bytes"
TEST_ALGORITHM = "HS256"


@pytest.fixture
def token_service() -> JWTTokenService:
    """Provide a deterministic JWTTokenService instance for unit tests."""
    return JWTTokenService(
        secret_key=TEST_SECRET,
        algorithm=TEST_ALGORITHM,
        expire_minutes=30,
    )


def test_jwt_token_service_implements_port(
    token_service: JWTTokenService,
) -> None:
    assert isinstance(token_service, ITokenService)


@pytest.mark.parametrize("role", [UserRole.USER, UserRole.ADMIN])
def test_create_and_decode_access_token_round_trip(
    token_service: JWTTokenService,
    role: UserRole,
) -> None:
    user_id = uuid4()

    token = token_service.create_access_token(user_id=user_id, role=role)
    payload = token_service.decode_access_token(token)

    assert isinstance(token, str)
    assert payload == TokenPayload(user_id=user_id, role=role)


def test_decode_access_token_rejects_expired_token() -> None:
    expired_service = JWTTokenService(
        secret_key=TEST_SECRET,
        algorithm=TEST_ALGORITHM,
        expire_minutes=-1,
    )
    token = expired_service.create_access_token(user_id=uuid4(), role=UserRole.USER)

    with pytest.raises(InvalidCredentialsError):
        expired_service.decode_access_token(token)


def test_decode_access_token_rejects_wrong_secret(
    token_service: JWTTokenService,
) -> None:
    other_service = JWTTokenService(
        secret_key="different-secret-key-at-least-32-bytes",
        algorithm=TEST_ALGORITHM,
        expire_minutes=30,
    )
    token = other_service.create_access_token(user_id=uuid4(), role=UserRole.USER)

    with pytest.raises(InvalidCredentialsError):
        token_service.decode_access_token(token)


def test_decode_access_token_rejects_malformed_token(
    token_service: JWTTokenService,
) -> None:
    with pytest.raises(InvalidCredentialsError):
        token_service.decode_access_token("not.a.valid.jwt")


@pytest.mark.parametrize(
    "claims_override",
    [
        pytest.param({"sub": None}, id="missing_sub"),
        pytest.param({"role": None}, id="missing_role"),
        pytest.param({"exp": None}, id="missing_exp"),
        pytest.param({"iat": None}, id="missing_iat"),
        pytest.param({"sub": "not-a-uuid"}, id="invalid_uuid"),
        pytest.param({"role": "superadmin"}, id="unsupported_role"),
    ],
)
def test_decode_access_token_rejects_invalid_claims(
    token_service: JWTTokenService,
    claims_override: dict[str, object],
) -> None:
    now = datetime.now(timezone.utc)
    claims: dict[str, object] = {
        "sub": str(uuid4()),
        "role": UserRole.USER.value,
        "iat": now,
        "exp": now + timedelta(minutes=10),
    }
    for key, value in claims_override.items():
        if value is None:
            claims.pop(key)
        else:
            claims[key] = value

    bad_token = jwt.encode(claims, TEST_SECRET, algorithm=TEST_ALGORITHM)

    with pytest.raises(InvalidCredentialsError):
        token_service.decode_access_token(bad_token)