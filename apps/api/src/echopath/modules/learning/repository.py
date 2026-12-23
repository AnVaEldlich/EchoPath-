from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import ColumnElement, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from echopath.modules.learning.models import ExerciseAttempt, LessonProgress, StageProgress


async def list_lesson_progress(session: AsyncSession, user_id: UUID) -> Sequence[LessonProgress]:
    statement = select(LessonProgress).where(LessonProgress.user_id == user_id)
    return (await session.scalars(statement)).all()


async def lock_lesson_progress(
    session: AsyncSession, user_id: UUID, lesson_id: str, *, now: datetime
) -> LessonProgress:
    """The learner's row for the lesson, created if missing and locked until commit.

    Attempts for one lesson can arrive together; the lock makes them take turns.
    """
    await session.execute(
        insert(LessonProgress)
        .values(
            user_id=user_id,
            lesson_id=lesson_id,
            status="in_progress",
            current_exercise_index=0,
            times_completed=0,
            started_at=now,
        )
        .on_conflict_do_nothing(index_elements=["user_id", "lesson_id"])
    )
    found = await lock_existing_lesson_progress(session, user_id, lesson_id)
    assert found is not None  # inserted above or already there
    return found


async def lock_existing_lesson_progress(
    session: AsyncSession, user_id: UUID, lesson_id: str
) -> LessonProgress | None:
    statement = (
        select(LessonProgress)
        .where(LessonProgress.user_id == user_id, LessonProgress.lesson_id == lesson_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return await session.scalar(statement)


async def lock_stage_progress(session: AsyncSession, user_id: UUID, stage_id: str) -> StageProgress:
    await session.execute(
        insert(StageProgress)
        .values(user_id=user_id, stage_id=stage_id, speaking_seconds=0.0, listening_seconds=0.0)
        .on_conflict_do_nothing(index_elements=["user_id", "stage_id"])
    )
    statement = (
        select(StageProgress)
        .where(StageProgress.user_id == user_id, StageProgress.stage_id == stage_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return (await session.scalars(statement)).one()


async def list_stage_progress(session: AsyncSession, user_id: UUID) -> Sequence[StageProgress]:
    statement = select(StageProgress).where(StageProgress.user_id == user_id)
    return (await session.scalars(statement)).all()


async def get_attempt_by_client_id(
    session: AsyncSession, user_id: UUID, client_attempt_id: UUID
) -> ExerciseAttempt | None:
    statement = select(ExerciseAttempt).where(
        ExerciseAttempt.user_id == user_id, ExerciseAttempt.client_attempt_id == client_attempt_id
    )
    return await session.scalar(statement)


async def best_scores(
    session: AsyncSession, user_id: UUID, lesson_id: str, *, run: int
) -> dict[str, float]:
    """Best score per exercise in one run of the lesson (1 = first time through)."""
    statement = (
        select(ExerciseAttempt.exercise_id, func.max(ExerciseAttempt.score))
        .where(
            ExerciseAttempt.user_id == user_id,
            ExerciseAttempt.lesson_id == lesson_id,
            ExerciseAttempt.run == run,
        )
        .group_by(ExerciseAttempt.exercise_id)
    )
    return {exercise_id: float(score) for exercise_id, score in (await session.execute(statement))}


async def lesson_seconds(
    session: AsyncSession, user_id: UUID, lesson_id: str, *, run: int
) -> tuple[float, float]:
    """Speaking and listening time logged in one run of the lesson."""
    return await _seconds(
        session,
        ExerciseAttempt.user_id == user_id,
        ExerciseAttempt.lesson_id == lesson_id,
        ExerciseAttempt.run == run,
    )


async def exercise_seconds(
    session: AsyncSession, user_id: UUID, exercise_id: str, *, run: int
) -> tuple[float, float]:
    """Speaking and listening time already logged for one exercise in one run."""
    return await _seconds(
        session,
        ExerciseAttempt.user_id == user_id,
        ExerciseAttempt.exercise_id == exercise_id,
        ExerciseAttempt.run == run,
    )


async def _seconds(session: AsyncSession, *conditions: ColumnElement[bool]) -> tuple[float, float]:
    statement = select(
        func.coalesce(func.sum(ExerciseAttempt.speaking_seconds), 0),
        func.coalesce(func.sum(ExerciseAttempt.listening_seconds), 0),
    ).where(*conditions)
    speaking, listening = (await session.execute(statement)).one()
    return float(speaking), float(listening)


async def reset_stage(
    session: AsyncSession, user_id: UUID, stage_id: str, lesson_ids: Sequence[str]
) -> None:
    """Forgets the learner's lessons, answers and hours in one stage.

    The lesson rows are locked first, so an attempt arriving now waits and lands after.
    """
    await session.execute(
        select(LessonProgress.lesson_id)
        .where(LessonProgress.user_id == user_id, LessonProgress.lesson_id.in_(lesson_ids))
        .with_for_update()
    )
    await session.execute(
        delete(ExerciseAttempt).where(
            ExerciseAttempt.user_id == user_id, ExerciseAttempt.lesson_id.in_(lesson_ids)
        )
    )
    await session.execute(
        delete(LessonProgress).where(
            LessonProgress.user_id == user_id, LessonProgress.lesson_id.in_(lesson_ids)
        )
    )
    await session.execute(
        delete(StageProgress).where(
            StageProgress.user_id == user_id, StageProgress.stage_id == stage_id
        )
    )
