import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import JWTError
import asyncio

from app.core.security import decode_token
from app.db.session import get_db, AsyncSessionLocal
from app.models.ai_job import AIJob, AIJobResult
from app.models.user import User

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/ai/{job_id}")
async def ws_ai_result(
    websocket: WebSocket,
    job_id: str,
    token: str = Query(..., description="JWT access token"),
):
    """
    WebSocket endpoint for real-time streaming of AI results.
    Connect with: ws://host/ws/ai/{job_id}?token=<access_token>

    Server pushes a message each time a module completes.
    Connection closes when all modules are done or an error occurs.
    """
    # Validate token before accepting
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            await websocket.close(code=4001)
            return
        user_id = payload.get("sub")
    except JWTError:
        await websocket.close(code=4001)
        return

    await websocket.accept()

    try:
        async with AsyncSessionLocal() as db:
            # Verify job belongs to user
            result = await db.execute(
                select(AIJob).where(AIJob.id == job_id, AIJob.user_id == user_id)
            )
            job = result.scalar_one_or_none()
            if not job:
                await websocket.send_text(json.dumps({"event": "error", "message": "Job not found"}))
                await websocket.close(code=4004)
                return

            sent_modules = set()
            max_polls = 120  # 2 minutes max

            for _ in range(max_polls):
                # Fetch current module statuses
                mod_result = await db.execute(
                    select(AIJobResult).where(AIJobResult.job_id == job_id)
                )
                modules = mod_result.scalars().all()

                for mod in modules:
                    if mod.status == "complete" and mod.module not in sent_modules:
                        sent_modules.add(mod.module)
                        remaining = [m.module for m in modules if m.status != "complete"]
                        await websocket.send_text(json.dumps({
                            "event": "module_complete",
                            "module": mod.module,
                            "data": mod.result,
                            "remaining_modules": remaining,
                        }))

                # Check if all done
                await db.refresh(job)
                if job.status in ("complete", "failed"):
                    await websocket.send_text(json.dumps({
                        "event": "pipeline_complete" if job.status == "complete" else "pipeline_failed",
                        "job_id": job_id,
                    }))
                    break

                await asyncio.sleep(1)

    except WebSocketDisconnect:
        pass
