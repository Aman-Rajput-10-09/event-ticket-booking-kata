from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.ports.user_repository import IUserRepository
from app.domain.entities.user import User, UserRole
from app.domain.exceptions.auth import DuplicateEmailError
from app.infrastructure.db.models.user import UserModel


class PostgresUserRepository(IUserRepository):

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _to_entity(model: UserModel) -> User:
        
        return User(
            id = model.id,
            full_name= model.full_name,
            email = model.email,
            hashed_password = model.hashed_password,
            role = UserRole(model.role),
            created_at = model.created_at,
        )

    async def get_by_email(self, email: str) -> User | None:
        
        statement = select(UserModel).where(UserModel.email == email)
        result = await self._session.execute(statement)
        model = result.scalar_one_or_none()

        return self._to_entity(model) if model else None

    async def get_by_id(self, user_id: UUID) -> User | None:
        
        model = await self._session.get(UserModel, user_id)
        return self._to_entity(model) if model is not None else None

    async def create(self, user: User) -> User:

        model = UserModel(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            hashed_password=user.hashed_password,
            role=user.role.value,
            created_at=user.created_at,
        )

        try:
            self._session.add(model)
            await self._session.commit()
            await self._session.refresh(model)

        except IntegrityError as exc:
            await self._session.rollback()

            cause = exc.orig.__cause__

            if getattr(cause, "constraint_name", None) == "ix_users_email":
                raise DuplicateEmailError() from exc

            raise

        return self._to_entity(model)