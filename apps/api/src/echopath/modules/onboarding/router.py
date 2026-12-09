from typing import Annotated

from fastapi import APIRouter, Depends

from echopath.core.db import SessionDep
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.identity.dependencies import CurrentUser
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
