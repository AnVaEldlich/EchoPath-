from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class AccountExportOut(BaseModel):
    """Everything kept about the learner, one section per module. Audio comes as links."""

    format_version: Literal[1] = 1
    exported_at: datetime
    account: dict[str, Any]
    onboarding: dict[str, Any] = Field(description="Profile and placement tests")
    learning: dict[str, Any] = Field(description="Lesson and stage progress, every answer")
    gamification: dict[str, Any] = Field(description="Streak, practised days and XP")
    recordings: dict[str, Any] = Field(description="Recordings with short-lived download links")
