"""Streak, freeze, XP and daily goal rules. Pure functions: no database, no clock.

See docs/architecture.md §6.3. A day is the learner's local date, in their time zone.
"""

import math
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

# A day counts for the streak with one completed lesson or 5 minutes spoken.
ACTIVE_SPEAKING_SECONDS = 300
# Everyone starts with one freeze and earns another every 7 streak days, holding at most 2.
STARTING_FREEZES = 1
FREEZE_EVERY_DAYS = 7
MAX_FREEZES = 2


def local_date(at: datetime, timezone: str) -> date:
    return at.astimezone(ZoneInfo(timezone)).date()


def is_active_day(lessons_completed: int, speaking_seconds: float) -> bool:
    return lessons_completed > 0 or speaking_seconds >= ACTIVE_SPEAKING_SECONDS


def lesson_xp(xp_reward: int, first_completion: bool) -> int:
    """Full reward the first time; replays still pay half, rounded up."""
    return xp_reward if first_completion else math.ceil(xp_reward / 2)


@dataclass(frozen=True, slots=True)
class StreakState:
    current: int = 0
    longest: int = 0
    last_active: date | None = None
    freezes: int = STARTING_FREEZES


@dataclass(frozen=True, slots=True)
class StreakUpdate:
    state: StreakState
    extended: bool
    frozen_days: tuple[date, ...] = ()
    freeze_earned: bool = False


def register_active_day(state: StreakState, day: date) -> StreakUpdate:
    """The learner became active on `day`: extend, bridge with freezes, or restart the streak."""
    last = state.last_active
    if last is not None and day <= last:
        return StreakUpdate(state, extended=False)

    freezes = state.freezes
    frozen: tuple[date, ...] = ()
    if last is None:
        current = 1
    else:
        missed = (day - last).days - 1
        if missed == 0:
            current = state.current + 1
        elif missed <= freezes:
            frozen = tuple(last + timedelta(days=offset) for offset in range(1, missed + 1))
            freezes -= missed
            current = state.current + 1
        else:
            current = 1

    earned = current % FREEZE_EVERY_DAYS == 0 and freezes < MAX_FREEZES
    if earned:
        freezes += 1
    new_state = replace(
        state,
        current=current,
        longest=max(state.longest, current),
        last_active=day,
        freezes=freezes,
    )
    return StreakUpdate(new_state, extended=True, frozen_days=frozen, freeze_earned=earned)


def visible_streak(state: StreakState, today: date) -> int:
    """The streak as the learner sees it today. Missed days are covered by freezes while they last.

    Freezes are only spent when the learner comes back (register_active_day), so no midnight job
    is needed: a streak that today's freezes can't bridge any more simply reads as 0.
    """
    if state.last_active is None:
        return 0
    missed = (today - state.last_active).days - 1
    if missed <= 0:
        return state.current
    return state.current if missed <= state.freezes else 0
