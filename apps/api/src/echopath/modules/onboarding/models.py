from uuid import UUID

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from echopath.core.db import Base, TimestampMixin


class LearnerProfile(TimestampMixin, Base):
    """What the learner wants to practise. Written only by the onboarding module."""

    __tablename__ = "learner_profiles"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    domain_id: Mapped[str] = mapped_column(ForeignKey("domain_packs.id"))
    subdomain: Mapped[str] = mapped_column(String(100))
    goal: Mapped[str | None] = mapped_column(String(200))
    target_level: Mapped[str] = mapped_column(String(2), default="C1")
    daily_goal_minutes: Mapped[int] = mapped_column(Integer)
