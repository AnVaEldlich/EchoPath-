"""ADR 0013: each lesson asks for some speaking, and a stage opens after the hours of the one
before it."""

from pathlib import Path
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import update

from echopath.core.db import SessionFactory
from echopath.modules.curriculum.loader import load_curriculum
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.learning.models import StageProgress
from echopath.modules.onboarding.models import LearnerProfile
from tests.content_factory import add_unit, lesson, stage, write_content
from tests.integration.test_account import _activate

PATH = "/api/v1/learning/path"
TALK = {"type": "speak_prompt", "payload": {"prompt": "Describe your week.", "min_seconds": 30}}
QUIZ = {
    "type": "listen_and_answer",
    "payload": {
        "audio": {"text": "We ship on Friday.", "voice": "en-US-AvaNeural"},
        "question": "When?",
        "options": ["Friday", "Monday"],
        "answer_index": 0,
    },
}
S1 = lesson("s1-talk", order=1, exercises=[QUIZ, TALK])
S2 = lesson("s2-talk", order=1, exercises=[QUIZ, TALK])


@pytest.fixture
async def content(tmp_path: Path) -> None:
    # One lesson planned and written: opening Stage 2 asks for 60 % of the hour (ADR 0014).
    stages = [stage(1, hours=1, planned=1), stage(2, hours=1, planned=1), stage(3, track="c2")]
    root = write_content(tmp_path, stages=stages, lessons=[S1])
    add_unit(root, "stage-2", {"id": "s2-intro", "order": 1, "title": "Two", "domain": "it"}, [S2])
    async with SessionFactory() as session:
        await CurriculumService(session).sync(load_curriculum(root))


@pytest.fixture
async def learner(registered: AsyncClient, content: None) -> AsyncClient:
    profile = {"domain": "it", "subdomain": "backend", "daily_goal_minutes": 20}
    assert (await registered.put("/api/v1/onboarding/profile", json=profile)).status_code == 200
    assert (await registered.post("/api/v1/onboarding/placement/skip")).status_code == 200
    return registered


async def attempt(client: AsyncClient, exercise_id: str, answer: dict, seconds: float = 0) -> None:
    body = {
        "client_attempt_id": str(uuid4()),
        "exercise_id": exercise_id,
        "answer": answer,
        "speaking_seconds": seconds,
    }
    response = await client.post("/api/v1/learning/attempts", json=body)
    assert response.status_code == 200, response.text


async def finish(client: AsyncClient, lesson_id: str) -> None:
    await attempt(client, f"{lesson_id}--1", {"option_index": 0})
    await attempt(client, f"{lesson_id}--2", {}, seconds=31)
    response = await client.post(f"/api/v1/learning/lessons/{lesson_id}/complete")
    assert response.status_code == 200, response.text


async def give_hours(stage_id: str, seconds: float) -> None:
    async with SessionFactory() as session:
        await session.execute(
            update(StageProgress)
            .where(StageProgress.stage_id == stage_id)
            .values(speaking_seconds=seconds, listening_seconds=0)
        )
        await session.commit()


async def test_a_lesson_cannot_be_finished_without_speaking(learner: AsyncClient) -> None:
    lesson_out = (await learner.get("/api/v1/learning/lessons/s1-talk")).json()
    assert lesson_out["min_speaking_seconds"] == 30 and lesson_out["spoken_seconds"] == 0
    await attempt(learner, "s1-talk--1", {"option_index": 0})
    await attempt(learner, "s1-talk--2", {"skipped": True})

    refused = await learner.post("/api/v1/learning/lessons/s1-talk/complete")

    assert refused.status_code == 400
    error = refused.json()["error"]
    assert error["code"] == "not_enough_speaking"
    assert error["details"] == {"required_seconds": 30.0, "spoken_seconds": 0.0}

    await attempt(learner, "s1-talk--2", {}, seconds=20)
    assert (await learner.get("/api/v1/learning/lessons/s1-talk")).json()["spoken_seconds"] == 20
    still = await learner.post("/api/v1/learning/lessons/s1-talk/complete")
    assert still.json()["error"]["details"]["spoken_seconds"] == 20.0

    await attempt(learner, "s1-talk--2", {}, seconds=15)
    done = await learner.post("/api/v1/learning/lessons/s1-talk/complete")
    assert done.status_code == 200, done.text


async def test_the_next_stage_waits_for_the_hours(learner: AsyncClient) -> None:
    await finish(learner, "s1-talk")

    path = (await learner.get(PATH)).json()
    one, two, _ = path["stages"]
    assert one["status"] == "active" and not one["hours_met"]
    assert two["status"] == "locked" and two["locked_by_hours"]
    assert two["units"][0]["lessons"][0]["status"] == "locked"
    assert path["practice_more"] is True
    assert path["current_lesson_id"] == "s1-talk"
    assert path["current_stage_id"] == "stage-1"
    blocked = await learner.get("/api/v1/learning/lessons/s2-talk")
    assert blocked.status_code == 403


