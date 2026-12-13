from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.ports.user_repository import IUserRepository
from app.domain.entities.user import User, UserRole
from app.domain.exceptions.auth import DuplicateEmailError
from app.infrastructure.repositories.user_repository import PostgresUserRepository


@pytest.fixture
def user_repository(db_session: AsyncSession) -> PostgresUserRepository:
    """Provide a repository wired to the isolated test database."""
    return PostgresUserRepository(session=db_session)


def test_postgres_user_repository_implements_port(
    user_repository: PostgresUserRepository,
) -> None:
    assert isinstance(user_repository, IUserRepository)


async def test_create_and_get_by_id_persists_user(
    user_repository: PostgresUserRepository,
) -> None:
    user = User(
        id=uuid4(),
        email="aman@mock.com",
        full_name="Aman Anand",
        hashed_password="hashed_password",
        role=UserRole.USER,
    )

    created = await user_repository.create(user)
    fetched = await user_repository.get_by_id(user.id)

    assert isinstance(created, User)
    assert created == user

    assert isinstance(fetched, User)
    assert fetched.id == user.id
    assert fetched.email == user.email
    assert fetched.full_name == user.full_name
    assert fetched.hashed_password == user.hashed_password
    assert fetched.created_at == user.created_at
    assert fetched.role is UserRole.USER


async def test_get_by_email_returns_user_when_found(
    user_repository: PostgresUserRepository,
) -> None:
    user = User(
        id=uuid4(),
        email="admin@mock.com",
        full_name="Admin User",
        hashed_password="hashed_password",
        role=UserRole.ADMIN,
    )

    await user_repository.create(user)

    fetched = await user_repository.get_by_email(user.email)

    assert isinstance(fetched, User)
    assert fetched == user
    assert fetched.role is UserRole.ADMIN


async def test_get_by_email_and_id_return_none_when_missing(
    user_repository: PostgresUserRepository,
) -> None:
    assert await user_repository.get_by_email("missing@mock.com") is None
    assert await user_repository.get_by_id(uuid4()) is None


async def test_create_duplicate_email_raises_duplicate_email_error(
    user_repository: PostgresUserRepository,
) -> None:
    first = User(
        id=uuid4(),
        email="dup@mock.com",
        full_name="First User",
        hashed_password="hashed_password",
    )

    second = User(
        id=uuid4(),
        email="dup@mock.com",
        full_name="Second User",
        hashed_password="hashed_password",
    )

    await user_repository.create(first)

    with pytest.raises(DuplicateEmailError):
        await user_repository.create(second)

    # Verify session recovery and preservation of existing data.
    fetched = await user_repository.get_by_id(first.id)

    assert fetched == first
    assert await user_repository.get_by_id(second.id) is None


async def test_create_commits_user_to_database(
    user_repository: PostgresUserRepository,
    db_session: AsyncSession,
) -> None:
    user = User(
        id=uuid4(),
        email="persist@mock.com",
        full_name="Test User",
        hashed_password="hashed_password",
    )

    await user_repository.create(user)

    # Use a separate session to verify committed persistence.
    async with AsyncSession(bind=db_session.bind) as another_session:
        another_repository = PostgresUserRepository(another_session)
        fetched = await another_repository.get_by_id(user.id)

    assert fetched == user