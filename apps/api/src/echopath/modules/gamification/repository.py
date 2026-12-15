from collections.abc import Sequence
from datetime import date
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from echopath.modules.gamification.models import DailyActivity, Streak, XpEntry


async def lock_day(session: AsyncSession, user_id: UUID, day: date) -> DailyActivity:
    """The day's row, created if missing and locked until commit (attempts can arrive together)."""
    await session.execute(
        insert(DailyActivity)
        .values(user_id=user_id, local_date=day)
        .on_conflict_do_nothing(index_elements=["user_id", "local_date"])
    )
    statement = (
        select(DailyActivity)
        .where(DailyActivity.user_id == user_id, DailyActivity.local_date == day)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return (await session.scalars(statement)).one()


async def goal_met_by(session: AsyncSession, user_id: UUID, ref: str) -> bool:
    """Whether this lesson completion is the one that reached a daily goal."""
    statement = select(DailyActivity.user_id).where(
        DailyActivity.user_id == user_id, DailyActivity.goal_met_ref == ref
    )
    return (await session.scalar(statement)) is not None


async def lock_streak(session: AsyncSession, user_id: UUID) -> Streak:
    await session.execute(
        insert(Streak).values(user_id=user_id).on_conflict_do_nothing(index_elements=["user_id"])
    )
    statement = (
        select(Streak)
        .where(Streak.user_id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return (await session.scalars(statement)).one()


async def get_streak(session: AsyncSession, user_id: UUID) -> Streak | None:
    return await session.get(Streak, user_id)


async def list_days(
    session: AsyncSession, user_id: UUID, first: date, last: date
) -> Sequence[DailyActivity]:
    statement = select(DailyActivity).where(
        DailyActivity.user_id == user_id,
        DailyActivity.local_date >= first,
        DailyActivity.local_date <= last,
    )
    return (await session.scalars(statement)).all()


async def add_xp(
    session: AsyncSession, user_id: UUID, amount: int, reason: str, source_id: str
) -> bool:
    """Record an XP gain once. Returns False when that gain was already recorded."""
    statement = (
        insert(XpEntry)
        .values(user_id=user_id, amount=amount, reason=reason, source_id=source_id)
        .on_conflict_do_nothing(index_elements=["user_id", "reason", "source_id"])
        .returning(XpEntry.id)
    )
    return (await session.scalar(statement)) is not None


async def total_xp(session: AsyncSession, user_id: UUID) -> int:
    statement = select(func.coalesce(func.sum(XpEntry.amount), 0)).where(XpEntry.user_id == user_id)
    return int(await session.scalar(statement) or 0)


async def total_practice_seconds(session: AsyncSession, user_id: UUID) -> float:
    statement = select(
        func.coalesce(func.sum(DailyActivity.speaking_seconds + DailyActivity.listening_seconds), 0)
    ).where(DailyActivity.user_id == user_id)
    return float(await session.scalar(statement) or 0)
