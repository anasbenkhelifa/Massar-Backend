"""
Import all models here so Alembic can auto-detect them.
"""
from app.db.base import Base  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.onboarding_session import OnboardingSession  # noqa: F401
from app.models.ai_job import AIJob, AIJobResult  # noqa: F401
from app.models.chat import ChatConversation, ChatMessage  # noqa: F401
