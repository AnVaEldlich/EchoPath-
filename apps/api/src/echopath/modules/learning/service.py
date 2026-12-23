from dataclasses import dataclass
from typing import Any
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from echopath.core.clock import Clock, utcnow
from echopath.core.errors import AppError
from echopath.core.events import bus
from echopath.core.export import columns, rows_for_user
from echopath.modules.curriculum.exercise_types import parse_payload, public_payload
from echopath.modules.curriculum.schemas import ExerciseData, LessonSummary, StageSummary
from echopath.modules.curriculum.service import CurriculumService
from echopath.modules.gamification.service import GamificationService
from echopath.modules.learning import repository
from echopath.modules.learning.evaluators import EVALUATORS
from echopath.modules.learning.events import ExerciseAttempted, LessonCompleted
from echopath.modules.learning.models import ExerciseAttempt, LessonProgress, StageProgress
from echopath.modules.learning.schemas import (
    AttemptIn,
    AttemptOut,
    ExerciseOut,
    GoalOut,
    LessonOut,
    LessonResultOut,
    LessonStatus,
    PathLessonOut,
    PathOut,
    PathStageOut,
    PathUnitOut,
    StageStatus,
)
from echopath.modules.onboarding.service import OnboardingService

# Stages of the C2 track open in phase 8 (ADR 0006); until then they show as "coming soon".
OPEN_TRACKS = frozenset({"c1"})

# Where a stage's hours come from (learning-methodology §4): new lessons and their review,
# and Free Talk. Only the parts that exist in the app are asked for (ADR 0014).
LESSONS_SHARE = 0.6
FREE_TALK_SHARE = 0.4
FREE_TALK_AVAILABLE = False


def unlock_hours(stage: StageSummary) -> float:
    """Practice hours the stage needs before the next one opens.

    Each published lesson carries its part of the stage goal, so the requirement grows with the
    content; with every planned lesson and Free Talk it is the whole `target_hours`.
    """
    published = len(_lessons(stage))
    written = min(1.0, published / stage.planned_lessons) if stage.planned_lessons else 1.0
    share = LESSONS_SHARE * written + (FREE_TALK_SHARE if FREE_TALK_AVAILABLE else 0.0)
    return round(stage.target_hours * share, 2)


@dataclass(frozen=True, slots=True)
class _PathState:
    stages: list[StageSummary]
    statuses: dict[str, LessonStatus]
    progress: dict[str, LessonProgress]
    current_lesson_id: str | None
    current_stage_id: str | None
    start_stage: int
    hours: dict[str, float]
    locked_by_hours: frozenset[str]
    practice_more: bool
    goal: GoalOut


def _lessons(stage: StageSummary) -> list[LessonSummary]:
    return [lesson for unit in stage.units for lesson in unit.lessons]


def _replay_choice(stage: StageSummary, progress: dict[str, LessonProgress]) -> str | None:
    """The completed lesson to practise again: the lowest best score, then the longest ago."""
    done = [
        progress[lesson.id]
        for lesson in _lessons(stage)
        if lesson.id in progress and progress[lesson.id].times_completed > 0
    ]
    if not done:
        return None
    pick = min(
        done, key=lambda row: (row.best_score or 0.0, row.last_completed_at or row.started_at)
    )
    return pick.lesson_id


def required_speaking_seconds(exercises: list[ExerciseData]) -> float:
    """What a lesson asks the learner to speak in one run: each spoken exercise's minimum."""
    total = sum(
        EVALUATORS[exercise.type].required_speaking_seconds(
            parse_payload(exercise.type, exercise.payload)
        )
        for exercise in exercises
    )
    return round(total, 1)


def _lesson_locked() -> AppError:
    return AppError("lesson_locked", "Complete the previous lesson first.", 403)


def _not_found(what: str) -> AppError:
    return AppError(f"{what}_not_found", f"That {what} does not exist.", 404)


