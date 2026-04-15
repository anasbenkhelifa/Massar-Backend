import uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy import String, JSON, DateTime, Integer, func, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base


def _session_expiry() -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=30)


class OnboardingSession(Base):
    __tablename__ = "onboarding_sessions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_token: Mapped[str] = mapped_column(String, unique=True, index=True, default=lambda: str(uuid.uuid4()))

    # Each step stored as JSON
    step_1_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # personal
    step_2_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # academic
    step_3_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # interests
    step_4_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # location
    step_5_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # preferences

    current_step: Mapped[int] = mapped_column(Integer, default=1)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_session_expiry
    )

    @property
    def completed_steps(self) -> list[int]:
        steps = []
        for i in range(1, 6):
            if getattr(self, f"step_{i}_data") is not None:
                steps.append(i)
        return steps

    @property
    def is_complete(self) -> bool:
        return len(self.completed_steps) == 5

    @property
    def is_expired(self) -> bool:
        return datetime.now(timezone.utc) > self.expires_at.replace(tzinfo=timezone.utc)
