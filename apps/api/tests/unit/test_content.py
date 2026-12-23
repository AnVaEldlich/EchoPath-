from pathlib import Path

import pytest

from echopath.core.config import get_settings
from echopath.modules.curriculum.difficulty import difficulty_report
from echopath.modules.curriculum.loader import ContentError, load_curriculum
from echopath.modules.curriculum.stats import content_stats
from tests.content_factory import add_unit, lesson, placement, stage, write_content


def _problems(root: Path) -> list[str]:
    with pytest.raises(ContentError) as caught:
        load_curriculum(root)
    return caught.value.problems


def test_repository_content_is_valid() -> None:
    curriculum = load_curriculum(get_settings().content_dir)

    assert [s.stage.order for s in curriculum.stages] == [1, 2, 3, 4, 5, 6, 7]
    assert sum(s.stage.target_hours for s in curriculum.stages if s.stage.track == "c1") == 450
    assert sum(s.stage.target_hours for s in curriculum.stages) == 757
    assert [p.domain for p in curriculum.placements] == ["it"]


def test_valid_tree_loads_sorted(tmp_path: Path) -> None:
    write_content(tmp_path, lessons=[lesson("s1-b", order=2), lesson("s1-a", order=1)])

    curriculum = load_curriculum(tmp_path)

    assert [lesson.id for _, _, lesson in curriculum.lessons()] == ["s1-a", "s1-b"]


def test_unknown_exercise_type_is_reported(tmp_path: Path) -> None:
    bad = lesson(exercises=[{"type": "karaoke", "payload": {}}])
    write_content(tmp_path, lessons=[bad])

    problems = _problems(tmp_path)

    assert any("unknown type 'karaoke'" in p for p in problems)


def test_a_lesson_without_speaking_is_reported(tmp_path: Path) -> None:
    quiz = {
        "type": "listen_and_answer",
        "payload": {
            "audio": {"text": "We ship on Friday.", "voice": "en-US-AvaNeural"},
            "question": "When?",
            "options": ["Friday", "Monday"],
            "answer_index": 0,
        },
    }
    write_content(tmp_path, lessons=[lesson(exercises=[quiz])])

    problems = _problems(tmp_path)

    assert any("a lesson needs at least one spoken exercise" in p for p in problems)


def test_invalid_payload_points_at_the_field(tmp_path: Path) -> None:
    payload = {
        "audio": {"text": "Hi", "voice": "en-US-AvaNeural"},
        "question": "What?",
        "options": ["a", "b"],
        "answer_index": 5,
    }
    write_content(
        tmp_path, lessons=[lesson(exercises=[{"type": "listen_and_answer", "payload": payload}])]
    )

    problems = _problems(tmp_path)

    assert any("s1-hello.yaml: exercises.0.payload" in p and "answer_index" in p for p in problems)


def test_typo_in_a_field_is_rejected(tmp_path: Path) -> None:
    write_content(tmp_path, lessons=[lesson(xp_rewrd=10)])

    assert any("xp_rewrd" in p for p in _problems(tmp_path))


def test_every_problem_is_reported_at_once(tmp_path: Path) -> None:
    write_content(
        tmp_path,
        lessons=[lesson("s1-a"), lesson("s1-b"), lesson("s1-c", order=3, xp_reward=0)],
        unit={"id": "s1-intro", "order": 1, "title": "Intro", "domain": "health"},
    )

    problems = _problems(tmp_path)

    assert any("domain 'health'" in p for p in problems)
    assert any("duplicate lesson order 1" in p for p in problems)
    assert any("xp_reward" in p for p in problems)


def test_id_must_match_file_name(tmp_path: Path) -> None:
    write_content(tmp_path)
    (tmp_path / "stages/stage-1/units/s1-intro/lessons/s1-hello.yaml").rename(
        tmp_path / "stages/stage-1/units/s1-intro/lessons/other.yaml"
    )

    assert any("must match its file name" in p for p in _problems(tmp_path))


def test_stats_compare_written_lessons_with_the_plan(tmp_path: Path) -> None:
    write_content(
        tmp_path,
        stages=[stage(1), stage(2, track="c2")],
        lessons=[lesson("s1-a", order=1), lesson("s1-b", order=2)],
    )

    stats = content_stats(load_curriculum(tmp_path))

    assert stats.total("c1") == (2, 10)
    assert stats.total("c2") == (0, 10)
    assert stats.stages[0].coverage == 0.2
    assert stats.exercises_by_type == {"listen_and_repeat": 2, "speak_prompt": 2}


def test_placement_test_loads(tmp_path: Path) -> None:
    write_content(tmp_path, placement_test=placement())

    (loaded,) = load_curriculum(tmp_path).placements

    assert loaded.domain == "it"
    assert [item.level for item in loaded.listening][:2] == ["B1", "B1"]


def test_placement_problems_are_reported(tmp_path: Path) -> None:
    bad = placement()
    bad["listening"] = [item for item in bad["listening"] if item["level"] != "B1"]
    bad["listening"][0]["payload"].pop("options")
    bad["listening"][0]["payload"].pop("answer_index")
    bad["listening"][0]["payload"]["expected_ideas"] = ["anything"]
    bad["speaking"].append(dict(bad["speaking"][0]))
    write_content(tmp_path, placement_test=bad)

    problems = _problems(tmp_path)

    assert any("placement questions need options" in p for p in problems)
    assert any("needs at least one B1 item" in p for p in problems)
    assert any("duplicate item id 'speak-job'" in p for p in problems)


def _shadowing_lesson(
    lesson_id: str, order: int, words: int, answer_seconds: int
) -> dict[str, object]:
    text = " ".join(["word"] * words)
    return lesson(
        lesson_id,
        order=order,
        exercises=[
            {
                "type": "shadowing",
                "payload": {"audio": {"text": text, "voice": "en-US-AvaNeural"}},
            },
            {
                "type": "speak_prompt",
                "payload": {
                    "prompt": "Talk.",
                    "min_seconds": 30,
                    "max_seconds": answer_seconds,
                    "target_language": ["a", "b"],
                },
            },
        ],
    )


def test_difficulty_flags_a_stage_that_is_not_harder(tmp_path: Path) -> None:
    write_content(
        tmp_path,
        stages=[stage(1), stage(2)],
        lessons=[_shadowing_lesson("s1-a", 1, words=30, answer_seconds=120)],
    )
    add_unit(
        tmp_path,
        "stage-2",
        {"id": "s2-intro", "order": 1, "title": "Intro", "domain": "it"},
        [_shadowing_lesson("s2-a", 1, words=30, answer_seconds=120)],
    )

    rows = difficulty_report(load_curriculum(tmp_path))

    assert [r.order for r in rows] == [1, 2]
    assert rows[0].warnings == [] or all("exercises per lesson" in w for w in rows[0].warnings)
    assert any("not higher than stage 1" in w for w in rows[1].warnings)
    assert any("shadowing texts average" in w for w in rows[1].warnings)
