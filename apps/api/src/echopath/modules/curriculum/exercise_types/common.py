from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field


class PayloadModel(BaseModel):
    """Base for exercise payloads: unknown keys are typos, so they are rejected."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    # Answer keys the learner must not receive (grading happens on the server).
    HIDDEN_FIELDS: ClassVar[frozenset[str]] = frozenset()


class AudioSpec(PayloadModel):
    """Audio declared as text + voice; `echopath content tts` renders it later."""

    text: str = Field(min_length=1, max_length=2000)
    voice: str = Field(
        pattern=r"^[a-z]{2}-[A-Z]{2}-[A-Za-z0-9]+Neural$", examples=["en-US-AvaNeural"]
    )
