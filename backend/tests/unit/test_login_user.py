from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.application.ports.password_hasher import IPasswordHasher
from app.application.ports.token_service import ITokenService
from app.application.ports.user_repository import IUserRepository
from app.application.use_cases.login_user import (
    LoginUser,
    LoginUserInput,
)
from app.domain.entities.user import User, UserRole
from app.domain.exceptions.auth import InvalidCredentialsError


@pytest.fixture
def sample_user() -> User:
    """Deterministic registered User entity for login tests."""
    return User(
        id=uuid4(),
        email="aman@mock.com",
        full_name="Aman Anand",
        hashed_password="hashed_password",
        role=UserRole.USER,
    )


@pytest.fixture
def mock_user_repository(sample_user: User) -> AsyncMock:
    """Mocked IUserRepository port returning sample_user by default."""
    repo = AsyncMock(spec=IUserRepository)
    repo.get_by_email.return_value = sample_user
    return repo


@pytest.fixture
def mock_password_hasher() -> MagicMock:
    """Mocked IPasswordHasher port verifying passwords as valid by default."""
    hasher = MagicMock(spec=IPasswordHasher)
    hasher.verify.return_value = True
    return hasher


@pytest.fixture
def mock_token_service() -> MagicMock:
    """Mocked ITokenService port returning a deterministic JWT string."""
    token_service = MagicMock(spec=ITokenService)
    token_service.create_access_token.return_value = "jwt.access.token"
    return token_service


@pytest.fixture
def login_user(
    mock_user_repository: AsyncMock,
    mock_password_hasher: MagicMock,
    mock_token_service: MagicMock,
) -> LoginUser:
    """LoginUser use case wired with mocked ports (System Under Test)."""
    return LoginUser(
        user_repository=mock_user_repository,
        password_hasher=mock_password_hasher,
        token_service=mock_token_service,
    )

async def test_login_user_returns_access_token_for_valid_credentials(
    login_user : LoginUser,
    sample_user : User,
    mock_user_repository: AsyncMock,
    mock_password_hasher: MagicMock,
    mock_token_service: MagicMock,
) -> None:
    payload = LoginUserInput(
        email= "aman@mock.com",
        password= "password"
    )

    result = await login_user.execute(payload)

    assert result.access_token == "jwt.access.token"
    assert result.token_type == "bearer"

    mock_user_repository.get_by_email.assert_awaited_once_with("aman@mock.com")
    mock_password_hasher.verify.assert_called_once_with(payload.password, sample_user.hashed_password)
    mock_token_service.create_access_token.assert_called_once_with(
        sample_user.id,
        sample_user.role
    )

async def test_login_user_normalizes_email(
    login_user: LoginUser,
    mock_user_repository: AsyncMock,
) -> None:
    
    payload = LoginUserInput(
        email="  Aman@Mock.com  ",
        password="password",
    )

    await login_user.execute(payload)

    mock_user_repository.get_by_email.assert_awaited_once_with(
        "aman@mock.com"
    )
    
async def test_login_user_rejects_unknown_email(
    login_user : LoginUser,
    mock_user_repository: AsyncMock,
    mock_password_hasher: MagicMock,
    mock_token_service: MagicMock
) -> None :
    mock_user_repository.get_by_email.return_value = None

    payload = LoginUserInput(
        email= "aman@mock.com",
        password = "password"
    )

    with pytest.raises(InvalidCredentialsError):
        await login_user.execute(payload)
    
    mock_user_repository.get_by_email.assert_awaited_once_with(
        "aman@mock.com"
    )

    mock_password_hasher.verify.assert_not_called()

    mock_token_service.create_access_token.assert_not_called()

async def test_login_user_rejects_wrong_password(
    login_user : LoginUser,
    sample_user: User,
    mock_user_repository: AsyncMock,
    mock_password_hasher: MagicMock,
    mock_token_service: MagicMock,
) -> None :
    mock_password_hasher.verify.return_value = False

    payload = LoginUserInput(
        email= "aman@mock.com",
        password = "wrong_password"
    )

    with pytest.raises(InvalidCredentialsError):
        await login_user.execute(payload)

    mock_user_repository.get_by_email.assert_awaited_once_with(
        "aman@mock.com"
    )
    mock_password_hasher.verify.assert_called_once_with(
        "wrong_password",
        sample_user.hashed_password
    )
    mock_token_service.create_access_token.assert_not_called()

async def test_login_user_preserves_admin_role(
    login_user: LoginUser,
    mock_user_repository: AsyncMock,
    mock_token_service: MagicMock,
) -> None:
    admin_user = User(
        id=uuid4(),
        email="admin@mock.com",
        full_name="Admin User",
        hashed_password="hashed_password",
        role=UserRole.ADMIN,
    )

    mock_user_repository.get_by_email.return_value = admin_user

    await login_user.execute(
        LoginUserInput(
            email="admin@mock.com",
            password="password",
        )
    )

    mock_user_repository.get_by_email.assert_awaited_once_with(
        "admin@mock.com"
    )

    mock_token_service.create_access_token.assert_called_once_with(
        admin_user.id,
        UserRole.ADMIN,
    )