from echopath.modules.curriculum.exercise_types.listen_and_repeat import ListenAndRepeatPayload
from echopath.modules.learning.evaluators.base import (
    Evaluation,
    Evaluator,
    SpokenAnswer,
    audio_seconds,
    participation,
)


class ListenAndRepeatEvaluator(Evaluator[ListenAndRepeatPayload, SpokenAnswer]):
    answer_model = SpokenAnswer

    def evaluate(
        self, payload: ListenAndRepeatPayload, answer: SpokenAnswer, speaking_seconds: float
    ) -> Evaluation:
        needed = self.required_speaking_seconds(payload)
        return participation(answer, speaking_seconds, needed=needed)

    def required_speaking_seconds(self, payload: ListenAndRepeatPayload) -> float:
        return audio_seconds(payload.audio) * 0.6

    def max_speaking_seconds(self, payload: ListenAndRepeatPayload) -> float:
        return max(10.0, audio_seconds(payload.audio) * 4)

    def max_listening_seconds(self, payload: ListenAndRepeatPayload) -> float:
        return max(10.0, audio_seconds(payload.audio) * 8)
