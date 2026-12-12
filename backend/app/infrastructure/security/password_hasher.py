from app.application.ports.password_hasher import IPasswordHasher


class Argon2PasswordHasher(IPasswordHasher):

    def hash(self, password: str) -> str:
        raise NotImplementedError

    def verify(self, plain_password: str, hashed_password: str) -> bool:
        raise NotImplementedError