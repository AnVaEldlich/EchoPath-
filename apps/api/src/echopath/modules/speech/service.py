"""Recordings the learner makes inside the app, kept in their profile (ADR 0010)."""

import logging
import re
from datetime import timedelta
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from echopath.core.clock import Clock
from echopath.core.config import get_settings
from echopath.core.errors import AppError
from echopath.core.export import columns
from echopath.core.ids import uuid7
from echopath.integrations.storage.port import StoragePort
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.speech import repository
from echopath.modules.speech.models import Recording, RecordingKind, UploadStatus
from echopath.modules.speech.schemas import (
    RecordingOut,
    RecordingPage,
    RecordingUrlOut,
    UploadIn,
    UploadOut,
)

logger = logging.getLogger(__name__)

# Browsers record WebM/Ogg (Chrome, Edge, Firefox) or MP4 (Safari).
_EXTENSIONS = {
    "audio/webm": "webm",
    "audio/ogg": "ogg",
    "audio/mp4": "m4a",
    "audio/mpeg": "mp3",
    "audio/wav": "wav",
}
_ABANDONED_AFTER = timedelta(hours=1)
_PAGE_SIZE_MAX = 50
_PURGE_BATCH = 500


def base_mime_type(mime_type: str) -> str:
    """`audio/webm;codecs=opus` -> `audio/webm`."""
    return mime_type.split(";", 1)[0].strip().lower()


def recording_key(user_id: UUID, recording_id: UUID) -> str:
    return f"users/{user_id}/recordings/{recording_id}"


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "recording"


def _filename(recording: Recording) -> str:
    return (
        f"echopath-{recording.created_at:%Y-%m-%d}-{_slug(recording.title)}"
        f".{_EXTENSIONS[recording.mime_type]}"
    )


def _prompt_snippet(payload: dict[str, Any]) -> str | None:
    audio = payload.get("audio")
    spoken = audio.get("text") if isinstance(audio, dict) else None
    for candidate in (payload.get("prompt"), spoken, payload.get("question")):
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()[:300]
    return None


