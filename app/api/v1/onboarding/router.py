from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.deps import get_current_user, get_db
from app.api.v1.onboarding.schemas import (
    Step1Request, Step2Request, Step3Request, Step4Request, Step5Request,
    StepResponse, SessionStateResponse
)
from app.core.exceptions import SessionNotFound, SessionExpired
from app.models.user import User
from app.models.onboarding_session import OnboardingSession

router = APIRouter(prefix="/onboarding", tags=["Onboarding"])


async def _get_session(user: User, db: AsyncSession) -> OnboardingSession:
    result = await db.execute(
        select(OnboardingSession)
        .where(OnboardingSession.user_id == user.id)
        .order_by(OnboardingSession.created_at.desc())
    )
    session = result.scalar_one_or_none()
    if not session:
        raise SessionNotFound()
    if session.is_expired:
        raise SessionExpired()
    return session


def _step_response(session: OnboardingSession, step: int) -> StepResponse:
    next_step = step + 1 if step < 5 else None
    return StepResponse(
        step=step,
        next_step=next_step,
        session_token=session.session_token,
        completed_steps=session.completed_steps,
    )


@router.get("/session", response_model=SessionStateResponse)
async def get_session(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return the current onboarding session state — used on app open to resume."""
    session = await _get_session(user, db)
    data = {}
    for i in range(1, 6):
        step_data = getattr(session, f"step_{i}_data")
        if step_data:
            key = ["personal", "academic", "interests", "location", "preferences"][i - 1]
            data[key] = step_data

    return SessionStateResponse(
        session_token=session.session_token,
        completed_steps=session.completed_steps,
        current_step=session.current_step,
        is_complete=session.is_complete,
        data=data,
    )


@router.get("/session/status")
async def session_status(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Quick check — which steps are complete."""
    session = await _get_session(user, db)
    return {
        "completed_steps": session.completed_steps,
        "is_complete": session.is_complete,
        "current_step": session.current_step,
    }


@router.post("/step/1", response_model=StepResponse)
async def step_1(
    body: Step1Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Save personal info. Always available as step 1."""
    session = await _get_session(user, db)
    session.step_1_data = body.model_dump()
    session.current_step = max(session.current_step, 2)

    # Update user full_name and phone from step 1 if provided
    user.full_name = body.full_name
    if body.phone:
        user.phone = body.phone

    await db.commit()
    await db.refresh(session)
    return _step_response(session, 1)


@router.post("/step/2", response_model=StepResponse)
async def step_2(
    body: Step2Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Save academic background."""
    session = await _get_session(user, db)
    session.step_2_data = body.model_dump()
    session.current_step = max(session.current_step, 3)
    await db.commit()
    await db.refresh(session)
    return _step_response(session, 2)


@router.post("/step/3", response_model=StepResponse)
async def step_3(
    body: Step3Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Save interests and goals."""
    session = await _get_session(user, db)
    session.step_3_data = body.model_dump()
    session.current_step = max(session.current_step, 4)
    await db.commit()
    await db.refresh(session)
    return _step_response(session, 3)


@router.post("/step/4", response_model=StepResponse)
async def step_4(
    body: Step4Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Save location and commute preferences."""
    session = await _get_session(user, db)
    session.step_4_data = body.model_dump()
    session.current_step = max(session.current_step, 5)
    await db.commit()
    await db.refresh(session)
    return _step_response(session, 4)


@router.post("/step/5", response_model=StepResponse)
async def step_5(
    body: Step5Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Save study habits and resource preferences. After this, trigger /ai/process."""
    session = await _get_session(user, db)
    session.step_5_data = body.model_dump()
    session.current_step = 5

    # Mark onboarding complete on user
    if session.is_complete:
        user.onboarding_complete = True

    await db.commit()
    await db.refresh(session)
    return _step_response(session, 5)
