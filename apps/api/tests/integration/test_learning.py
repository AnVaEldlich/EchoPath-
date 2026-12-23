import asyncio
from pathlib import Path
from uuid import uuid4

import pytest
from httpx import AsyncClient

from echopath.core.db import SessionFactory
from echopath.modules.curriculum.loader import load_curriculum
from echopath.modules.curriculum.service import CurriculumService
from tests.content_factory import lesson, stage, write_content

PATH = "/api/v1/learning/path"
ATTEMPTS = "/api/v1/learning/attempts"
AUDIO = {"text": "No blockers for now.", "voice": "en-US-AvaNeural"}

FIRST = lesson(
    "s1-first",
    order=1,
    exercises=[
        {"type": "dictation", "payload": {"audio": AUDIO, "accept": ["No blockers for now."]}},
        {
            "type": "listen_and_answer",
            "payload": {
                "audio": AUDIO,
                "question": "Any blockers?",
                "options": ["Yes", "No"],
                "answer_index": 1,
            },
        },
        # Every lesson asks for some speaking (ADR 0013): this one, 10 seconds.
        {
            "type": "listen_and_answer",
            "payload": {"audio": AUDIO, "question": "Your plans?", "expected_ideas": ["a plan"]},
        },
    ],
)
SECOND = lesson("s1-second", order=2)


@pytest.fixture
async def learner(registered: AsyncClient, tmp_path: Path) -> AsyncClient:
    root = write_content(tmp_path, stages=[stage(1), stage(2, track="c2")], lessons=[FIRST, SECOND])
    async with SessionFactory() as session:
        await CurriculumService(session).sync(load_curriculum(root))
    profile = {"domain": "it", "subdomain": "backend", "daily_goal_minutes": 20}
    assert (await registered.put("/api/v1/onboarding/profile", json=profile)).status_code == 200
    assert (await registered.post("/api/v1/onboarding/placement/skip")).status_code == 200
    return registered


async def attempt(client: AsyncClient, exercise_id: str, answer: dict, **extra: object) -> dict:
    body = {"client_attempt_id": str(uuid4()), "exercise_id": exercise_id, "answer": answer}
    response = await client.post(ATTEMPTS, json={**body, **extra})
    assert response.status_code == 200, response.text
    return response.json()


async def speak_third(client: AsyncClient, **extra: object) -> dict:
    return await attempt(client, "s1-first--3", {}, speaking_seconds=10, **extra)


async def finish_first(client: AsyncClient) -> dict:
    await attempt(client, "s1-first--1", {"text": "No blockers for now"})
    await attempt(client, "s1-first--2", {"option_index": 1})
    await speak_third(client)
    response = await client.post("/api/v1/learning/lessons/s1-first/complete")
    assert response.status_code == 200, response.text
    return response.json()


async def test_path_needs_a_profile(registered: AsyncClient) -> None:
    response = await registered.get(PATH)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "profile_not_found"


async def test_path_opens_the_first_lesson_only(learner: AsyncClient) -> None:
    path = (await learner.get(PATH)).json()

    stage_one, stage_two = path["stages"]
    lessons = stage_one["units"][0]["lessons"]
    assert [(item["id"], item["status"]) for item in lessons] == [
        ("s1-first", "available"),
        ("s1-second", "locked"),
    ]
    assert stage_one["status"] == "active"
    assert stage_two["status"] == "coming_soon"
    assert path["current_lesson_id"] == "s1-first"


async def test_locked_lesson_cannot_be_opened(learner: AsyncClient) -> None:
    response = await learner.get("/api/v1/learning/lessons/s1-second")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "lesson_locked"


async def test_lesson_hides_the_answers(learner: AsyncClient) -> None:
    lesson_out = (await learner.get("/api/v1/learning/lessons/s1-first")).json()

    dictation, choice, spoken = lesson_out["exercises"]
    assert "accept" not in dictation["payload"]
    assert "answer_index" not in choice["payload"]
    assert choice["payload"]["answer_mode"] == "choice"
    assert spoken["payload"]["answer_mode"] == "spoken"
    assert lesson_out["start_index"] == 0
    assert lesson_out["min_speaking_seconds"] == 10


