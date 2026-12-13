from fastapi import Depends

from app.domain.entities.user import User


async def get_current_user() -> User:
    """Extract Bearer token, validate JWT, and return the authenticated user."""
    raise NotImplementedError


async def require_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """Ensure the authenticated user has the admin role."""
    raise NotImplementedError