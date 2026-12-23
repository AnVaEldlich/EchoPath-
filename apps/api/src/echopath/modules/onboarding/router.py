from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from echopath.core.clock import ClockDep
from echopath.core.db import SessionDep
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.identity.dependencies import (
    CurrentUser,
    IdentityServiceDep,
    limit_per_user,
)
from echopath.modules.onboarding.placement import PlacementService
from echopath.modules.onboarding.placement_schemas import (
    PlacementAnswerIn,
    PlacementAnswerOut,
    PlacementOut,
)
from echopath.modules.onboarding.schemas import (
    OnboardingOptionsOut,
    ProfileIn,
    ProfileOut,
    ProfileUpdateIn,
)
from echopath.modules.onboarding.service import OnboardingService

router = APIRouter(prefix="/onboarding", tags=["onboarding"])


def get_onboarding_service(session: SessionDep) -> OnboardingService:
    return OnboardingService(session, CurriculumService(session))


OnboardingServiceDep = Annotated[OnboardingService, Depends(get_onboarding_service)]


@router.get(
    "/options",
    response_model=OnboardingOptionsOut,
    summary="Areas, target levels and daily goals with time estimates",
)
async def options(_: CurrentUser, service: OnboardingServiceDep) -> OnboardingOptionsOut:
    return await service.options()


@router.get("/profile", response_model=ProfileOut, summary="The learner's profile")
async def get_profile(user: CurrentUser, service: OnboardingServiceDep) -> ProfileOut:
    return await service.get_profile(user.id)


@router.put("/profile", response_model=ProfileOut, summary="Create or replace the profile")
async def save_profile(
    body: ProfileIn, user: CurrentUser, service: OnboardingServiceDep
) -> ProfileOut:
    return await service.save_profile(user.id, body)


@router.patch("/profile", response_model=ProfileOut, summary="Change part of the profile")
async def update_profile(
    body: ProfileUpdateIn, user: CurrentUser, service: OnboardingServiceDep
) -> ProfileOut:
    return await service.update_profile(user.id, body)


def get_placement_service(
    session: SessionDep, identity: IdentityServiceDep, clock: ClockDep
) -> PlacementService:
    return PlacementService(session, CurriculumService(session), identity, clock)


PlacementServiceDep = Annotated[PlacementService, Depends(get_placement_service)]


@router.get("/placement", response_model=PlacementOut, summary="The latest placement test")
async def current_placement(user: CurrentUser, service: PlacementServiceDep) -> PlacementOut:
    return await service.current(user.id)


@router.post(
    "/placement",
    response_model=PlacementOut,
    summary="Start the placement test, or resume it",
    dependencies=[Depends(limit_per_user("placement"))],
)
async def start_placement(user: CurrentUser, service: PlacementServiceDep) -> PlacementOut:
    return await service.start(user.id, user.status)


@router.post(
    "/placement/skip", response_model=PlacementOut, summary="Skip the test and start at Stage 1"
)
async def skip_placement(user: CurrentUser, service: PlacementServiceDep) -> PlacementOut:
    return await service.skip(user.id, user.status)


@router.post(
    "/placement/{test_id}/answers",
    response_model=PlacementAnswerOut,
    summary="Answer one item (the first answer counts)",
    dependencies=[Depends(limit_per_user("placement"))],
)
async def answer_placement(
    test_id: UUID, body: PlacementAnswerIn, user: CurrentUser, service: PlacementServiceDep
) -> PlacementAnswerOut:
    return await service.answer(user.id, test_id, body)


@router.post(
    "/placement/{test_id}/complete",
    response_model=PlacementOut,
    summary="Finish the test: level, starting stage and admission",
)
async def complete_placement(
    test_id: UUID, user: CurrentUser, service: PlacementServiceDep
) -> PlacementOut:
    return await service.complete(user.id, test_id, user.status)
