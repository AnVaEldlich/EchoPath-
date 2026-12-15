from echopath.modules.curriculum.exercise_types.speak_prompt import SpeakPromptPayload
from echopath.modules.learning.evaluators.base import (
    Evaluation,
    Evaluator,
    SpokenAnswer,
    participation,
)


class SpeakPromptEvaluator(Evaluator[SpeakPromptPayload, SpokenAnswer]):
    answer_model = SpokenAnswer

    def evaluate(
        self, payload: SpeakPromptPayload, answer: SpokenAnswer, speaking_seconds: float
    ) -> Evaluation:
        return participation(answer, speaking_seconds, needed=payload.min_seconds)

    def max_speaking_seconds(self, payload: SpeakPromptPayload) -> float:
        return payload.max_seconds * 2.0  # one retake
