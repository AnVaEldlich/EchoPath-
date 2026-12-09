"""Exercise payload schemas, one per type (see docs/learning-methodology.md §6).

A type is schema + evaluator + web component; this registry is the schema part.
"""

from echopath.modules.curriculum.exercise_types.common import AudioSpec, PayloadModel
from echopath.modules.curriculum.exercise_types.dictation import DictationPayload
from echopath.modules.curriculum.exercise_types.listen_and_answer import ListenAndAnswerPayload
from echopath.modules.curriculum.exercise_types.listen_and_repeat import ListenAndRepeatPayload
from echopath.modules.curriculum.exercise_types.shadowing import ShadowingPayload
from echopath.modules.curriculum.exercise_types.speak_prompt import SpeakPromptPayload

EXERCISE_TYPES: dict[str, type[PayloadModel]] = {
    "listen_and_repeat": ListenAndRepeatPayload,
    "shadowing": ShadowingPayload,
    "dictation": DictationPayload,
    "listen_and_answer": ListenAndAnswerPayload,
    "speak_prompt": SpeakPromptPayload,
}

__all__ = ["EXERCISE_TYPES", "AudioSpec", "PayloadModel"]
