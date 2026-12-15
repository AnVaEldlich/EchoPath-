from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from echopath.modules.identity.dependencies import CurrentUser, limit_per_user
from echopath.modules.speech.dependencies import SpeechServiceDep
from echopath.modules.speech.schemas import (
    RecordingOut,
    RecordingPage,
    RecordingUrlOut,
    UploadIn,
    UploadOut,
)

router = APIRouter(prefix="/speech", tags=["speech"])


@router.post(
    "/uploads",
    response_model=UploadOut,
    status_code=status.HTTP_201_CREATED,
    summary="Start saving a recording: get a short-lived upload URL",
    dependencies=[Depends(limit_per_user("recording-uploads"))],
)
async def start_upload(body: UploadIn, user: CurrentUser, service: SpeechServiceDep) -> UploadOut:
    return await service.request_upload(user.id, body)


@router.post(
    "/recordings/{recording_id}/complete",
    response_model=RecordingOut,
    summary="Confirm that the audio was uploaded",
)
async def complete_upload(
    recording_id: UUID, user: CurrentUser, service: SpeechServiceDep
) -> RecordingOut:
    return await service.complete(user.id, recording_id)


@router.get("/recordings", response_model=RecordingPage, summary="Your saved recordings")
async def list_recordings(
    user: CurrentUser,
    service: SpeechServiceDep,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    cursor: UUID | None = None,
) -> RecordingPage:
    return await service.list_recordings(user.id, limit=limit, cursor=cursor)


@router.get(
    "/recordings/{recording_id}/url",
    response_model=RecordingUrlOut,
    summary="A short-lived URL to play or download a recording",
)
async def recording_url(
    recording_id: UUID,
    user: CurrentUser,
    service: SpeechServiceDep,
    download: bool = False,
) -> RecordingUrlOut:
    return await service.url(user.id, recording_id, download=download)


@router.delete(
    "/recordings/{recording_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a recording for good",
)
async def delete_recording(
    recording_id: UUID, user: CurrentUser, service: SpeechServiceDep
) -> None:
    await service.delete(user.id, recording_id)
