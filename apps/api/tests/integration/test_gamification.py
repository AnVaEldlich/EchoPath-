from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from httpx import AsyncClient

from echopath.core.clock import get_clock
from echopath.core.db import SessionFactory
from echopath.main import app
from echopath.modules.curriculum.loader import load_curriculum
from echopath.modules.curriculum.service import CurriculumService
from tests.content_factory import lesson, stage, write_content

SUMMARY = "/api/v1/gamification/summary"
LONG_TALK = {
    "type": "speak_prompt",
    "payload": {"prompt": "Tell me about your week.", "max_seconds": 200},
}
LESSONS = [
    lesson(
        "s1-one",
        order=1,
        estimated_minutes=6,
        xp_reward=10,
        exercises=[lesson()["exercises"][0], LONG_TALK],
    ),
    lesson("s1-two", order=2, estimated_minutes=6, xp_reward=10),
    lesson("s1-three", order=3, estimated_minutes=6, xp_reward=10),
]


class FakeClock:
    def __init__(self) -> None:
        # 15:00 in Bogota (the test user's time zone) on Monday 7 December.
        self.now = datetime(2026, 12, 7, 20, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **delta: float) -> None:
        self.now += timedelta(**delta)


@pytest.fixture
async def clock() -> AsyncIterator[FakeClock]:
    fake = FakeClock()
    app.dependency_overrides[get_clock] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_clock, None)


@pytest.fixture
async def learner(registered: AsyncClient, tmp_path: Path, clock: FakeClock) -> AsyncClient:
    root = write_content(tmp_path, stages=[stage(1)], lessons=LESSONS)
    async with SessionFactory() as session:
        await CurriculumService(session).sync(load_curriculum(root))
    profile = {"domain": "it", "subdomain": "backend", "daily_goal_minutes": 10}
    assert (await registered.put("/api/v1/onboarding/profile", json=profile)).status_code == 200
    assert (await registered.post("/api/v1/onboarding/placement/skip")).status_code == 200
    return registered


async def attempt(client: AsyncClient, exercise_id: str, **extra: object) -> None:
    body = {"client_attempt_id": str(uuid4()), "exercise_id": exercise_id, **extra}
    response = await client.post("/api/v1/learning/attempts", json=body)
    assert response.status_code == 200, response.text


async def complete(client: AsyncClient, lesson_id: str) -> None:
    """Speaks just what the lesson asks (ADR 0013): 0.9 s repeating, 30 s answering."""
    await attempt(client, f"{lesson_id}--1", speaking_seconds=1, listening_seconds=4)
    await attempt(client, f"{lesson_id}--2", speaking_seconds=30)
    response = await client.post(f"/api/v1/learning/lessons/{lesson_id}/complete")
    assert response.status_code == 200, response.text


async def summary(client: AsyncClient) -> dict:
    response = await client.get(SUMMARY)
    assert response.status_code == 200, response.text
    return response.json()


async def test_summary_needs_a_session(client: AsyncClient) -> None:
    assert (await client.get(SUMMARY)).status_code == 401


async def test_new_learner_has_no_streak_yet(learner: AsyncClient) -> None:
    data = await summary(learner)

    assert data["total_xp"] == 0
    assert data["streak"] == {
        "current": 0,
        "longest": 0,
        "freezes_available": 1,
        "active_today": False,
        "at_risk": False,
    }
    assert data["today"]["date"] == "2026-12-07"
    assert data["today"]["goal_minutes"] == 10
    assert len(data["week"]) == 7


async def test_completing_a_lesson_gives_xp_goal_time_and_a_streak(learner: AsyncClient) -> None:
    await complete(learner, "s1-one")

    data = await summary(learner)

    assert data["total_xp"] == 10
    assert data["today"] | {"listening_minutes": None} == {
        "date": "2026-12-07",
        "xp": 10,
        "practice_minutes": 6,
        "goal_minutes": 10,
        "goal_met": False,
        "lessons_completed": 1,
        "speaking_minutes": 0.5,
        "listening_minutes": None,
    }
    assert data["streak"]["current"] == 1 and data["streak"]["active_today"] is True
    assert data["week"][-1] == {
        "date": "2026-12-07",
        "active": True,
        "frozen": False,
        "goal_met": False,
    }


async def test_second_lesson_meets_the_daily_goal(learner: AsyncClient) -> None:
    await complete(learner, "s1-one")
    await complete(learner, "s1-two")

    data = await summary(learner)

    assert data["today"]["goal_met"] is True
    assert data["today"]["practice_minutes"] == 12
    assert data["streak"]["current"] == 1


async def finish(client: AsyncClient, lesson_id: str) -> dict:
    """Completes a lesson and returns the result the player shows."""
    await attempt(client, f"{lesson_id}--1", speaking_seconds=1, listening_seconds=4)
    await attempt(client, f"{lesson_id}--2", speaking_seconds=30)
    response = await client.post(f"/api/v1/learning/lessons/{lesson_id}/complete")
    assert response.status_code == 200, response.text
    return response.json()


