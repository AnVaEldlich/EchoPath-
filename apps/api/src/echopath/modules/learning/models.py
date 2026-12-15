from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from echopath.core.db import Base, TimestampMixin
from echopath.core.ids import uuid7


class LessonProgress(TimestampMixin, Base):
    __tablename__ = "lesson_progress"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id"), primary_key=True)
    status: Mapped[str] = mapped_column(String(16))  # in_progress | completed
    # Position of the next exercise to show (0 = start).
    current_exercise_index: Mapped[int] = mapped_column(Integer, default=0)
    best_score: Mapped[float | None] = mapped_column(Float)
    last_score: Mapped[float | None] = mapped_column(Float)
    times_completed: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    first_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ExerciseAttempt(TimestampMixin, Base):
    __tablename__ = "exercise_attempts"
    __table_args__ = (UniqueConstraint("user_id", "client_attempt_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    client_attempt_id: Mapped[UUID]
    exercise_id: Mapped[str] = mapped_column(ForeignKey("exercises.id"))
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id"))
    # 1 for the first time through the lesson, 2 for the first replay, and so on.
    run: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    answer: Mapped[dict[str, Any]] = mapped_column(JSONB)
    score: Mapped[float] = mapped_column(Float)
    correct: Mapped[bool]
    feedback: Mapped[dict[str, Any]] = mapped_column(JSONB)
    speaking_seconds: Mapped[float] = mapped_column(Float, default=0)
    listening_seconds: Mapped[float] = mapped_column(Float, default=0)


class StageProgress(TimestampMixin, Base):
    __tablename__ = "stage_progress"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    stage_id: Mapped[str] = mapped_column(ForeignKey("stages.id"), primary_key=True)
    speaking_seconds: Mapped[float] = mapped_column(Float, default=0)
    listening_seconds: Mapped[float] = mapped_column(Float, default=0)
    checkpoint_passed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
