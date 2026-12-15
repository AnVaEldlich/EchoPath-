from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from echopath.core.db import Base, TimestampMixin
from echopath.core.ids import uuid7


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
    # Set by the placement test (or by skipping it): the stage position the path starts at.
    start_stage: Mapped[int | None] = mapped_column(Integer)
    placement_level: Mapped[str | None] = mapped_column(String(4))


class PlacementTest(TimestampMixin, Base):
    """One attempt at the placement test (ADR 0009)."""

    __tablename__ = "placement_tests"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16))  # in_progress | completed | skipped
    domain_id: Mapped[str] = mapped_column(ForeignKey("domain_packs.id"))
    bank_version: Mapped[str | None] = mapped_column(String(16))
    # Per item id: {"score": 0-1, "skipped": bool, "speaking_seconds": float}.
    answers: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    listening_score: Mapped[float | None] = mapped_column(Float)
    # A2 | B1 | B1+ | B2 | B2+ | C1; None when skipped.
    result_level: Mapped[str | None] = mapped_column(String(4))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    retake_after: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
