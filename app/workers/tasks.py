"""
Celery tasks — one per AI module, all dispatched in parallel after onboarding step 5.

Each task:
1. Receives job_id + full profile snapshot
2. Updates ai_job_results.status to 'processing'
3. Calls the relevant AI service module
4. Writes result back to DB and updates status to 'complete' or 'failed'
5. Checks if all modules are done → updates ai_jobs.status to 'complete'
"""
import asyncio
from datetime import datetime, timezone
from celery import shared_task

from app.workers.celery_app import celery_app
from app.services.ai import modules as ai_modules
from app.services.travel_service import calculate_travel_times


def _run_async(coro):
    """Run an async function from a Celery sync task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


async def _update_module_status(job_id: str, module: str, status: str, result: dict | None = None):
    """Update a module result row in the DB via async session."""
    from sqlalchemy import select, update
    from app.db.session import AsyncSessionLocal
    from app.models.ai_job import AIJobResult, AIJob, JobStatus, ModuleStatus

    async with AsyncSessionLocal() as db:
        now = datetime.now(timezone.utc)

        # Update module result
        await db.execute(
            update(AIJobResult)
            .where(AIJobResult.job_id == job_id, AIJobResult.module == module)
            .values(
                status=status,
                result=result,
                completed_at=now if status in (ModuleStatus.COMPLETE, ModuleStatus.FAILED) else None,
            )
        )

        # Check if all modules are done
        all_results = await db.execute(
            select(AIJobResult).where(AIJobResult.job_id == job_id)
        )
        rows = all_results.scalars().all()
        all_done = all(r.status in (ModuleStatus.COMPLETE, ModuleStatus.FAILED) for r in rows)
        any_failed = any(r.status == ModuleStatus.FAILED for r in rows)

        if all_done:
            job_status = JobStatus.FAILED if any_failed else JobStatus.COMPLETE
            await db.execute(
                update(AIJob)
                .where(AIJob.id == job_id)
                .values(status=job_status, completed_at=now)
            )

        await db.commit()


@celery_app.task(name="tasks.major_suggestion", bind=True, max_retries=2)
def task_major_suggestion(self, job_id: str, profile: dict):
    """Generate top 3 major recommendations using Gemini."""
    try:
        _run_async(_update_module_status(job_id, "major_suggestion", "processing"))
        result = _run_async(ai_modules.run_major_suggestion(job_id, profile))
        _run_async(_update_module_status(job_id, "major_suggestion", "complete", result))
    except Exception as exc:
        _run_async(_update_module_status(job_id, "major_suggestion", "failed", {"error": str(exc)}))
        raise self.retry(exc=exc, countdown=10)


@celery_app.task(name="tasks.travel_times", bind=True, max_retries=2)
def task_travel_times(self, job_id: str, profile: dict):
    """Calculate travel times from home to nearby universities via ORS."""
    try:
        _run_async(_update_module_status(job_id, "travel_times", "processing"))
        result = _run_async(calculate_travel_times(profile))
        _run_async(_update_module_status(job_id, "travel_times", "complete", result))
    except Exception as exc:
        _run_async(_update_module_status(job_id, "travel_times", "failed", {"error": str(exc)}))
        raise self.retry(exc=exc, countdown=10)


@celery_app.task(name="tasks.internships", bind=True, max_retries=2)
def task_internships(self, job_id: str, profile: dict):
    """Find nearby internship opportunities."""
    try:
        _run_async(_update_module_status(job_id, "internships", "processing"))
        result = _run_async(ai_modules.run_internships(job_id, profile))
        _run_async(_update_module_status(job_id, "internships", "complete", result))
    except Exception as exc:
        _run_async(_update_module_status(job_id, "internships", "failed", {"error": str(exc)}))
        raise self.retry(exc=exc, countdown=10)


@celery_app.task(name="tasks.resources", bind=True, max_retries=2)
def task_resources(self, job_id: str, profile: dict):
    """Curate learning resources filtered by language and budget."""
    try:
        _run_async(_update_module_status(job_id, "resources", "processing"))
        result = _run_async(ai_modules.run_resources(job_id, profile))
        _run_async(_update_module_status(job_id, "resources", "complete", result))
    except Exception as exc:
        _run_async(_update_module_status(job_id, "resources", "failed", {"error": str(exc)}))
        raise self.retry(exc=exc, countdown=10)


@celery_app.task(name="tasks.study_plan", bind=True, max_retries=2)
def task_study_plan(self, job_id: str, profile: dict):
    """Generate a semester-by-semester study plan."""
    try:
        _run_async(_update_module_status(job_id, "study_plan", "processing"))
        result = _run_async(ai_modules.run_study_plan(job_id, profile))
        _run_async(_update_module_status(job_id, "study_plan", "complete", result))
    except Exception as exc:
        _run_async(_update_module_status(job_id, "study_plan", "failed", {"error": str(exc)}))
        raise self.retry(exc=exc, countdown=10)


def dispatch_all_modules(job_id: str, profile: dict):
    """
    Dispatch all 5 AI tasks in parallel.
    Called from the /ai/process endpoint after creating the job record.
    """
    task_major_suggestion.apply_async(args=[job_id, profile], queue="massar")
    task_travel_times.apply_async(args=[job_id, profile], queue="massar")
    task_internships.apply_async(args=[job_id, profile], queue="massar")
    task_resources.apply_async(args=[job_id, profile], queue="massar")
    task_study_plan.apply_async(args=[job_id, profile], queue="massar")


def dispatch_selected_modules(job_id: str, profile: dict, modules: list[str]):
    """Dispatch only specified modules — used by the /ai/refine endpoint."""
    task_map = {
        "major_suggestion": task_major_suggestion,
        "travel_times": task_travel_times,
        "internships": task_internships,
        "resources": task_resources,
        "study_plan": task_study_plan,
    }
    for module_name in modules:
        if module_name in task_map:
            task_map[module_name].apply_async(args=[job_id, profile], queue="massar")