class SpeechService:
    def __init__(
        self,
        session: AsyncSession,
        storage: StoragePort,
        curriculum: CurriculumService,
        clock: Clock,
    ) -> None:
        self._session = session
        self._storage = storage
        self._curriculum = curriculum
        self._clock = clock
        self._settings = get_settings()

    async def request_upload(self, user_id: UUID, data: UploadIn) -> UploadOut:
        settings = self._settings
        mime_type = base_mime_type(data.mime_type)
        if mime_type not in _EXTENSIONS:
            raise AppError("unsupported_audio", "This audio format is not supported.", 422)
        if data.size_bytes > settings.audio_max_mb * 1024 * 1024:
            raise AppError(
                "recording_too_large",
                f"A recording can be at most {settings.audio_max_mb} MB.",
                422,
            )
        if data.duration_seconds > settings.audio_max_seconds:
            raise AppError(
                "recording_too_long",
                f"A recording can be at most {settings.audio_max_seconds // 60} minutes.",
                422,
            )
        used = await repository.stored_bytes(self._session, user_id)
        if used + data.size_bytes > settings.audio_quota_mb * 1024 * 1024:
            raise AppError(
                "storage_full",
                "Your recordings use all the space available. Delete some to record more.",
                409,
            )

        title, prompt, exercise_type, lesson_id = await self._describe(data.exercise_id)
        recording = Recording(
            user_id=user_id,
            kind=RecordingKind.ATTEMPT,
            mime_type=mime_type,
            duration_seconds=round(data.duration_seconds, 1),
            size_bytes=data.size_bytes,
            title=title,
            prompt=prompt,
            exercise_type=exercise_type,
            lesson_id=lesson_id,
            exercise_id=data.exercise_id,
        )
        recording.id = uuid7()
        recording.storage_key = recording_key(user_id, recording.id)
        self._session.add(recording)
        await self._session.commit()

        presigned = self._storage.presign_upload(
            recording.storage_key,
            content_type=mime_type,
            size=data.size_bytes,
            expires_in=settings.presign_seconds,
        )
        return UploadOut(
            recording_id=recording.id, upload_url=presigned.url, headers=presigned.headers
        )

    async def complete(self, user_id: UUID, recording_id: UUID) -> RecordingOut:
        recording = await self._require(user_id, recording_id)
        if recording.upload_status == UploadStatus.UPLOADED:
            return RecordingOut.model_validate(recording)  # a retry of a finished upload

        stored = await self._storage.stat(recording.storage_key)
        if stored is None:
            raise AppError("upload_missing", "The audio was not uploaded. Try again.", 422)
        if stored.size != recording.size_bytes or stored.content_type != recording.mime_type:
            await self._storage.delete([recording.storage_key])
            await self._session.delete(recording)
            await self._session.commit()
            raise AppError("upload_mismatch", "The uploaded audio is not what was announced.", 422)

        recording.upload_status = UploadStatus.UPLOADED
        days = self._settings.audio_retention_days
        recording.retain_until = self._clock() + timedelta(days=days) if days else None
        await self._session.commit()
        return RecordingOut.model_validate(recording)

    async def list_recordings(
        self, user_id: UUID, *, limit: int, cursor: UUID | None
    ) -> RecordingPage:
        limit = max(1, min(limit, _PAGE_SIZE_MAX))
        rows = await repository.list_uploaded(
            self._session, user_id, limit=limit + 1, before=cursor
        )
        page = rows[:limit]
        return RecordingPage(
            items=[RecordingOut.model_validate(row) for row in page],
            next_cursor=page[-1].id if len(rows) > limit else None,
        )

    async def url(self, user_id: UUID, recording_id: UUID, *, download: bool) -> RecordingUrlOut:
        recording = await self._require(user_id, recording_id)
        if recording.upload_status != UploadStatus.UPLOADED:
            raise AppError("recording_not_found", "Recording not found.", 404)
        filename = _filename(recording)
        url = self._storage.presign_download(
            recording.storage_key,
            expires_in=self._settings.presign_seconds,
            content_type=recording.mime_type,
            filename=filename if download else None,
        )
        return RecordingUrlOut(
            url=url, expires_in=self._settings.presign_seconds, filename=filename
        )

    async def export_for_user(self, user_id: UUID) -> dict[str, Any]:
        """What each recording is, with a short-lived link to download its audio."""
        rows = await repository.all_for_user(self._session, user_id)
        expires_in = self._settings.presign_seconds
        recordings = [
            {
                **columns(row, hide={"storage_key", "upload_status"}),
                "filename": _filename(row),
                "download_url": self._storage.presign_download(
                    row.storage_key,
                    expires_in=expires_in,
                    content_type=row.mime_type,
                    filename=_filename(row),
                ),
            }
            for row in sorted(rows, key=lambda row: row.id)
            if row.upload_status == UploadStatus.UPLOADED
        ]
        return {"recordings": recordings, "download_links_expire_in_seconds": expires_in}

    async def delete(self, user_id: UUID, recording_id: UUID) -> None:
        recording = await self._require(user_id, recording_id)
        await self._storage.delete([recording.storage_key])
        await self._session.delete(recording)
        await self._session.commit()

    async def purge_expired(self) -> int:
        """Worker job: recordings past `retain_until`, and uploads that never finished."""
        now = self._clock()
        total = 0
        while True:
            rows = await repository.expired(
                self._session,
                now=now,
                abandoned_before=now - _ABANDONED_AFTER,
                limit=_PURGE_BATCH,
            )
            await self._storage.delete([row.storage_key for row in rows])
            await repository.delete_many(self._session, [row.id for row in rows])
            await self._session.commit()
            total += len(rows)
            if len(rows) < _PURGE_BATCH:
                break
        if total:
            logger.info("purged recordings", extra={"fields": {"count": total}})
        return total

    async def _require(self, user_id: UUID, recording_id: UUID) -> Recording:
        recording = await repository.get_for_user(self._session, user_id, recording_id)
        if recording is None:
            raise AppError("recording_not_found", "Recording not found.", 404)
        return recording

    async def _describe(
        self, exercise_id: str | None
    ) -> tuple[str, str | None, str | None, str | None]:
        """Title, prompt, exercise type and lesson of the exercise being practised."""
        if exercise_id is None:
            return "Practice recording", None, None, None
        exercise = await self._curriculum.get_exercise(exercise_id)
        if exercise is None:
            raise AppError("exercise_not_found", "Unknown exercise.", 404)
        lesson = await self._curriculum.get_lesson(exercise.lesson_id)
        title = lesson.title if lesson else "Practice recording"
        return title, _prompt_snippet(exercise.payload), exercise.type, exercise.lesson_id


__all__ = ["SpeechService", "base_mime_type", "recording_key"]
