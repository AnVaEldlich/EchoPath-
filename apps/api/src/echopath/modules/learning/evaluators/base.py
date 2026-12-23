from dataclasses import dataclass, field
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict

from echopath.modules.curriculum.exercise_types import AudioSpec, PayloadModel

WORDS_PER_SECOND = 2.5  # ~150 words per minute, a natural speaking pace


class AnswerModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SpokenAnswer(AnswerModel):
    """Spoken exercises send no content yet (ADR 0008): only whether the learner skipped."""

    skipped: bool = False


@dataclass(frozen=True, slots=True)
class Evaluation:
    score: float  # 0-1
    correct: bool
    feedback: dict[str, Any] = field(default_factory=dict)


def audio_seconds(audio: AudioSpec) -> float:
    """Rough length of the audio at normal speed."""
    return max(1.5, len(audio.text.split()) / WORDS_PER_SECOND)


class Evaluator[PayloadT: PayloadModel, AnswerT: AnswerModel]:
    """Grades one exercise type on the server. See .cursor/rules/exercises.mdc."""

    answer_model: ClassVar[type[AnswerModel]]

    def evaluate(self, payload: PayloadT, answer: AnswerT, speaking_seconds: float) -> Evaluation:
        raise NotImplementedError

    def required_speaking_seconds(self, payload: PayloadT) -> float:
        """Speaking that earns full marks; a lesson needs the sum of its exercises' (ADR 0013)."""
        return 0.0

    def max_speaking_seconds(self, payload: PayloadT) -> float:
        """Upper bound of speaking time one attempt can log (stops inflated hours)."""
        return 0.0

    def max_listening_seconds(self, payload: PayloadT) -> float:
        return 0.0


def participation(answer: SpokenAnswer, spoke: float, needed: float) -> Evaluation:
    """Score for spoken exercises until speech recognition arrives (ADR 0008)."""
    if answer.skipped:
        return Evaluation(
            score=0.0,
            correct=False,
            feedback={"message": "You can practise this one later.", "skipped": True},
        )
    score = round(min(1.0, spoke / needed), 2) if needed > 0 else 1.0
    message = (
        "Great, keep that rhythm!" if score >= 0.8 else "Good start. Try to speak a bit longer."
    )
    return Evaluation(
        score=score,
        correct=score >= 0.8,
        feedback={"message": message, "pending_transcription": True},
    )
