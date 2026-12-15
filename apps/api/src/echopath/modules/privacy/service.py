from uuid import UUID

from echopath.core.clock import Clock
from echopath.modules.gamification.service import GamificationService
from echopath.modules.identity.account import AccountService
from echopath.modules.learning.service import LearningService
from echopath.modules.onboarding.service import OnboardingService
from echopath.modules.privacy.schemas import AccountExportOut
from echopath.modules.speech.service import SpeechService


class PrivacyService:
    def __init__(
        self,
        *,
        account: AccountService,
        onboarding: OnboardingService,
        learning: LearningService,
        gamification: GamificationService,
        speech: SpeechService,
        clock: Clock,
    ) -> None:
        self._account = account
        self._onboarding = onboarding
        self._learning = learning
        self._gamification = gamification
        self._speech = speech
        self._clock = clock

    async def export(self, user_id: UUID) -> AccountExportOut:
        return AccountExportOut(
            exported_at=self._clock(),
            account=await self._account.export(user_id),
            onboarding=await self._onboarding.export_for_user(user_id),
            learning=await self._learning.export_for_user(user_id),
            gamification=await self._gamification.export_for_user(user_id),
            recordings=await self._speech.export_for_user(user_id),
        )
