"""
Authentication dependency injection for FastAPI routes.
"""
from typing import Optional
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.security import decode_token
from app.database.connection import get_async_db
from app.repositories.user_repository import UserRepository
from app.models.documents import UserRole

security = HTTPBearer(auto_error=False)


async def get_db() -> AsyncIOMotorDatabase:
    """FastAPI dependency: returns async MongoDB database."""
    return get_async_db()


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> dict:
    """
    FastAPI dependency: validates JWT and returns the current user dict.
    Raises 401 if token is invalid or user not found.
    Checks Authorization header first, then 'token' query param.
    """
    token = None
    if credentials:
        token = credentials.credentials
    if not token:
        token = request.query_params.get("token")

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        )

    payload = decode_token(token)

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing user identifier",
        )

    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    return user


async def require_admin(
    current_user: dict = Depends(get_current_user),
) -> dict:
    """FastAPI dependency: requires the current user to have ADMIN role."""
    if current_user.get("role") != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user


async def require_researcher_or_admin(
    current_user: dict = Depends(get_current_user),
) -> dict:
    """FastAPI dependency: requires RESEARCHER or ADMIN role."""
    if current_user.get("role") not in {UserRole.RESEARCHER.value, UserRole.ADMIN.value}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Researcher or Admin access required",
        )
    return current_user


# Aliases for consistent naming across route files
get_current_admin_user = require_admin
get_current_researcher_or_admin = require_researcher_or_admin
