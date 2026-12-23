from typing import Annotated

from fastapi import APIRouter, Depends, status

from echopath.core.clock import ClockDep
from echopath.core.db import SessionDep
from echopath.core.redis import RedisDep
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.gamification.dependencies import build_service as build_gamification
from echopath.modules.identity.dependencies import CurrentUser, limit_per_user
from echopath.modules.learning.schemas import (
    AttemptIn,
    AttemptOut,
    LessonOut,
    LessonResultOut,
    PathOut,
)
from echopath.modules.learning.service import LearningService
from echopath.modules.onboarding.service import OnboardingService

router = APIRouter(prefix="/learning", tags=["learning"])


def get_learning_service(
    session: SessionDep, redis: RedisDep, clock: ClockDep, user: CurrentUser
) -> LearningService:
    curriculum = CurriculumService(session)
    return LearningService(
        session,
        curriculum,
        OnboardingService(session, curriculum),
        build_gamification(session, redis),
        clock,
        unlock_all=user.role == "admin",
    )


LearningServiceDep = Annotated[LearningService, Depends(get_learning_service)]


@router.get("/path", response_model=PathOut, summary="Stages, units and lessons with their state")
async def path(user: CurrentUser, service: LearningServiceDep) -> PathOut:
    return await service.path(user.id)


@router.get("/lessons/{lesson_id}", response_model=LessonOut, summary="A lesson ready to play")
async def lesson(lesson_id: str, user: CurrentUser, service: LearningServiceDep) -> LessonOut:
    return await service.lesson(user.id, lesson_id)


@router.post(
    "/attempts",
    response_model=AttemptOut,
    summary="Record an exercise attempt",
    dependencies=[Depends(limit_per_user("attempts"))],
)
async def record_attempt(
    body: AttemptIn, user: CurrentUser, service: LearningServiceDep
) -> AttemptOut:
    return await service.record_attempt(user.id, body)


@router.post(
    "/lessons/{lesson_id}/complete",
    response_model=LessonResultOut,
    summary="Finish a lesson and unlock the next one",
    dependencies=[Depends(limit_per_user("lesson-complete"))],
)
async def complete_lesson(
    lesson_id: str, user: CurrentUser, service: LearningServiceDep
) -> LessonResultOut:
    return await service.complete_lesson(user.id, lesson_id)


@router.post(
    "/stages/{stage_id}/reset",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Start the current stage again: its lessons, answers and hours",
    dependencies=[Depends(limit_per_user("stage-reset"))],
)
async def reset_stage(stage_id: str, user: CurrentUser, service: LearningServiceDep) -> None:
    await service.reset_stage(user.id, stage_id)
