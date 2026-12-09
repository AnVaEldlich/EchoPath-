from typing import Annotated, Literal

from pydantic import Field

from echopath.modules.curriculum.exercise_types.common import AudioSpec, PayloadModel

ShadowingMode = Literal["with_text", "without_text"]
Speed = Annotated[float, Field(ge=0.5, le=1.5)]


class ShadowingPayload(PayloadModel):
    """Speak along with the audio while the words light up."""

    audio: AudioSpec
    modes: list[ShadowingMode] = Field(default=["with_text"], min_length=1, max_length=2)
    speeds: list[Speed] = Field(default=[1.0], min_length=1, max_length=4)