async def test_attempt_is_graded_and_resumes_there(learner: AsyncClient) -> None:
    result = await attempt(learner, "s1-first--1", {"text": "no blocker for now"})

    assert result["correct"] is False
    assert result["feedback"]["expected"] == "No blockers for now."
    lesson_out = (await learner.get("/api/v1/learning/lessons/s1-first")).json()
    assert (lesson_out["status"], lesson_out["start_index"]) == ("in_progress", 1)


async def test_retried_attempt_is_counted_once(learner: AsyncClient) -> None:
    body = {
        "client_attempt_id": str(uuid4()),
        "exercise_id": "s1-first--1",
        "answer": {"text": "No blockers for now"},
        "listening_seconds": 5,
    }

    first = await learner.post(ATTEMPTS, json=body)
    second = await learner.post(ATTEMPTS, json={**body, "answer": {"text": "changed"}})

    assert first.json() == second.json()
    hours = (await learner.get(PATH)).json()["stages"][0]["practice_hours"]
    assert hours == round(5 / 3600, 2)


async def test_reported_time_is_capped(learner: AsyncClient) -> None:
    result = await attempt(
        learner, "s1-first--1", {"text": "x"}, speaking_seconds=999, listening_seconds=3600
    )

    assert result["speaking_seconds"] == 0  # a dictation is not spoken
    assert result["listening_seconds"] <= 20


async def test_answer_of_the_wrong_shape_is_rejected(learner: AsyncClient) -> None:
    body = {"client_attempt_id": str(uuid4()), "exercise_id": "s1-first--2", "answer": {"x": 1}}

    response = await learner.post(ATTEMPTS, json=body)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_answer"


async def test_attempt_on_a_locked_lesson_is_refused(learner: AsyncClient) -> None:
    body = {"client_attempt_id": str(uuid4()), "exercise_id": "s1-second--1", "answer": {}}

    assert (await learner.post(ATTEMPTS, json=body)).status_code == 403


async def test_lesson_needs_every_exercise_before_completing(learner: AsyncClient) -> None:
    await attempt(learner, "s1-first--1", {"text": "No blockers for now"})

    response = await learner.post("/api/v1/learning/lessons/s1-first/complete")

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"missing": [2, 3]}


async def test_completing_unlocks_the_next_lesson(learner: AsyncClient) -> None:
    result = await finish_first(learner)

    assert result["score"] == 1.0
    assert result["first_completion"] is True
    assert result["next_lesson_id"] == "s1-second"
    path = (await learner.get(PATH)).json()
    statuses = [item["status"] for item in path["stages"][0]["units"][0]["lessons"]]
    assert statuses == ["completed", "available"]


async def test_completing_twice_does_not_count_twice(learner: AsyncClient) -> None:
    await finish_first(learner)

    retry = await learner.post("/api/v1/learning/lessons/s1-first/complete")

    assert retry.status_code == 200
    assert retry.json()["first_completion"] is False
    assert retry.json()["score"] == 1.0


async def test_replaying_a_lesson_needs_the_exercises_again(learner: AsyncClient) -> None:
    await finish_first(learner)
    await attempt(learner, "s1-first--1", {"text": "No blockers"})

    incomplete = await learner.post("/api/v1/learning/lessons/s1-first/complete")
    await attempt(learner, "s1-first--2", {"option_index": 0})
    await speak_third(learner)
    replay = await learner.post("/api/v1/learning/lessons/s1-first/complete")

    assert incomplete.status_code == 400
    assert replay.json()["first_completion"] is False
    assert replay.json()["score"] == 0.5  # (0.5 + 0 + 1) / 3
    path = (await learner.get(PATH)).json()
    assert path["stages"][0]["units"][0]["lessons"][0]["best_score"] == 1.0


COMPLETE = "/api/v1/learning/lessons/s1-first/complete"