async def test_the_hours_open_the_next_stage(learner: AsyncClient) -> None:
    await finish(learner, "s1-talk")
    await give_hours("stage-1", 3600)

    path = (await learner.get(PATH)).json()

    one, two, _ = path["stages"]
    assert one["status"] == "completed" and one["hours_met"]
    assert not two["locked_by_hours"]
    assert path["practice_more"] is False
    assert path["current_lesson_id"] == "s2-talk"
    assert (await learner.get("/api/v1/learning/lessons/s2-talk")).status_code == 200


async def test_the_hours_alone_do_not_skip_lessons(learner: AsyncClient) -> None:
    await finish(learner, "s1-talk")
    await give_hours("stage-1", 1800)

    path = (await learner.get(PATH)).json()

    assert path["stages"][0]["unlock_hours"] == 0.6
    assert path["stages"][1]["locked_by_hours"]
    assert path["stages"][0]["practice_hours"] == 0.5


async def test_the_placement_stage_needs_no_earlier_hours(
    registered: AsyncClient, content: None
) -> None:
    profile = {"domain": "it", "subdomain": "backend", "daily_goal_minutes": 20}
    await registered.put("/api/v1/onboarding/profile", json=profile)
    async with SessionFactory() as session:
        await session.execute(update(LearnerProfile).values(start_stage=2))
        await session.commit()
    await _activate()

    path = (await registered.get(PATH)).json()

    assert path["current_lesson_id"] == "s2-talk"
    assert not path["stages"][1]["locked_by_hours"]


async def test_resetting_the_stage_starts_it_again(learner: AsyncClient) -> None:
    await finish(learner, "s1-talk")
    before = (await learner.get("/api/v1/gamification/summary")).json()

    response = await learner.post("/api/v1/learning/stages/stage-1/reset")

    assert response.status_code == 204
    path = (await learner.get(PATH)).json()
    one = path["stages"][0]
    assert one["practice_hours"] == 0 and one["status"] == "active"
    assert one["units"][0]["lessons"][0]["status"] == "available"
    assert path["current_lesson_id"] == "s1-talk" and path["practice_more"] is False
    lesson_out = (await learner.get("/api/v1/learning/lessons/s1-talk")).json()
    assert (lesson_out["start_index"], lesson_out["spoken_seconds"]) == (0, 0)
    after = (await learner.get("/api/v1/gamification/summary")).json()
    assert after["total_xp"] == before["total_xp"] > 0
    await finish(learner, "s1-talk")


async def test_only_the_current_stage_can_be_reset(learner: AsyncClient) -> None:
    await finish(learner, "s1-talk")

    response = await learner.post("/api/v1/learning/stages/stage-2/reset")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "stage_not_current"
    path = (await learner.get(PATH)).json()
    assert path["stages"][0]["units"][0]["lessons"][0]["status"] == "completed"


async def test_the_hours_to_open_grow_with_the_written_lessons(
    registered: AsyncClient, tmp_path: Path
) -> None:
    # 2 of 8 planned lessons written: 40 h x 60 % x 2/8 = 6 h.
    other = {**S1, "id": "s1-other", "order": 2}
    root = write_content(tmp_path, stages=[stage(1, hours=40, planned=8)], lessons=[S1, other])
    async with SessionFactory() as session:
        await CurriculumService(session).sync(load_curriculum(root))
    profile = {"domain": "it", "subdomain": "backend", "daily_goal_minutes": 20}
    await registered.put("/api/v1/onboarding/profile", json=profile)
    await registered.post("/api/v1/onboarding/placement/skip")

    path = (await registered.get(PATH)).json()

    assert (path["stages"][0]["target_hours"], path["stages"][0]["unlock_hours"]) == (40, 6.0)


async def test_the_goal_is_the_researched_hours_to_the_chosen_level(learner: AsyncClient) -> None:
    await finish(learner, "s1-talk")

    goal = (await learner.get(PATH)).json()["goal"]

    assert goal["target_level"] == "C1"
    assert goal["hours"] == 2  # stages 1 and 2; stage 3 belongs to C2
    assert goal["speaking_hours"] == round(31 / 3600, 2)
    assert goal["practice_hours"] >= goal["speaking_hours"]

    profile = {"domain": "it", "subdomain": "backend", "daily_goal_minutes": 20}
    await learner.put("/api/v1/onboarding/profile", json={**profile, "target_level": "C2"})
    assert (await learner.get(PATH)).json()["goal"]["hours"] == 27
