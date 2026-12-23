from echopath.modules.curriculum.exercise_types.shadowing import ShadowingPayload
from echopath.modules.learning.evaluators.base import (
    Evaluation,
    Evaluator,
    SpokenAnswer,
    audio_seconds,
    participation,
)


class ShadowingEvaluator(Evaluator[ShadowingPayload, SpokenAnswer]):
    answer_model = SpokenAnswer

    def evaluate(
        self, payload: ShadowingPayload, answer: SpokenAnswer, speaking_seconds: float
    ) -> Evaluation:
        needed = self.required_speaking_seconds(payload)
        return participation(answer, speaking_seconds, needed=needed)

    def required_speaking_seconds(self, payload: ShadowingPayload) -> float:
        # Speaking along with the audio once is the minimum.
        return audio_seconds(payload.audio) * 0.8

    def max_speaking_seconds(self, payload: ShadowingPayload) -> float:
        slowest = min(payload.speeds)
        return max(15.0, audio_seconds(payload.audio) / slowest * 6)

    def max_listening_seconds(self, payload: ShadowingPayload) -> float:
        slowest = min(payload.speeds)
        return max(15.0, audio_seconds(payload.audio) / slowest * 8)
