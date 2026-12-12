import pytest

from app.application.ports.password_hasher import IPasswordHasher
from app.infrastructure.security.password_hasher import Argon2PasswordHasher


@pytest.fixture
def password_hasher() -> Argon2PasswordHasher:
    """Provide a real Argon2PasswordHasher instance."""
    return Argon2PasswordHasher()


def test_argon2_password_hasher_implements_port(
    password_hasher: Argon2PasswordHasher,
) -> None:
    assert isinstance(password_hasher, IPasswordHasher)


def test_hash_returns_argon2_digest_not_plaintext(
    password_hasher: Argon2PasswordHasher,
) -> None:
    plain = "StrongPass123!"

    hashed = password_hasher.hash(plain)

    assert hashed != plain
    assert hashed.startswith("$argon2")


def test_hash_uses_unique_salt_per_call(
    password_hasher: Argon2PasswordHasher,
) -> None:
    plain = "StrongPass123!"

    first_hash = password_hasher.hash(plain)
    second_hash = password_hasher.hash(plain)

    assert first_hash != second_hash


def test_verify_returns_true_for_matching_password(
    password_hasher: Argon2PasswordHasher,
) -> None:
    plain = "StrongPass123!"
    hashed = password_hasher.hash(plain)

    assert password_hasher.verify(plain, hashed) is True


def test_verify_returns_false_for_wrong_password(
    password_hasher: Argon2PasswordHasher,
) -> None:
    hashed = password_hasher.hash("StrongPass123!")

    assert password_hasher.verify("WrongPass123!", hashed) is False