import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from httpx import AsyncClient

from echopath.core.clock import get_clock
from echopath.core.db import SessionFactory
from echopath.main import app
from echopath.modules.curriculum.loader import load_curriculum
from echopath.modules.curriculum.service import CurriculumService
from tests.conftest import make_client
from tests.content_factory import lesson, placement, stage, write_content

PLACEMENT = "/api/v1/onboarding/placement"
PROFILE = {"domain": "it", "subdomain": "backend", "daily_goal_minutes": 20}
BANDS = ("B1", "B1+", "B2", "B2+", "C1")


class FakeClock:
    def __init__(self) -> None:
        self.now = datetime(2026, 12, 14, 15, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
async def clock() -> AsyncIterator[FakeClock]:
    fake = FakeClock()
    app.dependency_overrides[get_clock] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_clock, None)


@pytest.fixture
async def content(tmp_path: Path) -> None:
    stages = [stage(n) for n in range(1, 6)] + [stage(6, track="c2")]
    root = write_content(
        tmp_path,
        stages=stages,
        lessons=[lesson("s1-one", order=1), lesson("s1-two", order=2)],
        placement_test=placement(),
    )
    async with SessionFactory() as session:
        await CurriculumService(session).sync(load_curriculum(root))


@pytest.fixture
async def learner(registered: AsyncClient, content: None, clock: FakeClock) -> AsyncClient:
    assert (await registered.put("/api/v1/onboarding/profile", json=PROFILE)).status_code == 200
    return registered


async def start(client: AsyncClient) -> dict:
    response = await client.post(PLACEMENT)
    assert response.status_code == 200, response.text
    return response.json()


def answer_for(item: dict, right: bool) -> dict:
    if item["type"] == "dictation":
        return {"text": "Ship it on Friday." if right else "no idea"}
    return {"option_index": 0 if right else 1}


async def answer(client: AsyncClient, test: dict, item: dict, right: bool) -> dict:
    body = {"item_id": item["id"], "answer": answer_for(item, right)}
    response = await client.post(f"{PLACEMENT}/{test['id']}/answers", json=body)
    assert response.status_code == 200, response.text
    return response.json()


async def take(client: AsyncClient, passed_bands: int) -> dict:
    """Answer right in the first `passed_bands` bands and wrong after, then finish."""
    test = await start(client)
    levels = {item["id"]: level for item, level in zip(test["listening"], LEVELS, strict=True)}
    for item in test["listening"]:
        right = BANDS.index(levels[item["id"]]) < passed_bands
        if (await answer(client, test, item, right))["listening_done"]:
            break
    speak = {"item_id": "speak-job", "answer": {"skipped": False}, "speaking_seconds": 40}
    response = await client.post(f"{PLACEMENT}/{test['id']}/answers", json=speak)
    assert response.status_code == 200, response.text
    response = await client.post(f"{PLACEMENT}/{test['id']}/complete")
    assert response.status_code == 200, response.text
    return response.json()


# The order of placement() items: two per band from B1 to B2+, then one C1 dictation.
LEVELS = ["B1", "B1", "B1+", "B1+", "B2", "B2", "B2+", "B2+", "C1"]


async def test_placement_needs_a_profile(registered: AsyncClient, content: None) -> None:
    response = await registered.post(PLACEMENT)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "profile_not_found"


async def test_the_path_waits_for_placement(learner: AsyncClient) -> None:
    response = await learner.get("/api/v1/learning/path")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "placement_required"


async def test_start_hides_answers_and_levels_and_resumes(learner: AsyncClient) -> None:
    assert (await learner.get(PLACEMENT)).status_code == 404
    test = await start(learner)

    assert test["status"] == "in_progress"
    assert len(test["listening"]) == 9 and len(test["speaking"]) == 1
    for item in test["listening"]:
        assert "level" not in item
        assert "answer_index" not in item["payload"] and "accept" not in item["payload"]
    assert (await start(learner))["id"] == test["id"]
    assert (await learner.get(PLACEMENT)).json()["id"] == test["id"]


async def test_all_right_places_in_stage_5_with_a_c2_goal(learner: AsyncClient) -> None:
    result = (await take(learner, passed_bands=5))["result"]

    assert result["level"] == "C1" and result["admitted"] and result["provisional"]
    assert result["start_stage"]["position"] == 5
    assert result["target_level"] == "C2"
    profile = (await learner.get("/api/v1/onboarding/profile")).json()
    assert profile["start_stage"] == 5 and profile["placement_level"] == "C1"
    assert profile["target_level"] == "C2"
    assert (await learner.get("/api/v1/me")).json()["status"] == "active"

    path = (await learner.get("/api/v1/learning/path")).json()
    assert path["current_stage_id"] == "stage-5"
    # Stage 5 has no lessons yet, so the earlier ones are offered meanwhile, all open.
    assert path["current_lesson_id"] == "s1-one"
    statuses = [lesson["status"] for lesson in path["stages"][0]["units"][0]["lessons"]]
    assert statuses == ["available", "available"]
    stage_status = {s["id"]: s["status"] for s in path["stages"]}
    assert stage_status["stage-2"] == "active" and stage_status["stage-5"] == "active"


async def test_failing_a_band_stops_the_listening_and_sets_the_level(
    learner: AsyncClient,
) -> None:
    test = await start(learner)
    items = test["listening"]
    for item in items[:2]:
        assert not (await answer(learner, test, item, right=True))["listening_done"]
    assert not (await answer(learner, test, items[2], right=False))["listening_done"]
    assert (await answer(learner, test, items[3], right=False))["listening_done"]

    response = await learner.post(f"{PLACEMENT}/{test['id']}/complete")
    result = response.json()["result"]
    assert result["level"] == "B1" and result["start_stage"]["position"] == 1
    assert result["target_level"] is None


