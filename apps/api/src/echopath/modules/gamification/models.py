from datetime import date, datetime
from uuid import UUID

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from echopath.core.db import Base, TimestampMixin
from echopath.core.ids import uuid7
from echopath.modules.gamification.rules import STARTING_FREEZES


class DailyActivity(TimestampMixin, Base):
    """Practice of one learner on one local date (their time zone)."""

    __tablename__ = "daily_activity"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    local_date: Mapped[date] = mapped_column(Date, primary_key=True)
    speaking_seconds: Mapped[float] = mapped_column(Float, default=0)
    listening_seconds: Mapped[float] = mapped_column(Float, default=0)
    # Time credited to the daily goal: a completed lesson credits its estimated minutes.
    practice_seconds: Mapped[float] = mapped_column(Float, default=0)
    xp: Mapped[int] = mapped_column(Integer, default=0)
    lessons_completed: Mapped[int] = mapped_column(Integer, default=0)
    goal_met_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The lesson completion (`<lesson>#<run>`, as in the XP ledger) that crossed the goal.
    goal_met_ref: Mapped[str | None] = mapped_column(String(160))
    # A day without practice that a streak freeze covered.
    freeze_used: Mapped[bool] = mapped_column(default=False)


class Streak(TimestampMixin, Base):
    __tablename__ = "streaks"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    current_length: Mapped[int] = mapped_column(Integer, default=0)
    longest_length: Mapped[int] = mapped_column(Integer, default=0)
    last_active_date: Mapped[date | None] = mapped_column(Date)
    freezes_available: Mapped[int] = mapped_column(Integer, default=STARTING_FREEZES)


class XpEntry(TimestampMixin, Base):
    """Every XP gain with its reason. The total is always the sum of this ledger."""

    __tablename__ = "xp_ledger"
    __table_args__ = (UniqueConstraint("user_id", "reason", "source_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    amount: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(32))  # lesson_completed
    source_id: Mapped[str] = mapped_column(String(160))
