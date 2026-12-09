from typing import Annotated

from pydantic import Field

from echopath.modules.curriculum.exercise_types.common import AudioSpec, PayloadModel

Accepted = Annotated[str, Field(min_length=1, max_length=500)]


class DictationPayload(PayloadModel):
    """Listen and type what you hear."""

    HIDDEN_FIELDS = frozenset({"accept"})

    audio: AudioSpec
    accept: list[Accepted] = Field(min_length=1, max_length=10)