async def test_replay_summary_shows_only_the_time_of_that_run(learner: AsyncClient) -> None:
    await attempt(learner, "s1-first--1", {"text": "No blockers for now"}, listening_seconds=4)
    await attempt(learner, "s1-first--2", {"option_index": 1}, listening_seconds=3)
    await speak_third(learner)
    first = (await learner.post(COMPLETE)).json()
    await attempt(learner, "s1-first--1", {"text": "No blockers for now"}, listening_seconds=2)
    await attempt(learner, "s1-first--2", {"option_index": 1}, listening_seconds=1)
    await speak_third(learner)

    replay = (await learner.post(COMPLETE)).json()

    assert first["listening_seconds"] == 7.0
    assert replay["listening_seconds"] == 3.0


async def test_repeating_an_exercise_in_a_run_adds_no_more_time(learner: AsyncClient) -> None:
    first = await attempt(learner, "s1-first--1", {"text": "x"}, listening_seconds=3600)

    again = await attempt(learner, "s1-first--1", {"text": "x"}, listening_seconds=3600)

    assert first["listening_seconds"] > 0
    assert again["listening_seconds"] == 0
    summary = (await learner.get("/api/v1/gamification/summary")).json()
    assert summary["today"]["listening_minutes"] == round(first["listening_seconds"] / 60, 1)


async def test_a_replay_logs_its_time_again(learner: AsyncClient) -> None:
    await finish_first(learner)

    replay = await attempt(learner, "s1-first--1", {"text": "x"}, listening_seconds=5)

    assert replay["listening_seconds"] == 5


async def test_attempts_sent_together_are_all_saved(learner: AsyncClient) -> None:
    def body(exercise_id: str, answer: dict) -> dict:
        return {
            "client_attempt_id": str(uuid4()),
            "exercise_id": exercise_id,
            "answer": answer,
            "listening_seconds": 5,
        }

    responses = await asyncio.gather(
        learner.post(ATTEMPTS, json=body("s1-first--1", {"text": "No blockers for now"})),
        learner.post(ATTEMPTS, json=body("s1-first--2", {"option_index": 1})),
    )

    assert [response.status_code for response in responses] == [200, 200]
    hours = (await learner.get(PATH)).json()["stages"][0]["practice_hours"]
    assert hours == round(10 / 3600, 2)
    await speak_third(learner)
    assert (await learner.post(COMPLETE)).status_code == 200


async def test_the_same_attempt_sent_twice_together_is_saved_once(learner: AsyncClient) -> None:
    body = {
        "client_attempt_id": str(uuid4()),
        "exercise_id": "s1-first--1",
        "answer": {"text": "No blockers for now"},
    }

    first, second = await asyncio.gather(
        learner.post(ATTEMPTS, json=body), learner.post(ATTEMPTS, json=body)
    )

    assert (first.status_code, second.status_code) == (200, 200)
    assert first.json() == second.json()


async def test_completing_twice_together_counts_once(learner: AsyncClient) -> None:
    await attempt(learner, "s1-first--1", {"text": "No blockers for now"})
    await attempt(learner, "s1-first--2", {"option_index": 1})
    await speak_third(learner)

    results = await asyncio.gather(learner.post(COMPLETE), learner.post(COMPLETE))

    assert [response.status_code for response in results] == [200, 200]
    assert sorted(response.json()["first_completion"] for response in results) == [False, True]
    summary = (await learner.get("/api/v1/gamification/summary")).json()
    assert summary["today"]["lessons_completed"] == 1


async def test_going_back_to_an_earlier_exercise_keeps_the_resume_point(
    learner: AsyncClient,
) -> None:
    await attempt(learner, "s1-first--1", {"text": "x"})
    await attempt(learner, "s1-first--2", {"option_index": 0})

    await attempt(learner, "s1-first--1", {"text": "No blockers for now"})

    lesson_out = (await learner.get("/api/v1/learning/lessons/s1-first")).json()
    assert lesson_out["start_index"] == 2
