from typing import Optional, Any
from pydantic import BaseModel


class ProcessRequest(BaseModel):
    session_token: Optional[str] = None  # optional — BE derives from auth


class ProcessResponse(BaseModel):
    job_id: str
    status: str = "queued"
    estimated_seconds: int = 30
    modules: list[str] = ["major_suggestion", "travel_times", "internships", "resources", "study_plan"]


class ModuleResult(BaseModel):
    status: str  # pending | processing | complete | failed
    data: Optional[Any] = None


class JobResultResponse(BaseModel):
    job_id: str
    status: str
    modules: dict[str, ModuleResult]
    created_at: str
    completed_at: Optional[str] = None


class RefineRequest(BaseModel):
    job_id: str
    delta: dict[str, Any]
    modules_to_rerun: list[str]


class RefineResponse(BaseModel):
    job_id: str
    parent_job_id: str
    status: str = "queued"
    modules_to_rerun: list[str]
