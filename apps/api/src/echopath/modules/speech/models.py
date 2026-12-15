from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from echopath.core.db import Base, TimestampMixin
from echopath.core.ids import uuid7


class UploadStatus(StrEnum):
    UPLOADING = "uploading"
    UPLOADED = "uploaded"


class RecordingKind(StrEnum):
    ATTEMPT = "attempt"  # a spoken exercise inside a lesson


class Recording(TimestampMixin, Base):
    __tablename__ = "recordings"
    __table_args__ = (Index("ix_recordings_user_id_id", "user_id", "id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(32), default=RecordingKind.ATTEMPT)
    storage_key: Mapped[str] = mapped_column(String(255), unique=True)
    mime_type: Mapped[str] = mapped_column(String(64))
    duration_seconds: Mapped[float] = mapped_column(Float)
    size_bytes: Mapped[int] = mapped_column(Integer)
    upload_status: Mapped[str] = mapped_column(String(16), default=UploadStatus.UPLOADING)
    # What the learner was practising, kept as plain text so the list still reads after the
    # content changes. The ids are not foreign keys: `speech` does not own the curriculum.
    title: Mapped[str] = mapped_column(String(200))
    prompt: Mapped[str | None] = mapped_column(String(300))
    exercise_type: Mapped[str | None] = mapped_column(String(64))
    lesson_id: Mapped[str | None] = mapped_column(String(120))
    exercise_id: Mapped[str | None] = mapped_column(String(120))
    retain_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
