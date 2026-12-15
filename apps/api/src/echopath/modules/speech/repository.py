from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from echopath.modules.speech.models import Recording, UploadStatus


async def get_for_user(
    session: AsyncSession, user_id: UUID, recording_id: UUID
) -> Recording | None:
    result = await session.execute(
        select(Recording).where(Recording.id == recording_id, Recording.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def stored_bytes(session: AsyncSession, user_id: UUID) -> int:
    total = await session.scalar(
        select(func.coalesce(func.sum(Recording.size_bytes), 0)).where(Recording.user_id == user_id)
    )
    return int(total or 0)


async def list_uploaded(
    session: AsyncSession, user_id: UUID, *, limit: int, before: UUID | None
) -> list[Recording]:
    """Newest first. Ids are UUID v7, so ordering by id is ordering by time."""
    query = select(Recording).where(
        Recording.user_id == user_id, Recording.upload_status == UploadStatus.UPLOADED
    )
    if before is not None:
        query = query.where(Recording.id < before)
    result = await session.execute(query.order_by(Recording.id.desc()).limit(limit))
    return list(result.scalars())


async def all_for_user(session: AsyncSession, user_id: UUID) -> list[Recording]:
    result = await session.execute(select(Recording).where(Recording.user_id == user_id))
    return list(result.scalars())


async def expired(
    session: AsyncSession, *, now: datetime, abandoned_before: datetime, limit: int
) -> list[Recording]:
    """Past their retention date, or never finished uploading; at most `limit`, oldest first."""
    result = await session.execute(
        select(Recording)
        .where(
            (Recording.retain_until.is_not(None) & (Recording.retain_until <= now))
            | (
                (Recording.upload_status == UploadStatus.UPLOADING)
                & (Recording.created_at <= abandoned_before)
            )
        )
        .order_by(Recording.id)
        .limit(limit)
    )
    return list(result.scalars())


async def delete_many(session: AsyncSession, ids: list[UUID]) -> None:
    if ids:
        await session.execute(delete(Recording).where(Recording.id.in_(ids)))
