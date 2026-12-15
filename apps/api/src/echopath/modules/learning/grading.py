"""Grading for other modules (the placement test): the same evaluators as lessons."""

from typing import Any

from pydantic import ValidationError

from echopath.core.errors import AppError
from echopath.modules.curriculum.exercise_types import parse_payload
from echopath.modules.learning.evaluators import EVALUATORS, Evaluation


def grade(
    exercise_type: str, payload: dict[str, Any], answer: dict[str, Any], speaking_seconds: float
) -> tuple[Evaluation, float]:
    """Grade one answer. Returns the evaluation and the speaking time it may log."""
    evaluator = EVALUATORS[exercise_type]
    parsed = parse_payload(exercise_type, payload)
    try:
        model = evaluator.answer_model.model_validate(answer)
        speaking = min(speaking_seconds, evaluator.max_speaking_seconds(parsed))
        evaluation = evaluator.evaluate(parsed, model, speaking)
    except (ValidationError, ValueError) as exc:
        raise AppError("invalid_answer", "That answer can't be checked.", 422) from exc
    if getattr(model, "skipped", False):
        speaking = 0.0
    return evaluation, speaking
