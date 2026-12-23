from typing import Self

from pydantic import Field, model_validator

from echopath.modules.curriculum.exercise_types.listen_and_answer import ListenAndAnswerPayload
from echopath.modules.learning.evaluators.base import (
    AnswerModel,
    Evaluation,
    Evaluator,
    SpokenAnswer,
    audio_seconds,
    participation,
)


class ListenAndAnswerAnswer(AnswerModel):
    """`option_index` for choice questions; nothing (or `skipped`) for spoken ones."""

    option_index: int | None = Field(default=None, ge=0)
    skipped: bool = False

    @model_validator(mode="after")
    def _one_kind(self) -> Self:
        if self.skipped and self.option_index is not None:
            raise ValueError("A skipped answer has no option")
        return self


class ListenAndAnswerEvaluator(Evaluator[ListenAndAnswerPayload, ListenAndAnswerAnswer]):
    answer_model = ListenAndAnswerAnswer

    def evaluate(
        self,
        payload: ListenAndAnswerPayload,
        answer: ListenAndAnswerAnswer,
        speaking_seconds: float,
    ) -> Evaluation:
        if payload.options is None:
            spoken = SpokenAnswer(skipped=answer.skipped)
            needed = self.required_speaking_seconds(payload)
            return participation(spoken, speaking_seconds, needed=needed)
        if answer.option_index is None or answer.option_index >= len(payload.options):
            raise ValueError("Choose one of the options")
        correct = answer.option_index == payload.answer_index
        right = payload.options[payload.answer_index or 0]
        message = "That's right!" if correct else "Not quite. Listen again for the detail."
        return Evaluation(
            score=1.0 if correct else 0.0,
            correct=correct,
            feedback={
                "message": message,
                "expected": right,
            },
        )

    def required_speaking_seconds(self, payload: ListenAndAnswerPayload) -> float:
        return 0.0 if payload.options else 10.0

    def max_speaking_seconds(self, payload: ListenAndAnswerPayload) -> float:
        return 0.0 if payload.options else 180.0

    def max_listening_seconds(self, payload: ListenAndAnswerPayload) -> float:
        return max(10.0, audio_seconds(payload.audio) * 6)
