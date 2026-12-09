from pydantic import BaseModel, ConfigDict, Field


class PayloadModel(BaseModel):
    """Base for exercise payloads: unknown keys are typos, so they are rejected."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class AudioSpec(PayloadModel):
    """Audio declared as text + voice; `echopath content tts` renders it later."""

    text: str = Field(min_length=1, max_length=2000)
    voice: str = Field(
        pattern=r"^[a-z]{2}-[A-Z]{2}-[A-Za-z0-9]+Neural$", examples=["en-US-AvaNeural"]
    )
