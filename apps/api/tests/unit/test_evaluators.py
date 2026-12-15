import pytest

from echopath.modules.curriculum.exercise_types import parse_payload, public_payload
from echopath.modules.learning.evaluators import EVALUATORS
from echopath.modules.learning.evaluators.base import SpokenAnswer
from echopath.modules.learning.evaluators.dictation import DictationAnswer, words
from echopath.modules.learning.evaluators.listen_and_answer import ListenAndAnswerAnswer

AUDIO = {"text": "No blockers for now.", "voice": "en-US-AvaNeural"}
DICTATION = parse_payload("dictation", {"audio": AUDIO, "accept": ["No blockers for now."]})
CHOICE = parse_payload(
    "listen_and_answer",
    {"audio": AUDIO, "question": "Any blockers?", "options": ["Yes", "No"], "answer_index": 1},
)


def test_words_ignore_case_punctuation_and_curly_apostrophes() -> None:
    curly = "I" + chr(0x2019) + "m  DONE, thanks!"
    assert words(curly) == words("i'm done thanks") == ["i'm", "done", "thanks"]


def test_exact_dictation_is_correct() -> None:
    result = EVALUATORS["dictation"].evaluate(
        DICTATION, DictationAnswer(text="no blockers for now"), 0
    )

    assert (result.score, result.correct) == (1.0, True)


def test_dictation_marks_missing_and_extra_words() -> None:
    answer = DictationAnswer(text="No blocker for now")

    result = EVALUATORS["dictation"].evaluate(DICTATION, answer, 0)

    assert result.correct is False
    assert result.score == 0.75
    assert {"word": "blockers", "status": "missing"} in result.feedback["words"]
    assert {"word": "blocker", "status": "extra"} in result.feedback["words"]
    assert result.feedback["expected"] == "No blockers for now."


def test_dictation_uses_the_closest_accepted_answer() -> None:
    payload = parse_payload(
        "dictation", {"audio": AUDIO, "accept": ["I am not sure.", "I'm not sure."]}
    )

    result = EVALUATORS["dictation"].evaluate(payload, DictationAnswer(text="I'm not sure"), 0)

    assert result.correct


def test_choice_answer_is_graded_on_the_server() -> None:
    evaluator = EVALUATORS["listen_and_answer"]

    assert evaluator.evaluate(CHOICE, ListenAndAnswerAnswer(option_index=1), 0).correct
    wrong = evaluator.evaluate(CHOICE, ListenAndAnswerAnswer(option_index=0), 0)
    assert (wrong.score, wrong.feedback["expected"]) == (0.0, "No")


def test_choice_question_needs_an_option() -> None:
    with pytest.raises(ValueError, match="Choose one"):
        EVALUATORS["listen_and_answer"].evaluate(CHOICE, ListenAndAnswerAnswer(), 0)


def test_spoken_exercise_scores_participation_until_transcription() -> None:
    prompt = parse_payload("speak_prompt", {"prompt": "Talk", "min_seconds": 30, "max_seconds": 90})
    evaluator = EVALUATORS["speak_prompt"]

    half = evaluator.evaluate(prompt, SpokenAnswer(), 15)
    full = evaluator.evaluate(prompt, SpokenAnswer(), 45)
    skipped = evaluator.evaluate(prompt, SpokenAnswer(skipped=True), 45)

    assert (half.score, half.correct) == (0.5, False)
    assert full.feedback["pending_transcription"] is True and full.correct
    assert skipped.score == 0.0 and skipped.feedback["skipped"] is True


def test_speaking_time_is_capped_per_exercise() -> None:
    prompt = parse_payload("speak_prompt", {"prompt": "Talk", "min_seconds": 30, "max_seconds": 90})

    assert EVALUATORS["speak_prompt"].max_speaking_seconds(prompt) == 180
    assert EVALUATORS["dictation"].max_speaking_seconds(DICTATION) == 0


def test_public_payload_hides_the_answers() -> None:
    raw = {"audio": AUDIO, "question": "Q?", "options": ["a", "b"], "answer_index": 1}

    public = public_payload("listen_and_answer", raw)

    assert "answer_index" not in public
    assert public["answer_mode"] == "choice"
    assert "accept" not in public_payload("dictation", {"audio": AUDIO, "accept": ["x"]})
