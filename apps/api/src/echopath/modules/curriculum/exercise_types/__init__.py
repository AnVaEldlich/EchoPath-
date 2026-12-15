"""Exercise payload schemas, one per type (see docs/learning-methodology.md §6).

A type is schema + evaluator + web component; this registry is the schema part.
"""

from typing import Any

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


def parse_payload(exercise_type: str, payload: dict[str, Any]) -> PayloadModel:
    return EXERCISE_TYPES[exercise_type].model_validate(payload)


_ALWAYS_SPOKEN = frozenset({"listen_and_repeat", "shadowing", "speak_prompt"})


def is_spoken(exercise_type: str, payload: dict[str, Any]) -> bool:
    """The learner answers out loud (an open `listen_and_answer` is spoken too)."""
    if exercise_type == "listen_and_answer":
        return not payload.get("options")
    return exercise_type in _ALWAYS_SPOKEN


def public_payload(exercise_type: str, payload: dict[str, Any]) -> dict[str, Any]:
    """The payload without the answers, safe to send to the learner."""
    hidden = EXERCISE_TYPES[exercise_type].HIDDEN_FIELDS
    public = {key: value for key, value in payload.items() if key not in hidden}
    if exercise_type == "listen_and_answer":
        # The client still needs to know how to answer: pick an option or speak.
        public["answer_mode"] = "choice" if payload.get("options") else "spoken"
    return public


__all__ = [
    "EXERCISE_TYPES",
    "AudioSpec",
    "PayloadModel",
    "is_spoken",
    "parse_payload",
    "public_payload",
]
