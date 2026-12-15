from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class UploadIn(BaseModel):
    mime_type: str = Field(min_length=3, max_length=100, examples=["audio/webm;codecs=opus"])
    size_bytes: int = Field(gt=0)
    duration_seconds: float = Field(gt=0)
    exercise_id: str | None = Field(default=None, max_length=120)


class UploadOut(BaseModel):
    """Send the file to `upload_url` with a PUT and these headers, then call `complete`."""

    recording_id: UUID
    upload_url: str
    headers: dict[str, str]


class RecordingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kind: str
    title: str
    prompt: str | None
    exercise_type: str | None
    mime_type: str
    duration_seconds: float
    size_bytes: int
    created_at: datetime
    retain_until: datetime | None


class RecordingPage(BaseModel):
    items: list[RecordingOut]
    next_cursor: UUID | None = Field(
        default=None, description="Pass it as `cursor` to get the next page."
    )


class RecordingUrlOut(BaseModel):
    url: str
    expires_in: int
    filename: str
