from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.ports.password_hasher import IPasswordHasher
from app.application.ports.token_service import ITokenService
from app.application.ports.user_repository import IUserRepository
from app.application.use_cases.login_user import LoginUser
from app.application.use_cases.register_user import RegisterUser
from app.domain.entities.user import User, UserRole
from app.domain.exceptions.auth import InvalidCredentialsError
from app.infrastructure.db.session import get_db_session
from app.infrastructure.repositories.user_repository import PostgresUserRepository
from app.infrastructure.security.password_hasher import Argon2PasswordHasher
from app.infrastructure.security.token_service import JWTTokenService

# auto_error=False ensures missing/non-Bearer headers return 401 instead of 403.
bearer_scheme = HTTPBearer(auto_error=False)


def get_user_repository(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> IUserRepository:
    """Provide the PostgreSQL user repository for the current request session."""
    return PostgresUserRepository(session)


def get_password_hasher() -> IPasswordHasher:
    """Provide the Argon2 password hasher."""
    return Argon2PasswordHasher()


def get_token_service() -> ITokenService:
    """Provide the JWT token service."""
    return JWTTokenService()


def get_register_user_use_case(
    user_repository: Annotated[IUserRepository, Depends(get_user_repository)],
    password_hasher: Annotated[IPasswordHasher, Depends(get_password_hasher)],
) -> RegisterUser:
    """Provide the RegisterUser use case."""
    return RegisterUser(
        user_repository=user_repository,
        password_hasher=password_hasher,
    )


def get_login_user_use_case(
    user_repository: Annotated[IUserRepository, Depends(get_user_repository)],
    password_hasher: Annotated[IPasswordHasher, Depends(get_password_hasher)],
    token_service: Annotated[ITokenService, Depends(get_token_service)],
) -> LoginUser:
    """Provide the LoginUser use case."""
    return LoginUser(
        user_repository=user_repository,
        password_hasher=password_hasher,
        token_service=token_service,
    )


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    token_service: Annotated[ITokenService, Depends(get_token_service)],
    user_repository: Annotated[IUserRepository, Depends(get_user_repository)],
) -> User:
    """Extract Bearer token, validate JWT, and return the authenticated user."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized

    try:
        payload = token_service.decode_access_token(credentials.credentials)
    except InvalidCredentialsError as exc:
        raise unauthorized from exc

    user = await user_repository.get_by_id(payload.user_id)
    if user is None:
        raise unauthorized

    return user


async def require_admin(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Ensure the authenticated user has the admin role."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required.",
        )
    return current_user