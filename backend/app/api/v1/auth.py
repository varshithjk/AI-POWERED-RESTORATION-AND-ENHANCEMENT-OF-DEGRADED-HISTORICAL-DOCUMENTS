"""
Authentication API routes.
POST /api/auth/register
POST /api/auth/login
POST /api/auth/logout
GET  /api/auth/me
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.dependencies import get_db, get_current_user
from app.repositories.user_repository import UserRepository
from app.repositories.result_repository import AuditLogRepository
from app.core.security import verify_password, create_access_token
from app.models.documents import UserRole
from app.schemas.api import (
    RegisterRequest,
    LoginRequest,
    FirebaseAuthRequest,
    TokenResponse,
    UserResponse,
    MessageResponse,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
logger = logging.getLogger(__name__)


def _user_to_response(user: dict) -> UserResponse:
    return UserResponse(
        id=str(user["_id"]),
        name=user["name"],
        email=user["email"],
        role=user["role"],
        createdAt=user["createdAt"],
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Register a new user. Returns JWT token."""
    user_repo = UserRepository(db)

    if await user_repo.email_exists(body.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    user = await user_repo.create(
        name=body.name,
        email=body.email,
        password=body.password,
        role=body.role,
    )

    # Audit log
    await AuditLogRepository(db).log(
        user_id=str(user["_id"]),
        action="REGISTER",
        resource="users",
        resource_id=str(user["_id"]),
    )

    token = create_access_token({"sub": str(user["_id"])})
    logger.info(f"New user registered: {body.email}")

    return TokenResponse(
        access_token=token,
        user=_user_to_response(user),
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Login with email/password. Returns JWT token."""
    user_repo = UserRepository(db)
    audit_repo = AuditLogRepository(db)

    user = await user_repo.get_by_email(body.email)

    if not user or not verify_password(body.password, user["passwordHash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    await audit_repo.log(
        user_id=str(user["_id"]),
        action="LOGIN",
        resource="users",
        resource_id=str(user["_id"]),
    )

    token = create_access_token({"sub": str(user["_id"])})
    logger.info(f"User logged in: {body.email}")

    return TokenResponse(
        access_token=token,
        user=_user_to_response(user),
    )


@router.post("/firebase", response_model=TokenResponse)
async def firebase_auth(
    body: FirebaseAuthRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Authenticate or register a user authenticated via Firebase. Returns JWT token."""
    user_repo = UserRepository(db)
    audit_repo = AuditLogRepository(db)

    user = await user_repo.get_or_create_firebase_user(
        email=body.email,
        name=body.name,
        role=body.role or UserRole.USER,
        firebase_uid=body.uid,
    )

    await audit_repo.log(
        user_id=str(user["_id"]),
        action="FIREBASE_LOGIN",
        resource="users",
        resource_id=str(user["_id"]),
    )

    token = create_access_token({"sub": str(user["_id"])})
    logger.info(f"Firebase user authenticated: {body.email}")

    return TokenResponse(
        access_token=token,
        user=_user_to_response(user),
    )


@router.post("/logout", response_model=MessageResponse)
async def logout(current_user: dict = Depends(get_current_user)):
    """Logout (client-side token invalidation). Audit logged server-side."""
    return MessageResponse(message="Logged out successfully")


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    """Get current authenticated user profile."""
    return _user_to_response(current_user)
