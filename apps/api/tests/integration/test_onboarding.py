import pytest
from httpx import AsyncClient

OPTIONS = "/api/v1/onboarding/options"
PROFILE = "/api/v1/onboarding/profile"

PROFILE_IN = {
    "domain": "it",
    "subdomain": "backend",
    "target_level": "C1",
    "daily_goal_minutes": 30,
    "goal": "  Lead stand-ups in English  ",
}

pytestmark = pytest.mark.usefixtures("synced_content")


async def test_options_need_a_session(client: AsyncClient) -> None:
    response = await client.get(OPTIONS)

    assert response.status_code == 401


async def test_options_list_areas_and_time_estimates(registered: AsyncClient) -> None:
    response = await registered.get(OPTIONS)

    assert response.status_code == 200
    body = response.json()
    assert body["domains"][0]["id"] == "it"
    assert "backend" in body["domains"][0]["subdomains"]
    assert body["target_levels"] == ["C1", "C2"]
    thirty = next(goal for goal in body["daily_goals"] if goal["minutes"] == 30)
    # docs/sizing.md §1: 220 h -> ~15 months, 370 h -> ~24 months at 30 min/day.
    assert (thirty["months_to_c1"], thirty["months_to_c2"]) == (14, 24)


async def test_profile_is_missing_until_onboarding(registered: AsyncClient) -> None:
    response = await registered.get(PROFILE)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "profile_not_found"


async def test_save_profile_returns_estimate(registered: AsyncClient) -> None:
    response = await registered.put(PROFILE, json=PROFILE_IN)

    assert response.status_code == 200, response.text
    profile = response.json()
    assert profile["domain_title"] == "Information Technology"
    assert profile["goal"] == "Lead stand-ups in English"
    assert profile["estimate"] == {"target_level": "C1", "hours": 220, "months": 14}
    assert (await registered.get(PROFILE)).json() == profile


async def test_unknown_domain_is_rejected(registered: AsyncClient) -> None:
    response = await registered.put(PROFILE, json={**PROFILE_IN, "domain": "law"})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "unknown_domain"


async def test_subdomain_must_belong_to_the_domain(registered: AsyncClient) -> None:
    response = await registered.put(PROFILE, json={**PROFILE_IN, "subdomain": "nursing"})

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "subdomain"}


async def test_daily_goal_must_be_an_offered_option(registered: AsyncClient) -> None:
    response = await registered.put(PROFILE, json={**PROFILE_IN, "daily_goal_minutes": 25})

    assert response.status_code == 422


async def test_patch_changes_only_what_was_sent(registered: AsyncClient) -> None:
    await registered.put(PROFILE, json=PROFILE_IN)

    response = await registered.patch(PROFILE, json={"target_level": "C2"})

    profile = response.json()
    assert response.status_code == 200
    assert profile["target_level"] == "C2"
    assert profile["subdomain"] == "backend"
    assert profile["goal"] == "Lead stand-ups in English"
    assert profile["estimate"] == {"target_level": "C2", "hours": 370, "months": 24}


async def test_patch_can_clear_the_goal(registered: AsyncClient) -> None:
    await registered.put(PROFILE, json=PROFILE_IN)

    response = await registered.patch(PROFILE, json={"goal": None})

    assert response.json()["goal"] is None


async def test_new_domain_needs_a_subdomain(registered: AsyncClient) -> None:
    await registered.put(PROFILE, json=PROFILE_IN)

    response = await registered.patch(PROFILE, json={"domain": "it"})

    assert response.status_code == 422


async def test_patch_before_onboarding_is_not_found(registered: AsyncClient) -> None:
    response = await registered.patch(PROFILE, json={"daily_goal_minutes": 45})

    assert response.status_code == 404