class LearningService:
    def __init__(
        self,
        session: AsyncSession,
        curriculum: CurriculumService,
        onboarding: OnboardingService,
        gamification: GamificationService,
        clock: Clock = utcnow,
        *,
        unlock_all: bool = False,
    ) -> None:
        self._session = session
        # Admins see every stage and lesson open; business rules stay the same (ADR 0015).
        self._unlock_all = unlock_all
        self._gamification = gamification
        self._clock = clock
        self._curriculum = curriculum
        self._onboarding = onboarding

    async def _state(self, user_id: UUID) -> _PathState:
        """Unlock rules: a lesson opens when the previous one is done, and the first lesson of a
        stage also needs the practice hours of the stage before it (ADR 0013)."""
        profile = await self._onboarding.get_profile(user_id)
        if profile.start_stage is None:
            raise AppError("placement_required", "Take the placement test first.", 409)
        start = profile.start_stage
        stages = await self._curriculum.path(profile.domain)
        progress = {
            row.lesson_id: row
            for row in await repository.list_lesson_progress(self._session, user_id)
        }
        stage_rows = await repository.list_stage_progress(self._session, user_id)
        hours = {
            row.stage_id: (row.speaking_seconds + row.listening_seconds) / 3600
            for row in stage_rows
        }
        open_stages = [stage for stage in stages if stage.track in OPEN_TRACKS]
        statuses: dict[str, LessonStatus] = {}
        # Stages below the placement stay open for practice; the line starts at `start`.
        earlier = [stage for stage in open_stages if stage.position < start]
        for stage in earlier:
            for lesson in _lessons(stage):
                statuses[lesson.id] = self._status(progress.get(lesson.id), unlocked=True)

        current: tuple[str, str] | None = None
        locked_by_hours: set[str] = set()
        previous_done = True
        hours_open = True
        last_open: StageSummary | None = None
        previous: StageSummary | None = None
        for stage in (stage for stage in open_stages if stage.position >= start):
            if previous is not None and hours.get(previous.id, 0.0) < unlock_hours(previous):
                hours_open = False
            if not hours_open and not self._unlock_all:
                locked_by_hours.add(stage.id)
            elif _lessons(stage):
                last_open = stage
            for lesson in _lessons(stage):
                unlocked = (previous_done and hours_open) or self._unlock_all
                status = self._status(progress.get(lesson.id), unlocked=unlocked)
                statuses[lesson.id] = status
                if current is None and status in ("available", "in_progress"):
                    current = (stage.id, lesson.id)
                previous_done = status == "completed"
            previous = stage

        if self._unlock_all:
            # Admins (ADR 0015): the stages that are not out yet open too, to build them.
            for stage in stages:
                if stage.track in OPEN_TRACKS:
                    continue
                for lesson in _lessons(stage):
                    statuses[lesson.id] = self._status(progress.get(lesson.id), unlocked=True)

        practice_more = False
        lesson_id: str | None = current[1] if current else None
        placed = next((stage.id for stage in stages if stage.position == start), None)
        current_stage = current[0] if current else placed
        if current is None and last_open is not None:
            short = hours.get(last_open.id, 0.0) < unlock_hours(last_open)
            if short:
                # Every open lesson is done but the stage still needs hours: practise again.
                practice_more = True
                current_stage = last_open.id
                lesson_id = _replay_choice(last_open, progress)
        if lesson_id is None:
            # The placed stage has no lessons yet: offer the earlier ones meanwhile.
            lesson_id = next(
                (
                    lesson.id
                    for stage in earlier
                    for lesson in _lessons(stage)
                    if statuses[lesson.id] in ("available", "in_progress")
                ),
                None,
            )
        # The learner's goal: the researched hours from their stage to the level they chose.
        goal_tracks = {"c1"} if profile.target_level == "C1" else {"c1", "c2"}
        goal_stages = [s for s in stages if s.position >= start and s.track in goal_tracks]
        goal = GoalOut(
            target_level=profile.target_level,
            hours=sum(s.target_hours for s in goal_stages),
            practice_hours=round(sum(hours.values()), 2),
            speaking_hours=round(sum(row.speaking_seconds for row in stage_rows) / 3600, 2),
        )
        return _PathState(
            stages,
            statuses,
            progress,
            lesson_id,
            current_stage,
            start,
            hours,
            frozenset(locked_by_hours),
            practice_more,
            goal,
        )

    @staticmethod
    def _status(row: LessonProgress | None, *, unlocked: bool) -> LessonStatus:
        if row is not None and row.times_completed > 0:
            return "completed"
        if row is not None:
            return "in_progress"
        return "available" if unlocked else "locked"

    async def path(self, user_id: UUID) -> PathOut:
        state = await self._state(user_id)
        hours = state.hours
        stages: list[PathStageOut] = []
        for stage in state.stages:
            lesson_statuses = [
                state.statuses.get(lesson.id, "locked")
                for unit in stage.units
                for lesson in unit.lessons
            ]
            stage_status: StageStatus
            if self._unlock_all and not lesson_statuses:
                # Admins see every stage open; one with nothing written yet is still to come.
                stage_status = "coming_soon"
            elif stage.track not in OPEN_TRACKS and not (self._unlock_all and lesson_statuses):
                stage_status = "coming_soon"
            elif (
                lesson_statuses
                and all(s == "completed" for s in lesson_statuses)
                and hours.get(stage.id, 0.0) >= unlock_hours(stage)
            ):
                # Done means every lesson and the stage's practice hours.
                stage_status = "completed"
            elif (
                stage.id == state.current_stage_id
                or stage.position < state.start_stage
                or any(s != "locked" for s in lesson_statuses)
            ):
                # Stages below the placement stay open even before their lessons exist.
                stage_status = "active"
            else:
                stage_status = "locked"
            stages.append(
                PathStageOut(
                    id=stage.id,
                    position=stage.position,
                    track="c2" if stage.track == "c2" else "c1",
                    level=stage.level,
                    title=stage.title,
                    target_hours=stage.target_hours,
                    practice_hours=round(hours.get(stage.id, 0.0), 2),
                    unlock_hours=unlock_hours(stage),
                    hours_met=hours.get(stage.id, 0.0) >= unlock_hours(stage),
                    locked_by_hours=stage.id in state.locked_by_hours,
                    status=stage_status,
                    units=[
                        PathUnitOut(
                            id=unit.id,
                            title=unit.title,
                            lessons=[
                                PathLessonOut(
                                    id=lesson.id,
                                    title=lesson.title,
                                    kind=lesson.kind,
                                    estimated_minutes=lesson.estimated_minutes,
                                    xp_reward=lesson.xp_reward,
                                    status=state.statuses.get(lesson.id, "locked"),
                                    best_score=(
                                        row.best_score
                                        if (row := state.progress.get(lesson.id))
                                        else None
                                    ),
                                )
                                for lesson in unit.lessons
                            ],
                        )
                        for unit in stage.units
                    ],
                )
            )
        return PathOut(
            stages=stages,
            current_lesson_id=state.current_lesson_id,
            current_stage_id=state.current_stage_id,
            practice_more=state.practice_more,
            goal=state.goal,
            unlocked_all=self._unlock_all,
        )

    async def lesson(self, user_id: UUID, lesson_id: str) -> LessonOut:
        detail = await self._curriculum.get_lesson(lesson_id)
        if detail is None:
            raise _not_found("lesson")
        state = await self._state(user_id)
        status = state.statuses.get(lesson_id, "locked")
        if status == "locked":
            raise _lesson_locked()
        row = state.progress.get(lesson_id)
        start = row.current_exercise_index if row and status == "in_progress" else 0
        run = row.times_completed + 1 if row else 1
        spoken, _ = await repository.lesson_seconds(self._session, user_id, lesson_id, run=run)
        return LessonOut(
            id=detail.id,
            title=detail.title,
            kind=detail.kind,
            estimated_minutes=detail.estimated_minutes,
            xp_reward=detail.xp_reward,
            unit_title=detail.unit_title,
            stage_title=detail.stage_title,
            status=status,
            # == len(exercises) when every exercise is answered: the player just finishes.
            start_index=min(start, len(detail.exercises)),
            min_speaking_seconds=required_speaking_seconds(detail.exercises),
            spoken_seconds=round(spoken, 1),
            exercises=[
                ExerciseOut(
                    id=exercise.id,
                    position=exercise.position,
                    type=exercise.type,
                    payload=public_payload(exercise.type, exercise.payload),
                    media=exercise.media,
                )
                for exercise in detail.exercises
            ],
        )

    async def record_attempt(self, user_id: UUID, body: AttemptIn) -> AttemptOut:
        """Grade and store one attempt. Retrying with the same client_attempt_id is a no-op."""
        existing = await repository.get_attempt_by_client_id(
            self._session, user_id, body.client_attempt_id
        )
        if existing is not None:
            return _attempt_out(existing)

        exercise = await self._curriculum.get_exercise(body.exercise_id)
        if exercise is None:
            raise _not_found("exercise")
        state = await self._state(user_id)
        if state.statuses.get(exercise.lesson_id, "locked") == "locked":
            raise _lesson_locked()

        evaluator = EVALUATORS[exercise.type]
        payload = parse_payload(exercise.type, exercise.payload)
        max_speaking = evaluator.max_speaking_seconds(payload)
        max_listening = evaluator.max_listening_seconds(payload)
        try:
            answer = evaluator.answer_model.model_validate(body.answer)
            speaking = min(body.speaking_seconds, max_speaking)
            listening = min(body.listening_seconds, max_listening)
            evaluation = evaluator.evaluate(payload, answer, speaking)
        except (ValidationError, ValueError) as exc:
            raise AppError("invalid_answer", "That answer can't be checked.", 422) from exc
        if getattr(answer, "skipped", False):
            speaking = 0.0

        now = self._clock()
        # Attempts of one lesson take turns from here on (concurrent requests, retries).
        progress = await repository.lock_lesson_progress(
            self._session, user_id, exercise.lesson_id, now=now
        )
        existing = await repository.get_attempt_by_client_id(
            self._session, user_id, body.client_attempt_id
        )
        if existing is not None:  # the same attempt arrived twice at once
            stored = _attempt_out(existing)
            await self._session.rollback()
            return stored

        run = progress.times_completed + 1
        # One exercise logs at most its cap per run, however many times it is answered.
        logged_speaking, logged_listening = await repository.exercise_seconds(
            self._session, user_id, exercise.id, run=run
        )
        speaking = max(0.0, min(speaking, max_speaking - logged_speaking))
        listening = max(0.0, min(listening, max_listening - logged_listening))

        attempt = ExerciseAttempt(
            user_id=user_id,
            client_attempt_id=body.client_attempt_id,
            exercise_id=exercise.id,
            lesson_id=exercise.lesson_id,
            run=run,
            answer=answer.model_dump(),
            score=evaluation.score,
            correct=evaluation.correct,
            feedback=evaluation.feedback,
            speaking_seconds=round(speaking, 2),
            listening_seconds=round(listening, 2),
            created_at=now,
        )
        # Positions are 1-based, so the next exercise to show has index == position.
        # Going back to an earlier exercise does not move the resume point back.
        progress.current_exercise_index = max(progress.current_exercise_index, exercise.position)
        self._session.add(attempt)
        stage_id = self._stage_of(exercise.lesson_id, state)
        if stage_id is not None and speaking + listening > 0:
            stage = await repository.lock_stage_progress(self._session, user_id, stage_id)
            stage.speaking_seconds += speaking
            stage.listening_seconds += listening
        await self._session.commit()
        await bus.publish(
            ExerciseAttempted(user_id, exercise.lesson_id, speaking, listening, occurred_at=now)
        )
        return _attempt_out(attempt)

    async def reset_stage(self, user_id: UUID, stage_id: str) -> None:
        """Starts the stage the learner is in again: its lessons, answers and hours.

        XP, the streak, daily activity and recordings stay: they are history, not progress.
        """
        state = await self._state(user_id)
        if stage_id != state.current_stage_id:
            raise AppError("stage_not_current", "You can only reset the stage you are in.", 409)
        stage = next(item for item in state.stages if item.id == stage_id)
        lesson_ids = [lesson.id for lesson in _lessons(stage)]
        await repository.reset_stage(self._session, user_id, stage_id, lesson_ids)
        await self._session.commit()

    async def complete_lesson(self, user_id: UUID, lesson_id: str) -> LessonResultOut:
        detail = await self._curriculum.get_lesson(lesson_id)
        if detail is None:
            raise _not_found("lesson")
        state = await self._state(user_id)
        if state.statuses.get(lesson_id, "locked") == "locked":
            raise _lesson_locked()
        # Locked until commit, so two completions sent together count once.
        progress = await repository.lock_existing_lesson_progress(self._session, user_id, lesson_id)
        if progress is None:
            raise AppError("lesson_incomplete", "Finish every exercise first.", 400)

        # Attempts belong to a run: the first time through, then each replay.
        run = progress.times_completed + 1
        best = await repository.best_scores(self._session, user_id, lesson_id, run=run)
        if progress.times_completed > 0 and not best:
            # Retry of a completion that already happened: same result, nothing counted twice.
            return await self._result(user_id, detail.id, detail.xp_reward, progress, False)
        missing = [e.position for e in detail.exercises if e.id not in best]
        if missing:
            raise AppError(
                "lesson_incomplete", "Finish every exercise first.", 400, {"missing": missing}
            )
        required = required_speaking_seconds(detail.exercises)
        spoken, _ = await repository.lesson_seconds(self._session, user_id, lesson_id, run=run)
        if spoken + 0.05 < required:
            raise AppError(
                "not_enough_speaking",
                "Speak a little more to finish this lesson.",
                400,
                {"required_seconds": required, "spoken_seconds": round(spoken, 1)},
            )

        score = round(sum(best[e.id] for e in detail.exercises) / len(detail.exercises), 2)
        first = progress.times_completed == 0
        now = self._clock()
        progress.status = "completed"
        progress.times_completed += 1
        progress.best_score = max(progress.best_score or 0.0, score)
        progress.last_score = score
        progress.current_exercise_index = 0
        progress.first_completed_at = progress.first_completed_at or now
        progress.last_completed_at = now
        await self._session.commit()
        await bus.publish(
            LessonCompleted(
                user_id=user_id,
                lesson_id=lesson_id,
                score=score,
                xp_reward=detail.xp_reward,
                first_completion=first,
                run=progress.times_completed,
                estimated_minutes=detail.estimated_minutes,
                occurred_at=now,
            )
        )
        return await self._result(user_id, detail.id, detail.xp_reward, progress, first)

    async def export_for_user(self, user_id: UUID) -> dict[str, Any]:
        """Lessons, stages and every answer, for the personal data export."""
        session = self._session
        lessons = await rows_for_user(
            session, LessonProgress, user_id, order_by=LessonProgress.started_at
        )
        stages = await rows_for_user(session, StageProgress, user_id)
        attempts = await rows_for_user(
            session, ExerciseAttempt, user_id, order_by=ExerciseAttempt.id
        )
        return {
            "lessons": [columns(row) for row in lessons],
            "stages": [columns(row) for row in stages],
            "attempts": [columns(row, hide={"client_attempt_id"}) for row in attempts],
        }

    async def _result(
        self, user_id: UUID, lesson_id: str, xp: int, progress: LessonProgress, first: bool
    ) -> LessonResultOut:
        # `times_completed` is the run just finished (or, on a retry, the one already done).
        speaking, listening = await repository.lesson_seconds(
            self._session, user_id, lesson_id, run=progress.times_completed
        )
        next_state = await self._state(user_id)
        return LessonResultOut(
            lesson_id=lesson_id,
            score=progress.last_score or 0.0,
            first_completion=first,
            xp_reward=xp,
            speaking_seconds=round(speaking, 1),
            listening_seconds=round(listening, 1),
            next_lesson_id=next_state.current_lesson_id,
            daily_goal_reached=await self._gamification.goal_reached_by(
                user_id, lesson_id, progress.times_completed
            ),
        )

    def _stage_of(self, lesson_id: str, state: _PathState) -> str | None:
        for stage in state.stages:
            for unit in stage.units:
                if any(lesson.id == lesson_id for lesson in unit.lessons):
                    return stage.id
        return None


def _attempt_out(attempt: ExerciseAttempt) -> AttemptOut:
    return AttemptOut(
        exercise_id=attempt.exercise_id,
        score=attempt.score,
        correct=attempt.correct,
        feedback=attempt.feedback,
        speaking_seconds=attempt.speaking_seconds,
        listening_seconds=attempt.listening_seconds,
    )
