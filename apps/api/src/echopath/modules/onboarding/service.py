from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from echopath.core.errors import AppError
from echopath.core.export import columns, rows_for_user
from echopath.modules.curriculum.schemas import DomainOut, TargetLevel
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.onboarding import repository
from echopath.modules.onboarding.models import LearnerProfile, PlacementTest
from echopath.modules.onboarding.schemas import (
    DAILY_GOAL_OPTIONS,
    DailyGoalOption,
    Estimate,
    OnboardingOptionsOut,
    ProfileIn,
    ProfileOut,
    ProfileUpdateIn,
)

DAYS_PER_MONTH = 30.44


def months_for(hours: int, daily_minutes: int) -> int:
    """Months of daily practice to log `hours` (docs/sizing.md §1). Never less than 1."""
    return max(1, round(hours * 60 / daily_minutes / DAYS_PER_MONTH))


class OnboardingService:
    def __init__(self, session: AsyncSession, curriculum: CurriculumService) -> None:
        self._session = session
        self._curriculum = curriculum

    async def options(self) -> OnboardingOptionsOut:
        hours = await self._curriculum.hours_to_target()
        return OnboardingOptionsOut(
            domains=await self._curriculum.list_domains(),
            target_levels=["C1", "C2"],
            daily_goals=[
                DailyGoalOption(
                    minutes=minutes,
                    months_to_c1=months_for(hours["C1"], minutes),
                    months_to_c2=months_for(hours["C2"], minutes),
                )
                for minutes in DAILY_GOAL_OPTIONS
            ],
        )

    async def get_profile(self, user_id: UUID) -> ProfileOut:
        profile = await repository.get_profile(self._session, user_id)
        if profile is None:
            raise AppError("profile_not_found", "Set up your learning profile first.", 404)
        return await self._to_out(profile)

    async def save_profile(self, user_id: UUID, data: ProfileIn) -> ProfileOut:
        await self._require_domain(data.domain, data.subdomain)
        profile = await repository.get_profile(self._session, user_id)
        if profile is None:
            profile = LearnerProfile(user_id=user_id)
            self._session.add(profile)
        profile.domain_id = data.domain
        profile.subdomain = data.subdomain
        profile.target_level = data.target_level
        profile.daily_goal_minutes = data.daily_goal_minutes
        profile.goal = data.goal
        await self._session.commit()
        return await self._to_out(profile)

    async def update_profile(self, user_id: UUID, data: ProfileUpdateIn) -> ProfileOut:
        profile = await repository.get_profile(self._session, user_id)
        if profile is None:
            raise AppError("profile_not_found", "Set up your learning profile first.", 404)
        if data.subdomain is not None:
            # Changing domain keeps hours and stage: only the next lessons change pack.
            domain = data.domain or profile.domain_id
            await self._require_domain(domain, data.subdomain)
            profile.domain_id = domain
            profile.subdomain = data.subdomain
        if data.target_level is not None:
            profile.target_level = data.target_level
        if data.daily_goal_minutes is not None:
            profile.daily_goal_minutes = data.daily_goal_minutes
        if "goal" in data.model_fields_set:
            profile.goal = data.goal
        await self._session.commit()
        return await self._to_out(profile)

    async def export_for_user(self, user_id: UUID) -> dict[str, Any]:
        """The learner's profile and every placement test, for the personal data export."""
        profile = await repository.get_profile(self._session, user_id)
        tests = await rows_for_user(
            self._session, PlacementTest, user_id, order_by=PlacementTest.started_at
        )
        return {
            "profile": columns(profile) if profile else None,
            "placement_tests": [columns(test) for test in tests],
        }

    async def _require_domain(self, domain_id: str, subdomain: str) -> DomainOut:
        domain = await self._curriculum.get_domain(domain_id)
        if domain is None:
            raise AppError(
                "unknown_domain", "That area is not available yet.", 400, {"field": "domain"}
            )
        if subdomain not in domain.subdomains:
            raise AppError(
                "unknown_subdomain",
                f"Choose one of: {', '.join(domain.subdomains)}.",
                400,
                {"field": "subdomain"},
            )
        return domain

    async def _to_out(self, profile: LearnerProfile) -> ProfileOut:
        domain = await self._curriculum.get_domain(profile.domain_id)
        target: TargetLevel = "C2" if profile.target_level == "C2" else "C1"
        hours = (await self._curriculum.hours_to_target(profile.start_stage or 1))[target]
        return ProfileOut(
            domain=profile.domain_id,
            domain_title=domain.title if domain else profile.domain_id,
            subdomain=profile.subdomain,
            target_level=target,
            daily_goal_minutes=profile.daily_goal_minutes,
            goal=profile.goal,
            start_stage=profile.start_stage,
            placement_level=profile.placement_level,
            estimate=Estimate(
                target_level=target,
                hours=hours,
                months=months_for(hours, profile.daily_goal_minutes),
            ),
        )
