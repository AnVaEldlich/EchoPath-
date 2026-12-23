from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from echopath.core.db import Base, TimestampMixin
from echopath.core.ids import uuid7


class UserStatus(StrEnum):
    PENDING_PLACEMENT = "pending_placement"
    ACTIVE = "active"
    NOT_ADMITTED = "not_admitted"
    DELETED = "deleted"


class UserRole(StrEnum):
    LEARNER = "learner"
    # Sees every stage with every lesson open, to build and check content (ADR 0015).
    # Only `echopath users set-role` grants it; no endpoint can.
    ADMIN = "admin"


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(80))
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    # A time zone change waits for the next local day so it cannot break or gift a streak.
    pending_timezone: Mapped[str | None] = mapped_column(String(64))
    pending_timezone_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    explanation_language: Mapped[str] = mapped_column(String(2), default="en")
    status: Mapped[str] = mapped_column(String(32), default=UserStatus.PENDING_PLACEMENT)
    role: Mapped[str] = mapped_column(
        String(16), default=UserRole.LEARNER, server_default=UserRole.LEARNER.value
    )
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Object key of the profile photo; the version changes with each upload so browsers refetch.
    avatar_key: Mapped[str | None] = mapped_column(String(255))
    avatar_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RefreshToken(TimestampMixin, Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    family_id: Mapped[UUID] = mapped_column(index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
