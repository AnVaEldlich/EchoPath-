from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from echopath.core.errors import AppError
from echopath.core.export import columns, rows_for_user
from echopath.modules.gamification import repository
from echopath.modules.gamification.models import DailyActivity, Streak, XpEntry
from echopath.modules.gamification.rules import (
    StreakState,
    is_active_day,
    lesson_xp,
    local_date,
    register_active_day,
    visible_streak,
)
from echopath.modules.gamification.schemas import DayOut, StreakOut, SummaryOut, TodayOut
from echopath.modules.identity.service import IdentityService
from echopath.modules.onboarding.service import OnboardingService

LESSON_COMPLETED = "lesson_completed"


def _state(streak: Streak | None) -> StreakState:
    if streak is None:
        return StreakState()
    return StreakState(
        current=streak.current_length,
        longest=streak.longest_length,
        last_active=streak.last_active_date,
        freezes=streak.freezes_available,
    )


def _active(row: DailyActivity | None) -> bool:
    return row is not None and is_active_day(row.lessons_completed, row.speaking_seconds)


class GamificationService:
    """XP, daily goal and streak. Fed by learning events; read through the summary."""

    def __init__(
        self, session: AsyncSession, identity: IdentityService, onboarding: OnboardingService
    ) -> None:
        self._session = session
        self._identity = identity
        self._onboarding = onboarding

    async def _timezone(self, user_id: UUID, at: datetime) -> str | None:
        # Applies a pending time zone change that was due at `at` (identity owns that rule).
        user = await self._identity.get_active_user(user_id, now=at)
        return user.timezone if user else None

    async def record_practice(
        self, user_id: UUID, at: datetime, speaking_seconds: float, listening_seconds: float
    ) -> None:
        timezone = await self._timezone(user_id, at)
        if timezone is None or speaking_seconds + listening_seconds <= 0:
            return
        day = local_date(at, timezone)
        row = await repository.lock_day(self._session, user_id, day)
        row.speaking_seconds += speaking_seconds
        row.listening_seconds += listening_seconds
        await self._touch_streak(user_id, row)
        await self._session.commit()

    async def record_lesson(
        self,
        user_id: UUID,
        *,
        lesson_id: str,
        run: int,
        xp_reward: int,
        first_completion: bool,
        estimated_minutes: int,
        at: datetime,
    ) -> None:
        timezone = await self._timezone(user_id, at)
        if timezone is None:
            return
        amount = lesson_xp(xp_reward, first_completion)
        if not await repository.add_xp(
            self._session, user_id, amount, LESSON_COMPLETED, f"{lesson_id}#{run}"
        ):
            await self._session.rollback()
            return  # this completion was already counted
        day = local_date(at, timezone)
        row = await repository.lock_day(self._session, user_id, day)
        row.xp += amount
        row.lessons_completed += 1
        row.practice_seconds += estimated_minutes * 60
        goal_minutes = (await self._onboarding.get_profile(user_id)).daily_goal_minutes
        if row.goal_met_at is None and row.practice_seconds >= goal_minutes * 60:
            row.goal_met_at = at
            row.goal_met_ref = f"{lesson_id}#{run}"
        await self._touch_streak(user_id, row)
        await self._session.commit()

    async def goal_reached_by(self, user_id: UUID, lesson_id: str, run: int) -> bool:
        """True when that completion is the one that met the learner's daily goal.

        Stored, not recomputed, so a retried request gets the same answer as the first one.
        """
        return await repository.goal_met_by(self._session, user_id, f"{lesson_id}#{run}")

    async def _touch_streak(self, user_id: UUID, row: DailyActivity) -> None:
        if not _active(row):
            return
        streak = await repository.lock_streak(self._session, user_id)
        update = register_active_day(_state(streak), row.local_date)
        if not update.extended:
            return
        streak.current_length = update.state.current
        streak.longest_length = update.state.longest
        streak.last_active_date = update.state.last_active
        streak.freezes_available = update.state.freezes
        for frozen_day in update.frozen_days:
            (await repository.lock_day(self._session, user_id, frozen_day)).freeze_used = True

    async def export_for_user(self, user_id: UUID) -> dict[str, Any]:
        """Streak, each practised day and every XP entry, for the personal data export."""
        streak = await repository.get_streak(self._session, user_id)
        days = await rows_for_user(
            self._session, DailyActivity, user_id, order_by=DailyActivity.local_date
        )
        xp = await rows_for_user(self._session, XpEntry, user_id, order_by=XpEntry.id)
        return {
            "streak": columns(streak) if streak else None,
            "days": [columns(row) for row in days],
            "xp": [columns(row) for row in xp],
        }

    async def summary(self, user_id: UUID, now: datetime) -> SummaryOut:
        timezone = await self._timezone(user_id, now)
        if timezone is None:
            raise AppError("not_authenticated", "Sign in to continue.", 401)
        goal_minutes = (await self._onboarding.get_profile(user_id)).daily_goal_minutes
        today = local_date(now, timezone)
        week_days = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
        rows = {
            row.local_date: row
            for row in await repository.list_days(self._session, user_id, week_days[0], today)
        }
        state = _state(await repository.get_streak(self._session, user_id))
        current = visible_streak(state, today)
        row = rows.get(today)
        active_today = _active(row)
        practice_minutes = int((row.practice_seconds if row else 0) // 60)

        return SummaryOut(
            total_xp=await repository.total_xp(self._session, user_id),
            total_practice_hours=round(
                await repository.total_practice_seconds(self._session, user_id) / 3600, 2
            ),
            today=TodayOut(
                date=today,
                xp=row.xp if row else 0,
                practice_minutes=practice_minutes,
                goal_minutes=goal_minutes,
                goal_met=row is not None
                and (row.goal_met_at is not None or practice_minutes >= goal_minutes),
                lessons_completed=row.lessons_completed if row else 0,
                speaking_minutes=round((row.speaking_seconds if row else 0) / 60, 1),
                listening_minutes=round((row.listening_seconds if row else 0) / 60, 1),
            ),
            streak=StreakOut(
                current=current,
                longest=state.longest,
                freezes_available=state.freezes,
                active_today=active_today,
                at_risk=current > 0 and not active_today,
            ),
            week=[
                DayOut(
                    date=day,
                    active=_active(rows.get(day)),
                    frozen=bool((day_row := rows.get(day)) and day_row.freeze_used),
                    goal_met=bool(day_row and day_row.goal_met_at),
                )
                for day in week_days
            ],
        )