async def test_only_the_lesson_that_reaches_the_goal_celebrates(learner: AsyncClient) -> None:
    first = await finish(learner, "s1-one")  # 6 of 10 minutes
    second = await finish(learner, "s1-two")  # 12 of 10: the goal is met here
    third = await finish(learner, "s1-three")  # already met today

    assert first["daily_goal_reached"] is False
    assert second["daily_goal_reached"] is True
    assert third["daily_goal_reached"] is False


async def test_a_retried_completion_still_reports_the_goal(learner: AsyncClient) -> None:
    await finish(learner, "s1-one")
    await finish(learner, "s1-two")

    retry = await learner.post("/api/v1/learning/lessons/s1-two/complete")

    assert retry.status_code == 200
    assert retry.json()["daily_goal_reached"] is True  # the first response may have been lost


async def test_replaying_the_lesson_that_met_the_goal_does_not_celebrate_again(
    learner: AsyncClient,
) -> None:
    await finish(learner, "s1-one")
    await finish(learner, "s1-two")

    replay = await finish(learner, "s1-two")

    assert replay["daily_goal_reached"] is False


async def test_the_goal_can_be_reached_again_the_next_day(
    learner: AsyncClient, clock: FakeClock
) -> None:
    await finish(learner, "s1-one")
    await finish(learner, "s1-two")
    clock.advance(days=1)

    tomorrow = [await finish(learner, "s1-one"), await finish(learner, "s1-two")]

    assert [result["daily_goal_reached"] for result in tomorrow] == [False, True]


async def test_replay_pays_half_and_a_retried_completion_pays_nothing(learner: AsyncClient) -> None:
    await complete(learner, "s1-one")
    await complete(learner, "s1-one")
    retry = await learner.post("/api/v1/learning/lessons/s1-one/complete")

    assert retry.status_code == 200
    assert (await summary(learner))["total_xp"] == 15


async def test_streak_counts_local_days(learner: AsyncClient, clock: FakeClock) -> None:
    clock.now = datetime(2026, 12, 8, 4, 30, tzinfo=UTC)  # 23:30 Monday in Bogota
    await complete(learner, "s1-one")
    clock.advance(hours=1)  # 00:30 Tuesday in Bogota
    await complete(learner, "s1-two")

    data = await summary(learner)

    assert data["today"]["date"] == "2026-12-08"
    assert data["streak"]["current"] == 2
    assert [day["active"] for day in data["week"][-2:]] == [True, True]


async def test_streak_is_at_risk_the_next_day(learner: AsyncClient, clock: FakeClock) -> None:
    await complete(learner, "s1-one")
    clock.advance(days=1)

    streak = (await summary(learner))["streak"]

    assert streak["current"] == 1
    assert (streak["active_today"], streak["at_risk"]) == (False, True)


async def test_a_freeze_covers_one_missed_day(learner: AsyncClient, clock: FakeClock) -> None:
    await complete(learner, "s1-one")
    clock.advance(days=2)
    await complete(learner, "s1-two")

    data = await summary(learner)

    assert data["streak"]["current"] == 2
    assert data["streak"]["freezes_available"] == 0
    assert [(day["active"], day["frozen"]) for day in data["week"][-3:]] == [
        (True, False),
        (False, True),
        (True, False),
    ]


async def test_too_many_missed_days_restart_the_streak(
    learner: AsyncClient, clock: FakeClock
) -> None:
    await complete(learner, "s1-one")
    clock.advance(days=3)

    assert (await summary(learner))["streak"]["current"] == 0
    await complete(learner, "s1-two")
    streak = (await summary(learner))["streak"]
    assert (streak["current"], streak["longest"], streak["freezes_available"]) == (1, 1, 1)


async def test_five_minutes_spoken_keep_the_streak_without_a_lesson(learner: AsyncClient) -> None:
    await attempt(learner, "s1-one--2", answer={}, speaking_seconds=310)

    data = await summary(learner)

    assert data["today"]["lessons_completed"] == 0
    assert data["today"]["speaking_minutes"] == 5.2
    assert data["streak"]["current"] == 1


async def test_time_zone_change_waits_for_the_next_local_day(
    learner: AsyncClient, clock: FakeClock
) -> None:
    # The fixture skipped placement, so the user is active and the change is deferred.
    await complete(learner, "s1-one")
    response = await learner.patch("/api/v1/me", json={"timezone": "Asia/Tokyo"})
    assert response.status_code == 200, response.text

    # Still Monday in Bogota: Tokyo (already Tuesday there) does not apply yet.
    assert (await summary(learner))["today"]["date"] == "2026-12-07"
