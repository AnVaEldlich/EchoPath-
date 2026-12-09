import re
import unicodedata
from difflib import SequenceMatcher

from pydantic import Field

from echopath.modules.curriculum.exercise_types.dictation import DictationPayload
from echopath.modules.learning.evaluators.base import (
    AnswerModel,
    Evaluation,
    Evaluator,
    audio_seconds,
)

_APOSTROPHES = str.maketrans({chr(0x2019): "'", chr(0x2018): "'"})  # curly quotes
_NOT_WORD = re.compile(r"[^\w']+")


class DictationAnswer(AnswerModel):
    text: str = Field(max_length=1000)


def words(text: str) -> list[str]:
    """Lowercase words without punctuation; curly and straight apostrophes are the same."""
    normalized = unicodedata.normalize("NFKC", text).translate(_APOSTROPHES).lower()
    return [word.strip("'") for word in _NOT_WORD.split(normalized) if word.strip("'")]


def _diff(expected: list[str], typed: list[str]) -> tuple[float, list[dict[str, str]]]:
    matcher = SequenceMatcher(a=expected, b=typed, autojunk=False)
    marks: list[dict[str, str]] = []
    for tag, a1, a2, b1, b2 in matcher.get_opcodes():
        if tag == "equal":
            marks += [{"word": word, "status": "correct"} for word in expected[a1:a2]]
            continue
        marks += [{"word": word, "status": "missing"} for word in expected[a1:a2]]
        marks += [{"word": word, "status": "extra"} for word in typed[b1:b2]]
    matched = sum(block.size for block in matcher.get_matching_blocks())
    score = matched / max(len(expected), len(typed)) if expected or typed else 1.0
    return score, marks


class DictationEvaluator(Evaluator[DictationPayload, DictationAnswer]):
    answer_model = DictationAnswer

    def evaluate(
        self, payload: DictationPayload, answer: DictationAnswer, speaking_seconds: float
    ) -> Evaluation:
        typed = words(answer.text)
        best_score, best_marks, best_text = -1.0, [], payload.accept[0]
        for accepted in payload.accept:
            score, marks = _diff(words(accepted), typed)
            if score > best_score:
                best_score, best_marks, best_text = score, marks, accepted
        score = round(best_score, 2)
        correct = score == 1.0
        if correct:
            message = "Perfect, you caught every word."
        elif score >= 0.7:
            message = "Almost! Check the highlighted words."
        else:
            message = "Listen again, slower this time."
        return Evaluation(
            score=score,
            correct=correct,
            feedback={"message": message, "expected": best_text, "words": best_marks},
        )

    def max_listening_seconds(self, payload: DictationPayload) -> float:
        return max(10.0, audio_seconds(payload.audio) * 10)