async def test_b2_places_in_stage_3(learner: AsyncClient) -> None:
    result = (await take(learner, passed_bands=3))["result"]
    assert result["level"] == "B2" and result["start_stage"]["id"] == "stage-3"


async def test_failing_b1_is_not_admitted_until_30_days_later(
    learner: AsyncClient, clock: FakeClock
) -> None:
    result = (await take(learner, passed_bands=0))["result"]

    assert result["level"] == "A2" and not result["admitted"]
    assert result["start_stage"] is None and not result["can_retake"]
    assert (await learner.get("/api/v1/me")).json()["status"] == "not_admitted"
    retry = await learner.post(PLACEMENT)
    assert retry.status_code == 409
    assert retry.json()["error"]["code"] == "retake_not_yet"
    assert (await learner.post(f"{PLACEMENT}/skip")).status_code == 409

    clock.now += timedelta(days=30, minutes=1)
    assert (await learner.get(PLACEMENT)).json()["result"]["can_retake"]
    again = await start(learner)
    assert again["status"] == "in_progress" and again["answered"] == []


async def test_listening_must_be_done_before_completing(learner: AsyncClient) -> None:
    test = await start(learner)
    await answer(learner, test, test["listening"][0], right=True)

    response = await learner.post(f"{PLACEMENT}/{test['id']}/complete")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "placement_unfinished"


async def test_the_first_answer_counts(learner: AsyncClient) -> None:
    test = await start(learner)
    items = test["listening"]
    await answer(learner, test, items[0], right=False)
    await answer(learner, test, items[0], right=True)
    done = await answer(learner, test, items[1], right=False)

    assert done["listening_done"]
    result = (await learner.post(f"{PLACEMENT}/{test['id']}/complete")).json()["result"]
    assert result["level"] == "A2"


async def test_skip_starts_at_stage_1(learner: AsyncClient) -> None:
    response = await learner.post(f"{PLACEMENT}/skip")
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "skipped"

    profile = (await learner.get("/api/v1/onboarding/profile")).json()
    assert profile["start_stage"] == 1 and profile["placement_level"] is None
    path = (await learner.get("/api/v1/learning/path")).json()
    assert path["current_lesson_id"] == "s1-one" and path["current_stage_id"] == "stage-1"
    assert (await learner.post(f"{PLACEMENT}/skip")).status_code == 409
    assert response.json()["can_start_new"] and response.json()["new_test_from"] is None


async def test_after_skipping_the_test_can_move_the_start_up(learner: AsyncClient) -> None:
    await learner.post(f"{PLACEMENT}/skip")

    result = (await take(learner, passed_bands=3))["result"]

    assert result["level"] == "B2"
    profile = (await learner.get("/api/v1/onboarding/profile")).json()
    assert profile["start_stage"] == 3 and profile["placement_level"] == "B2"
    assert (await learner.get("/api/v1/me")).json()["status"] == "active"


async def test_a_retake_waits_30_days_and_never_moves_the_start_down(
    learner: AsyncClient, clock: FakeClock
) -> None:
    await take(learner, passed_bands=3)
    latest = (await learner.get(PLACEMENT)).json()
    assert not latest["can_start_new"] and latest["new_test_from"] is not None
    retry = await learner.post(PLACEMENT)
    assert retry.status_code == 409 and retry.json()["error"]["code"] == "retake_not_yet"

    clock.now += timedelta(days=30, minutes=1)
    assert (await learner.get(PLACEMENT)).json()["can_start_new"]
    assert (await take(learner, passed_bands=1))["result"]["level"] == "B1"
    clock.now += timedelta(days=31)
    assert (await take(learner, passed_bands=0))["result"]["level"] == "A2"

    profile = (await learner.get("/api/v1/onboarding/profile")).json()
    assert profile["start_stage"] == 3 and profile["placement_level"] == "B2"
    assert (await learner.get("/api/v1/me")).json()["status"] == "active"
    path = await learner.get("/api/v1/learning/path")
    assert path.status_code == 200


async def test_unknown_items_and_other_users_tests_are_not_found(learner: AsyncClient) -> None:
    test = await start(learner)
    unknown = {"item_id": "nope", "answer": {"option_index": 0}}
    assert (
        await learner.post(f"{PLACEMENT}/{test['id']}/answers", json=unknown)
    ).status_code == 404

    async with make_client() as other:
        body = {"email": "other@example.com", "password": "another-long-pass", "display_name": "O"}
        assert (await other.post("/api/v1/auth/register", json=body)).status_code == 201
        item = {"item_id": test["listening"][0]["id"], "answer": {"option_index": 0}}
        response = await other.post(f"{PLACEMENT}/{test['id']}/answers", json=item)
        assert response.status_code == 404


async def test_bad_answers_are_rejected(learner: AsyncClient) -> None:
    test = await start(learner)
    body = {"item_id": test["listening"][0]["id"], "answer": {"text": "wrong shape"}}
    response = await learner.post(f"{PLACEMENT}/{test['id']}/answers", json=body)
    assert response.status_code == 422


async def test_answers_sent_together_are_all_kept(learner: AsyncClient) -> None:
    test = await start(learner)
    first, second = test["listening"][:2]

    responses = await asyncio.gather(
        learner.post(
            f"{PLACEMENT}/{test['id']}/answers",
            json={"item_id": first["id"], "answer": answer_for(first, True)},
        ),
        learner.post(
            f"{PLACEMENT}/{test['id']}/answers",
            json={"item_id": second["id"], "answer": answer_for(second, True)},
        ),
    )

    assert [response.status_code for response in responses] == [200, 200]
    answered = (await learner.get(PLACEMENT)).json()["answered"]
    assert sorted(answered) == sorted([first["id"], second["id"]])
