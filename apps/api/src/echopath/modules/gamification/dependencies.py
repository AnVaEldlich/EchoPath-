from typing import Annotated

from fastapi import Depends
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from echopath.core.db import SessionDep
from echopath.core.redis import RedisDep
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.gamification.service import GamificationService
from echopath.modules.identity.service import IdentityService
from echopath.modules.onboarding.service import OnboardingService


def build_service(session: AsyncSession, redis: Redis) -> GamificationService:
    return GamificationService(
        session,
        IdentityService(session, redis),
        OnboardingService(session, CurriculumService(session)),
    )


def get_gamification_service(session: SessionDep, redis: RedisDep) -> GamificationService:
    return build_service(session, redis)


GamificationServiceDep = Annotated[GamificationService, Depends(get_gamification_service)]
