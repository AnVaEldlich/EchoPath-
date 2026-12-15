from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from echopath.modules.onboarding.models import LearnerProfile


async def get_profile(session: AsyncSession, user_id: UUID) -> LearnerProfile | None:
    return await session.get(LearnerProfile, user_id)
