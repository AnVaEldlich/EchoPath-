from typing import Annotated, Self

from pydantic import Field, model_validator

from echopath.modules.curriculum.exercise_types.common import AudioSpec, PayloadModel

Option = Annotated[str, Field(min_length=1, max_length=200)]


class ListenAndAnswerPayload(PayloadModel):
    """Listen, then answer by picking an option or by speaking.

    With `options`, `answer_index` marks the right one. Without options the answer is
    spoken and `expected_ideas` lists what a good answer mentions.
    """

    HIDDEN_FIELDS = frozenset({"answer_index", "expected_ideas"})

    audio: AudioSpec
    question: str = Field(min_length=1, max_length=300)
    options: list[Option] | None = Field(default=None, min_length=2, max_length=6)
    answer_index: int | None = Field(default=None, ge=0)
    expected_ideas: list[str] | None = Field(default=None, min_length=1, max_length=6)

    @model_validator(mode="after")
    def _one_answer_mode(self) -> Self:
        if self.options is not None:
            if self.answer_index is None or self.answer_index >= len(self.options):
                raise ValueError("answer_index must point at one of the options")
            if self.expected_ideas is not None:
                raise ValueError("Use options or expected_ideas, not both")
        elif self.expected_ideas is None:
            raise ValueError("A spoken answer needs expected_ideas")
        elif self.answer_index is not None:
            raise ValueError("answer_index needs options")
        return self
