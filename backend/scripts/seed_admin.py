import argparse
import asyncio
import os
from uuid import uuid4

from app.domain.entities.user import User, UserRole
from app.infrastructure.db.session import AsyncSessionLocal, engine
from app.infrastructure.repositories.user_repository import PostgresUserRepository
from app.infrastructure.security.password_hasher import Argon2PasswordHasher


async def seed_admin(email: str, full_name: str, password: str) -> None:
    """Create an initial admin user if one does not already exist."""
    normalized_email = email.strip().lower()
    normalized_name = full_name.strip()

    async with AsyncSessionLocal() as session:
        repo = PostgresUserRepository(session)
        existing = await repo.get_by_email(normalized_email)
        if existing is not None:
            print(f"Admin/user already exists for {normalized_email} (role={existing.role.value}).")
            return

        hasher = Argon2PasswordHasher()
        admin = User(
            id=uuid4(),
            email=normalized_email,
            full_name=normalized_name,
            hashed_password=hasher.hash(password),
            role=UserRole.ADMIN,
        )
        created = await repo.create(admin)
        print(f"Created admin user {created.email} (id={created.id}).")

    await engine.dispose()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seed an initial Admin user.")
    parser.add_argument(
        "--email",
        default=os.getenv("ADMIN_EMAIL"),
        required=os.getenv("ADMIN_EMAIL") is None,
        help="Admin email address (or set ADMIN_EMAIL).",
    )
    parser.add_argument(
        "--full-name",
        default=os.getenv("ADMIN_FULL_NAME", "Platform Admin"),
        help="Admin full name (or set ADMIN_FULL_NAME).",
    )
    parser.add_argument(
        "--password",
        default=os.getenv("ADMIN_PASSWORD"),
        required=os.getenv("ADMIN_PASSWORD") is None,
        help="Admin password (or set ADMIN_PASSWORD).",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    asyncio.run(seed_admin(args.email, args.full_name, args.password))