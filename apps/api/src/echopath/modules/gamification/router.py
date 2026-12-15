from fastapi import APIRouter

from echopath.core.clock import ClockDep
from echopath.modules.gamification.dependencies import GamificationServiceDep
from echopath.modules.gamification.schemas import SummaryOut
from echopath.modules.identity.dependencies import CurrentUser

router = APIRouter(prefix="/gamification", tags=["gamification"])


@router.get("/summary", response_model=SummaryOut, summary="XP, daily goal, streak and hours")
async def summary(
    user: CurrentUser, service: GamificationServiceDep, clock: ClockDep
) -> SummaryOut:
    return await service.summary(user.id, clock())
