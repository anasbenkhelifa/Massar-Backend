import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.deps import get_current_user, get_db
from app.api.v1.ai.schemas import (
    ProcessRequest, ProcessResponse, JobResultResponse, ModuleResult,
    RefineRequest, RefineResponse
)
from app.core.exceptions import SessionNotFound, OnboardingIncomplete, JobNotFound
from app.models.user import User
from app.models.onboarding_session import OnboardingSession
from app.models.ai_job import AIJob, AIJobResult, JobStatus, ModuleStatus

router = APIRouter(prefix="/ai", tags=["AI Processing"])

MODULES = ["major_suggestion", "travel_times", "internships", "resources", "study_plan"]


async def _get_complete_session(user: User, db: AsyncSession) -> OnboardingSession:
    result = await db.execute(
        select(OnboardingSession)
        .where(OnboardingSession.user_id == user.id)
        .order_by(OnboardingSession.created_at.desc())
    )
    session = result.scalar_one_or_none()
    if not session:
        raise SessionNotFound()
    if not session.is_complete:
        raise OnboardingIncomplete()
    return session


def _build_profile_snapshot(session: OnboardingSession) -> dict:
    """Merge all 5 steps into a single profile dict for the AI pipeline."""
    return {
        "personal": session.step_1_data or {},
        "academic": session.step_2_data or {},
        "interests": session.step_3_data or {},
        "location": session.step_4_data or {},
        "preferences": session.step_5_data or {},
    }


@router.post("/process", response_model=ProcessResponse, status_code=202)
async def trigger_ai_process(
    body: ProcessRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Trigger the full AI pipeline after onboarding step 5.
    Returns a job_id immediately — the pipeline runs asynchronously.
    Frontend should poll GET /ai/result/{job_id} or subscribe via WebSocket.
    """
    session = await _get_complete_session(user, db)
    snapshot = _build_profile_snapshot(session)

    # Create the job record
    job = AIJob(
        user_id=user.id,
        session_id=session.id,
        status=JobStatus.QUEUED,
        profile_snapshot=snapshot,
    )
    db.add(job)
    await db.flush()

    # Create a pending result row for each module
    for module in MODULES:
        db.add(AIJobResult(job_id=job.id, module=module, status=ModuleStatus.PENDING))

    await db.commit()
    await db.refresh(job)

    # Dispatch 5 parallel Celery tasks
    from app.workers.tasks import dispatch_all_modules
    dispatch_all_modules(job.id, snapshot)

    return ProcessResponse(job_id=job.id)


@router.get("/result/{job_id}", response_model=JobResultResponse)
async def get_result(
    job_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Poll AI job status. Frontend calls this every 2–3s until status == 'complete'.
    Each module appears as it finishes — frontend renders cards progressively.
    """
    result = await db.execute(
        select(AIJob).where(AIJob.id == job_id, AIJob.user_id == user.id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise JobNotFound()

    module_results_rows = await db.execute(
        select(AIJobResult).where(AIJobResult.job_id == job_id)
    )
    module_rows = module_results_rows.scalars().all()

    modules_out: dict[str, ModuleResult] = {}
    for row in module_rows:
        modules_out[row.module] = ModuleResult(status=row.status, data=row.result)

    return JobResultResponse(
        job_id=job.id,
        status=job.status,
        modules=modules_out,
        created_at=job.created_at.isoformat(),
        completed_at=job.completed_at.isoformat() if job.completed_at else None,
    )


@router.post("/refine", response_model=RefineResponse, status_code=202)
async def refine(
    body: RefineRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Re-run specific AI modules with updated fields.
    Accepts a delta object and a list of modules to re-run.
    Does NOT re-run the full pipeline.
    """
    # Verify parent job belongs to user
    parent_result = await db.execute(
        select(AIJob).where(AIJob.id == body.job_id, AIJob.user_id == user.id)
    )
    parent_job = parent_result.scalar_one_or_none()
    if not parent_job:
        raise JobNotFound()

    # Merge delta into parent snapshot
    merged_snapshot = dict(parent_job.profile_snapshot or {})
    # Apply flat delta onto the nested structure
    for key, value in body.delta.items():
        for section in merged_snapshot:
            if key in merged_snapshot[section]:
                merged_snapshot[section][key] = value
                break

    # Create new job as a refinement
    new_job = AIJob(
        user_id=user.id,
        session_id=parent_job.session_id,
        parent_job_id=parent_job.id,
        status=JobStatus.QUEUED,
        profile_snapshot=merged_snapshot,
    )
    db.add(new_job)
    await db.flush()

    for module in body.modules_to_rerun:
        db.add(AIJobResult(job_id=new_job.id, module=module, status=ModuleStatus.PENDING))

    await db.commit()
    await db.refresh(new_job)

    # Dispatch only the requested modules
    from app.workers.tasks import dispatch_selected_modules
    dispatch_selected_modules(new_job.id, merged_snapshot, body.modules_to_rerun)

    return RefineResponse(
        job_id=new_job.id,
        parent_job_id=parent_job.id,
        modules_to_rerun=body.modules_to_rerun,
    )


@router.get("/jobs")
async def list_jobs(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all past AI jobs for the current user."""
    result = await db.execute(
        select(AIJob)
        .where(AIJob.user_id == user.id)
        .order_by(AIJob.created_at.desc())
    )
    jobs = result.scalars().all()
    return [
        {
            "job_id": j.id,
            "status": j.status,
            "parent_job_id": j.parent_job_id,
            "created_at": j.created_at.isoformat(),
            "completed_at": j.completed_at.isoformat() if j.completed_at else None,
        }
        for j in jobs
    ]
