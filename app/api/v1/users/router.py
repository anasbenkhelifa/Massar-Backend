from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.deps import get_current_user, get_db
from app.api.v1.users.schemas import UserProfileResponse, UpdateProfileRequest
from app.models.user import User
from app.models.ai_job import AIJob

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserProfileResponse)
async def get_me(user: User = Depends(get_current_user)):
    """Get the authenticated user's profile."""
    return UserProfileResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        is_verified=user.is_verified,
        onboarding_complete=user.onboarding_complete,
        created_at=user.created_at.isoformat(),
    )


@router.patch("/me", response_model=UserProfileResponse)
async def update_me(
    body: UpdateProfileRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update profile fields (full_name, phone)."""
    if body.full_name:
        user.full_name = body.full_name
    if body.phone is not None:
        user.phone = body.phone
    await db.commit()
    await db.refresh(user)
    return UserProfileResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        is_verified=user.is_verified,
        onboarding_complete=user.onboarding_complete,
        created_at=user.created_at.isoformat(),
    )


@router.delete("/me", status_code=204)
async def delete_me(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Permanently delete the account and all associated data (GDPR)."""
    await db.delete(user)
    await db.commit()


@router.get("/me/results")
async def my_results(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all past AI result jobs for the current user."""
    result = await db.execute(
        select(AIJob)
        .where(AIJob.user_id == user.id, AIJob.parent_job_id == None)
        .order_by(AIJob.created_at.desc())
    )
    jobs = result.scalars().all()
    return [
        {
            "job_id": j.id,
            "status": j.status,
            "created_at": j.created_at.isoformat(),
            "completed_at": j.completed_at.isoformat() if j.completed_at else None,
        }
        for j in jobs
    ]
