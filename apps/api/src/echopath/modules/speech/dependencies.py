from typing import Annotated

from fastapi import Depends

from echopath.core.clock import ClockDep
from echopath.core.db import SessionDep
from echopath.integrations.storage import StorageDep
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.speech.service import SpeechService


def get_speech_service(session: SessionDep, storage: StorageDep, clock: ClockDep) -> SpeechService:
    return SpeechService(session, storage, CurriculumService(session), clock)


SpeechServiceDep = Annotated[SpeechService, Depends(get_speech_service)]
