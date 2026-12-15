"""Server-side grading, one evaluator per exercise type (.cursor/rules/exercises.mdc)."""

from typing import Any

from echopath.modules.learning.evaluators.base import Evaluation, Evaluator
from echopath.modules.learning.evaluators.dictation import DictationEvaluator
from echopath.modules.learning.evaluators.listen_and_answer import ListenAndAnswerEvaluator
from echopath.modules.learning.evaluators.listen_and_repeat import ListenAndRepeatEvaluator
from echopath.modules.learning.evaluators.shadowing import ShadowingEvaluator
from echopath.modules.learning.evaluators.speak_prompt import SpeakPromptEvaluator

EVALUATORS: dict[str, Evaluator[Any, Any]] = {
    "listen_and_repeat": ListenAndRepeatEvaluator(),
    "shadowing": ShadowingEvaluator(),
    "dictation": DictationEvaluator(),
    "listen_and_answer": ListenAndAnswerEvaluator(),
    "speak_prompt": SpeakPromptEvaluator(),
}

__all__ = ["EVALUATORS", "Evaluation", "Evaluator"]
