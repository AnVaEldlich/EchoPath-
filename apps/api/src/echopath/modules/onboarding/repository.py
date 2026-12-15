from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from echopath.modules.onboarding.models import LearnerProfile, PlacementTest


async def get_profile(session: AsyncSession, user_id: UUID) -> LearnerProfile | None:
    return await session.get(LearnerProfile, user_id)


async def latest_placement(session: AsyncSession, user_id: UUID) -> PlacementTest | None:
    statement = (
        select(PlacementTest)
        .where(PlacementTest.user_id == user_id)
        .order_by(PlacementTest.started_at.desc(), PlacementTest.id.desc())
        .limit(1)
    )
    return await session.scalar(statement)


async def get_placement(
    session: AsyncSession, test_id: UUID, *, for_update: bool = False
) -> PlacementTest | None:
    """`for_update` locks the row until commit, so answers sent together are all kept."""
    if not for_update:
        return await session.get(PlacementTest, test_id)
    statement = (
        select(PlacementTest)
        .where(PlacementTest.id == test_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return await session.scalar(statement)
