from typing import Annotated

from fastapi import APIRouter, Depends, Response

from echopath.core.clock import ClockDep
from echopath.core.db import SessionDep
from echopath.core.redis import RedisDep
from echopath.integrations.storage import StorageDep
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.gamification.dependencies import build_service as build_gamification
from echopath.modules.identity.account import AccountService
from echopath.modules.identity.dependencies import CurrentUser, limit_per_user
from echopath.modules.learning.service import LearningService
from echopath.modules.onboarding.service import OnboardingService
from echopath.modules.privacy.schemas import AccountExportOut
from echopath.modules.privacy.service import PrivacyService
from echopath.modules.speech.service import SpeechService

router = APIRouter(tags=["privacy"])


def get_privacy_service(
    session: SessionDep, redis: RedisDep, storage: StorageDep, clock: ClockDep
) -> PrivacyService:
    curriculum = CurriculumService(session)
    onboarding = OnboardingService(session, curriculum)
    gamification = build_gamification(session, redis)
    return PrivacyService(
        account=AccountService(session, storage, redis),
        onboarding=onboarding,
        learning=LearningService(session, curriculum, onboarding, gamification, clock),
        gamification=gamification,
        speech=SpeechService(session, storage, curriculum, clock),
        clock=clock,
    )


PrivacyServiceDep = Annotated[PrivacyService, Depends(get_privacy_service)]


@router.get(
    "/me/export",
    response_model=AccountExportOut,
    summary="Download a copy of everything EchoPath keeps about you",
    dependencies=[Depends(limit_per_user("export"))],
)
async def export_account(
    user: CurrentUser, response: Response, service: PrivacyServiceDep
) -> AccountExportOut:
    response.headers["Cache-Control"] = "no-store"
    return await service.export(user.id)
