"""ADR 0015: an admin sees every stage with every lesson open."""

from pathlib import Path

import pytest
from httpx import AsyncClient

from echopath.core.db import SessionFactory
from echopath.modules.curriculum.loader import load_curriculum
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.identity.models import UserRole
from echopath.modules.identity.service import set_user_role
from tests.content_factory import add_unit, lesson, stage, write_content

PATH = "/api/v1/learning/path"
SPEAK = {"type": "speak_prompt", "payload": {"prompt": "Talk.", "min_seconds": 10}}


@pytest.fixture
async def learner(registered: AsyncClient, tmp_path: Path) -> AsyncClient:
    one = [lesson(f"s1-l{n}", order=n, exercises=[SPEAK]) for n in (1, 2)]
    root = write_content(tmp_path, stages=[stage(1), stage(2), stage(3, track="c2")], lessons=one)
    add_unit(
        root,
        "stage-2",
        {"id": "s2-unit", "order": 1, "title": "Two", "domain": "it"},
        [lesson("s2-l1", exercises=[SPEAK])],
    )
    add_unit(
        root,
        "stage-3",
        {"id": "s3-unit", "order": 1, "title": "Three", "domain": "it"},
        [lesson("s3-l1", exercises=[SPEAK])],
    )
    async with SessionFactory() as session:
        await CurriculumService(session).sync(load_curriculum(root))
    profile = {"domain": "it", "subdomain": "backend", "daily_goal_minutes": 20}
    assert (await registered.put("/api/v1/onboarding/profile", json=profile)).status_code == 200
    assert (await registered.post("/api/v1/onboarding/placement/skip")).status_code == 200
    return registered


async def make_admin(email: str = "ana@example.com") -> bool:
    async with SessionFactory() as session:
        return await set_user_role(session, email, UserRole.ADMIN)


def statuses(path: dict) -> dict[str, str]:
    return {
        item["id"]: item["status"]
        for stage_out in path["stages"]
        for unit in stage_out["units"]
        for item in unit["lessons"]
    }


async def test_a_new_account_is_a_learner(learner: AsyncClient) -> None:
    assert (await learner.get("/api/v1/me")).json()["role"] == "learner"

    path = (await learner.get(PATH)).json()

    assert path["unlocked_all"] is False
    assert statuses(path) == {
        "s1-l1": "available",
        "s1-l2": "locked",
        "s2-l1": "locked",
        "s3-l1": "locked",
    }


async def test_the_role_cannot_be_changed_from_the_app(learner: AsyncClient) -> None:
    await learner.patch("/api/v1/me", json={"role": "admin"})

    assert (await learner.get("/api/v1/me")).json()["role"] == "learner"
    assert (await learner.get(PATH)).json()["unlocked_all"] is False


async def test_an_admin_sees_every_stage_and_lesson_open(learner: AsyncClient) -> None:
    assert await make_admin("  ANA@example.com ")

    path = (await learner.get(PATH)).json()

    assert (await learner.get("/api/v1/me")).json()["role"] == "admin"
    assert path["unlocked_all"] is True
    assert set(statuses(path).values()) == {"available"}
    assert [s["status"] for s in path["stages"]] == ["active", "active", "active"]
    assert not any(s["locked_by_hours"] for s in path["stages"])
    assert path["current_lesson_id"] == "s1-l1"
    for lesson_id in ("s1-l2", "s2-l1", "s3-l1"):
        response = await learner.get(f"/api/v1/learning/lessons/{lesson_id}")
        assert response.status_code == 200, lesson_id


async def test_an_admin_sees_stages_with_no_lessons_yet_as_coming(
    registered: AsyncClient, tmp_path: Path
) -> None:
    root = write_content(tmp_path, stages=[stage(1), stage(2)], lessons=[lesson(exercises=[SPEAK])])
    async with SessionFactory() as session:
        await CurriculumService(session).sync(load_curriculum(root))
    profile = {"domain": "it", "subdomain": "backend", "daily_goal_minutes": 20}
    await registered.put("/api/v1/onboarding/profile", json=profile)
    await registered.post("/api/v1/onboarding/placement/skip")
    await make_admin()

    path = (await registered.get(PATH)).json()

    assert [s["status"] for s in path["stages"]] == ["active", "coming_soon"]


async def test_an_admin_still_has_to_speak_to_finish(learner: AsyncClient) -> None:
    await make_admin()
    body = {
        "client_attempt_id": "0193f0a0-0000-7000-8000-000000000001",
        "exercise_id": "s2-l1--1",
        "answer": {"skipped": True},
    }
    assert (await learner.post("/api/v1/learning/attempts", json=body)).status_code == 200

    response = await learner.post("/api/v1/learning/lessons/s2-l1/complete")

    assert response.json()["error"]["code"] == "not_enough_speaking"


async def test_setting_the_role_of_an_unknown_email_reports_it() -> None:
    assert await make_admin("nobody@example.com") is False
