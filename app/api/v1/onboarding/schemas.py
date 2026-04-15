from __future__ import annotations
from typing import Literal, Optional
from pydantic import BaseModel, EmailStr, field_validator, model_validator


# ── Enums ──────────────────────────────────────────────────────────────────────
GenderEnum = Literal["male", "female", "prefer_not_to_say"]
BacStreamEnum = Literal["sciences", "lettres", "math", "technique", "gestion", "autre"]
BacMentionEnum = Literal["passable", "assez_bien", "bien", "tres_bien"]
WorkStyleEnum = Literal["solo", "team", "creative", "analytical", "hands_on", "research", "management"]
EnvironmentPrefEnum = Literal["office", "field", "lab", "remote", "hospital", "school", "outdoor"]
ShortTermGoalEnum = Literal["get_job", "continue_masters", "continue_phd", "start_business", "emigrate"]
SectorPrefEnum = Literal["public", "private", "both", "ngo"]
SalaryPriorityEnum = Literal["low", "medium", "high"]
TransportModeEnum = Literal["car", "bus", "train", "taxi", "walk", "motorcycle"]
WillingToRelocateEnum = Literal["no", "same_wilaya", "nearby_wilaya", "anywhere"]
UniTypeEnum = Literal["any", "university", "ecole", "institute", "grande_ecole"]
LanguageOfStudyEnum = Literal["arabic", "french", "english", "bilingual"]
LearningStyleEnum = Literal["visual", "auditory", "reading", "hands_on"]
ResourceLanguageEnum = Literal["arabic", "french", "english", "mixed"]


# ── Step 1: Personal ───────────────────────────────────────────────────────────
class Step1Request(BaseModel):
    full_name: str
    birth_year: int
    gender: GenderEnum
    wilaya_code: int
    commune_name: str
    email: EmailStr
    phone: Optional[str] = None
    password: Optional[str] = None  # only required on first submission

    @field_validator("wilaya_code")
    @classmethod
    def valid_wilaya(cls, v: int) -> int:
        if not 1 <= v <= 58:
            raise ValueError("wilaya_code must be between 1 and 58.")
        return v

    @field_validator("birth_year")
    @classmethod
    def valid_birth_year(cls, v: int) -> int:
        if not 1980 <= v <= 2015:
            raise ValueError("birth_year must be between 1980 and 2015.")
        return v


# ── Step 2: Academic ───────────────────────────────────────────────────────────
class Step2Request(BaseModel):
    bac_stream: BacStreamEnum
    bac_year: int
    bac_average: float
    bac_mention: BacMentionEnum
    strong_subjects: list[str] = []
    weak_subjects: list[str] = []
    currently_enrolled: bool
    current_major: Optional[str] = None
    current_year: Optional[int] = None
    extracurriculars: list[str] = []

    @field_validator("bac_average")
    @classmethod
    def valid_average(cls, v: float) -> float:
        if not 0 <= v <= 20:
            raise ValueError("bac_average must be between 0 and 20.")
        return v

    @model_validator(mode="after")
    def check_enrollment_fields(self) -> "Step2Request":
        if not self.currently_enrolled:
            self.current_major = None
            self.current_year = None
        return self


# ── Step 3: Interests ──────────────────────────────────────────────────────────
class Step3Request(BaseModel):
    domains: list[str]
    liked_activities: list[str] = []
    work_style: list[WorkStyleEnum]
    environment_pref: Optional[EnvironmentPrefEnum] = None
    short_term_goal: ShortTermGoalEnum
    sector_preference: Optional[SectorPrefEnum] = None
    salary_priority: Optional[SalaryPriorityEnum] = None
    extra_context: Optional[str] = None

    @field_validator("extra_context")
    @classmethod
    def max_length(cls, v: Optional[str]) -> Optional[str]:
        if v and len(v) > 500:
            raise ValueError("extra_context must be 500 characters or fewer.")
        return v


# ── Step 4: Location ──────────────────────────────────────────────────────────
class Step4Request(BaseModel):
    home_wilaya: int
    home_commune: str
    transport_modes: list[TransportModeEnum]
    max_commute_min: int
    has_personal_transport: bool
    willing_to_relocate: WillingToRelocateEnum
    prefers_housing: bool = False
    preferred_uni_type: UniTypeEnum = "any"
    preferred_language_of_study: LanguageOfStudyEnum = "french"

    @field_validator("transport_modes")
    @classmethod
    def at_least_one(cls, v: list) -> list:
        if not v:
            raise ValueError("At least one transport mode is required.")
        return v

    @field_validator("max_commute_min")
    @classmethod
    def valid_commute(cls, v: int) -> int:
        if not 10 <= v <= 180:
            raise ValueError("max_commute_min must be between 10 and 180.")
        return v


# ── Step 5: Preferences ───────────────────────────────────────────────────────
class Step5Request(BaseModel):
    study_hours_per_day: int
    learning_style: list[LearningStyleEnum] = []
    resource_language: ResourceLanguageEnum = "french"
    has_internet: bool = True
    can_afford_paid: bool = False
    biggest_concern: Optional[str] = None
    extra_notes: Optional[str] = None

    @field_validator("study_hours_per_day")
    @classmethod
    def valid_hours(cls, v: int) -> int:
        if not 1 <= v <= 12:
            raise ValueError("study_hours_per_day must be between 1 and 12.")
        return v

    @field_validator("biggest_concern")
    @classmethod
    def concern_max(cls, v: Optional[str]) -> Optional[str]:
        if v and len(v) > 300:
            raise ValueError("biggest_concern must be 300 characters or fewer.")
        return v

    @field_validator("extra_notes")
    @classmethod
    def notes_max(cls, v: Optional[str]) -> Optional[str]:
        if v and len(v) > 500:
            raise ValueError("extra_notes must be 500 characters or fewer.")
        return v


# ── Responses ─────────────────────────────────────────────────────────────────
class StepResponse(BaseModel):
    success: bool = True
    step: int
    next_step: Optional[int]
    session_token: str
    completed_steps: list[int]


class SessionStateResponse(BaseModel):
    session_token: str
    completed_steps: list[int]
    current_step: int
    is_complete: bool
    data: dict
