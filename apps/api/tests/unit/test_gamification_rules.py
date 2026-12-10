from datetime import UTC, date, datetime

from echopath.modules.gamification.rules import (
    StreakState,
    is_active_day,
    lesson_xp,
    local_date,
    register_active_day,
    visible_streak,
)

MON, TUE, WED, THU, FRI = (date(2026, 12, day) for day in (7, 8, 9, 10, 11))


def test_local_date_follows_the_learner_time_zone() -> None:
    at = datetime(2026, 12, 8, 4, 30, tzinfo=UTC)  # 23:30 on the 7th in Bogota

    assert local_date(at, "America/Bogota") == MON
    assert local_date(at, "Europe/Madrid") == TUE


def test_a_lesson_or_five_minutes_spoken_make_an_active_day() -> None:
    assert is_active_day(lessons_completed=1, speaking_seconds=0)
    assert is_active_day(lessons_completed=0, speaking_seconds=300)
    assert not is_active_day(lessons_completed=0, speaking_seconds=299)


def test_replays_pay_half_the_xp_rounded_up() -> None:
    assert lesson_xp(15, first_completion=True) == 15
    assert lesson_xp(15, first_completion=False) == 8


def test_first_active_day_starts_the_streak() -> None:
    update = register_active_day(StreakState(), MON)

    assert (update.state.current, update.state.longest, update.extended) == (1, 1, True)


def test_consecutive_days_extend_and_same_day_does_not() -> None:
    state = register_active_day(StreakState(), MON).state

    tuesday = register_active_day(state, TUE)
    again = register_active_day(tuesday.state, TUE)

    assert tuesday.state.current == 2
    assert again.extended is False and again.state.current == 2


def test_a_freeze_bridges_one_missed_day() -> None:
    state = register_active_day(StreakState(freezes=1), MON).state

    update = register_active_day(state, WED)

    assert update.state.current == 2
    assert update.frozen_days == (TUE,)
    assert update.state.freezes == 0


def test_more_missed_days_than_freezes_restart_the_streak() -> None:
    state = StreakState(current=5, longest=5, last_active=MON, freezes=1)

    update = register_active_day(state, THU)

    assert (update.state.current, update.state.longest) == (1, 5)
    assert update.frozen_days == ()
    assert update.state.freezes == 1


def test_every_seventh_day_earns_a_freeze_up_to_two() -> None:
    six = StreakState(current=6, longest=6, last_active=MON, freezes=1)
    full = StreakState(current=13, longest=13, last_active=MON, freezes=2)

    assert register_active_day(six, TUE).state.freezes == 2
    assert register_active_day(full, TUE).freeze_earned is False


def test_visible_streak_survives_while_freezes_cover_the_gap() -> None:
    state = StreakState(current=4, longest=4, last_active=MON, freezes=1)

    assert visible_streak(state, TUE) == 4  # nothing missed yet
    assert visible_streak(state, WED) == 4  # Tuesday will be frozen
    assert visible_streak(state, THU) == 0  # two days missed, one freeze
    assert visible_streak(StreakState(), FRI) == 0
