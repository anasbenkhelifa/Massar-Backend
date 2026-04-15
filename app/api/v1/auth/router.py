from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import JWTError

from app.api.deps import get_current_user
from app.api.v1.auth.schemas import (
    RegisterRequest, LoginRequest, TokenResponse,
    RefreshRequest, ForgotPasswordRequest, ResetPasswordRequest, MessageResponse
)
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from app.core.exceptions import EmailAlreadyExists, InvalidCredentials, TokenExpired, AuthRequired
from app.db.session import get_db
from app.models.user import User
from app.models.onboarding_session import OnboardingSession

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """Create a new account. Returns tokens + a session_token for onboarding."""
    # Check duplicate email
    existing = await db.execute(select(User).where(User.email == body.email))
    if existing.scalar_one_or_none():
        raise EmailAlreadyExists()

    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        full_name=body.full_name,
        phone=body.phone,
    )
    db.add(user)
    await db.flush()  # get user.id

    # Create onboarding session immediately
    session = OnboardingSession(user_id=user.id)
    db.add(session)
    await db.commit()
    await db.refresh(user)
    await db.refresh(session)

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
        session_token=session.session_token,
    )


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Login with email + password."""
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(body.password, user.password_hash):
        raise InvalidCredentials()

    # Fetch latest onboarding session token if exists
    sess_result = await db.execute(
        select(OnboardingSession)
        .where(OnboardingSession.user_id == user.id)
        .order_by(OnboardingSession.created_at.desc())
    )
    session = sess_result.scalar_one_or_none()

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
        session_token=session.session_token if session else None,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Exchange a refresh token for a new access token."""
    try:
        payload = decode_token(body.refresh_token)
        if payload.get("type") != "refresh":
            raise AuthRequired()
        user_id: str = payload.get("sub")
    except JWTError:
        raise TokenExpired()

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise AuthRequired()

    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post("/logout", response_model=MessageResponse)
async def logout(user: User = Depends(get_current_user)):
    """Logout — client should delete tokens from storage."""
    # In a full implementation, add refresh token to a blocklist in Redis
    return MessageResponse(message="Logged out successfully.")


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(body: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    """Send password reset email. Always returns 200 to prevent email enumeration."""
    # TODO: generate reset token, store in DB, send email via SMTP
    return MessageResponse(message="If an account with that email exists, a reset link has been sent.")


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(body: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    """Reset password using a token from the reset email."""
    # TODO: validate reset token from DB, update password_hash
    return MessageResponse(message="Password reset successfully. Please log in.")
