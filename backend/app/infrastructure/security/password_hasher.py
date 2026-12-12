from pwdlib import PasswordHash

from app.application.ports.password_hasher import IPasswordHasher


class Argon2PasswordHasher(IPasswordHasher):
    """Argon2id password hasher backed by pwdlib."""

    def __init__(self) -> None:
        # PasswordHash.recommended() selects Argon2id with secure defaults.
        self._hasher = PasswordHash.recommended()

    def hash(self, plain_password: str) -> str:
        """Hash a plain-text password into an Argon2id digest."""
        return self._hasher.hash(plain_password)

    def verify(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a plain-text password against a stored Argon2id digest."""
        return self._hasher.verify(plain_password, hashed_password)