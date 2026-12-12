from uuid import UUID, uuid4
from app.application.use_cases import RegisterUserInput
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.ports.password_hasher import IPasswordHasher
from app.application.ports.user_repository import IUserRepository
from app.application.use_cases.register_user import RegisterUser
from app.domain.entities.user import  User, UserRole
from app.domain.exceptions.auth import DuplicateEmailError

@pytest.fixture
def mock_user_repository() -> AsyncMock:
    """Mocked IUserRepository port with sensible happy-path defaults."""
    repo = AsyncMock(spec=IUserRepository)
    repo.get_by_email.return_value = None
    repo.create.side_effect = lambda user: user
    return repo


@pytest.fixture
def mock_password_hasher() -> MagicMock:
    """Mocked IPasswordHasher port for deterministic password hashing."""
    hasher = MagicMock(spec=IPasswordHasher)
    hasher.hash.return_value = "hashed_password"
    return hasher


@pytest.fixture
def register_user(
    mock_user_repository: AsyncMock,
    mock_password_hasher: MagicMock,
) -> RegisterUser:
    """RegisterUser use case wired with mocked ports (System Under Test)."""
    return RegisterUser(
        user_repository=mock_user_repository,
        password_hasher=mock_password_hasher,
    )

async def test_register_user_creates_user_with_hashed_password_and_default_role(
    register_user: RegisterUser,
    mock_user_repository: AsyncMock,
    mock_password_hasher: MagicMock,
) -> None:
    payload = RegisterUserInput(
        email= "aman@mock.com",
        full_name= "Aman Anand",
        password= "password",
    )

    created_user = await register_user.execute(payload)

    assert isinstance(created_user.id, UUID)
    assert created_user.email == payload.email
    assert created_user.full_name == payload.full_name
    assert created_user.hashed_password == "hashed_password"
    assert created_user.role == UserRole.USER

    mock_user_repository.get_by_email.assert_awaited_once_with(payload.email)
    mock_password_hasher.hash.assert_called_once_with(payload.password)
    mock_user_repository.create.assert_awaited_once_with(created_user)

async def test_register_user_normalizes_email_and_strips_full_name(
    register_user : RegisterUser,
    mock_user_repository: AsyncMock
) -> None :
    payload = RegisterUserInput(
        email="  Aman@Mock.COM  ",
        full_name="  Aman Anand  ",
        password="password",
    )

    created_user = await register_user.execute(payload)

    assert created_user.email == "aman@mock.com"
    assert created_user.full_name == "Aman Anand"

    mock_user_repository.get_by_email.assert_awaited_once_with("aman@mock.com")

async def test_register_user_raises_duplicate_email_error_when_email_exists(
    register_user: RegisterUser,
    mock_user_repository: AsyncMock,
    mock_password_hasher: MagicMock,
) -> None:
    mock_user_repository.get_by_email.return_value = User(
        id=uuid4(),
        email="aman@mock.com",
        full_name="Mock name",
        hashed_password="mock password",
    )

    payload = RegisterUserInput(
        email="Aman@mock.com",
        full_name="Aman Anand",
        password="password",
    )

    with pytest.raises(DuplicateEmailError):
        await register_user.execute(payload)

    mock_user_repository.get_by_email.assert_awaited_once_with(
        "aman@mock.com"
    )
    mock_password_hasher.hash.assert_not_called()
    mock_user_repository.create.assert_not_awaited()