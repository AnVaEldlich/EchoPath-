"""Curriculum tables. Written only by `echopath content sync`, from content/ (ADR 0007).

Rows are never deleted: progress points at their ids. Removed content gets `archived_at`.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from echopath.core.db import Base, TimestampMixin


class ArchivableMixin:
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DomainPack(ArchivableMixin, TimestampMixin, Base):
    __tablename__ = "domain_packs"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    subdomains: Mapped[list[str]] = mapped_column(JSONB)
    scenarios: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    vocabulary: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    # The area's placement test (content/placement/<id>.yaml), or None without one.
    placement: Mapped[dict[str, Any] | None] = mapped_column(JSONB)


class Stage(ArchivableMixin, TimestampMixin, Base):
    __tablename__ = "stages"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    position: Mapped[int] = mapped_column(Integer)
    track: Mapped[str] = mapped_column(String(2))
    level: Mapped[str] = mapped_column(String(3))
    title: Mapped[str] = mapped_column(String(120))
    target_hours: Mapped[int] = mapped_column(Integer)
    checkpoint_min_score: Mapped[float] = mapped_column(Float)
    planned_lessons: Mapped[int] = mapped_column(Integer)


class Unit(ArchivableMixin, TimestampMixin, Base):
    __tablename__ = "units"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    stage_id: Mapped[str] = mapped_column(ForeignKey("stages.id"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(120))
    domain_id: Mapped[str | None] = mapped_column(ForeignKey("domain_packs.id"))


class Lesson(ArchivableMixin, TimestampMixin, Base):
    __tablename__ = "lessons"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    unit_id: Mapped[str] = mapped_column(ForeignKey("units.id"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(120))
    kind: Mapped[str] = mapped_column(String(16))
    estimated_minutes: Mapped[int] = mapped_column(Integer)
    xp_reward: Mapped[int] = mapped_column(Integer)
    content_version: Mapped[str] = mapped_column(String(16))


class Exercise(ArchivableMixin, TimestampMixin, Base):
    __tablename__ = "exercises"

    id: Mapped[str] = mapped_column(String(110), primary_key=True)
    lesson_id: Mapped[str] = mapped_column(ForeignKey("lessons.id"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    type: Mapped[str] = mapped_column(String(40))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    media: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
