from typing import Annotated, Self

from pydantic import Field, model_validator

from echopath.modules.curriculum.exercise_types.common import PayloadModel

Phrase = Annotated[str, Field(min_length=1, max_length=200)]


class SpeakPromptPayload(PayloadModel):
    """Answer a question out loud (short production, 30-90 s)."""

    prompt: str = Field(min_length=1, max_length=500)
    min_seconds: int = Field(default=30, ge=5, le=300)
    max_seconds: int = Field(default=90, ge=10, le=600)
    target_language: list[Phrase] = Field(default_factory=list, max_length=8)

    @model_validator(mode="after")
    def _sensible_duration(self) -> Self:
        if self.min_seconds >= self.max_seconds:
            raise ValueError("min_seconds must be lower than max_seconds")
        return self
