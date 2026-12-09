from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from echopath.modules.learning.models import ExerciseAttempt, LessonProgress, StageProgress


async def list_lesson_progress(session: AsyncSession, user_id: UUID) -> Sequence[LessonProgress]:
    statement = select(LessonProgress).where(LessonProgress.user_id == user_id)
    return (await session.scalars(statement)).all()


async def get_lesson_progress(
    session: AsyncSession, user_id: UUID, lesson_id: str
) -> LessonProgress | None:
    return await session.get(LessonProgress, (user_id, lesson_id))


async def list_stage_progress(session: AsyncSession, user_id: UUID) -> Sequence[StageProgress]:
    statement = select(StageProgress).where(StageProgress.user_id == user_id)
    return (await session.scalars(statement)).all()


async def get_stage_progress(
    session: AsyncSession, user_id: UUID, stage_id: str
) -> StageProgress | None:
    return await session.get(StageProgress, (user_id, stage_id))


async def get_attempt_by_client_id(
    session: AsyncSession, user_id: UUID, client_attempt_id: UUID
) -> ExerciseAttempt | None:
    statement = select(ExerciseAttempt).where(
        ExerciseAttempt.user_id == user_id, ExerciseAttempt.client_attempt_id == client_attempt_id
    )
    return await session.scalar(statement)


async def best_scores(
    session: AsyncSession, user_id: UUID, lesson_id: str, *, since: datetime | None = None
) -> dict[str, float]:
    """Best score per exercise of the lesson, counting only attempts after `since`."""
    statement = (
        select(ExerciseAttempt.exercise_id, func.max(ExerciseAttempt.score))
        .where(ExerciseAttempt.user_id == user_id, ExerciseAttempt.lesson_id == lesson_id)
        .group_by(ExerciseAttempt.exercise_id)
    )
    if since is not None:
        statement = statement.where(ExerciseAttempt.created_at > since)
    return {exercise_id: float(score) for exercise_id, score in (await session.execute(statement))}


async def lesson_seconds(
    session: AsyncSession, user_id: UUID, lesson_id: str
) -> tuple[float, float]:
    statement = select(
        func.coalesce(func.sum(ExerciseAttempt.speaking_seconds), 0),
        func.coalesce(func.sum(ExerciseAttempt.listening_seconds), 0),
    ).where(ExerciseAttempt.user_id == user_id, ExerciseAttempt.lesson_id == lesson_id)
    speaking, listening = (await session.execute(statement)).one()
    return float(speaking), float(listening)
