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
from echopath.modules.curriculum.schemas import LessonSummary, StageSummary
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


@dataclass(frozen=True, slots=True)
class _PathState:
    stages: list[StageSummary]
    statuses: dict[str, LessonStatus]
    progress: dict[str, LessonProgress]
    current_lesson_id: str | None
    current_stage_id: str | None
    start_stage: int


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
    ) -> None:
        self._session = session
        self._gamification = gamification
        self._clock = clock
        self._curriculum = curriculum
        self._onboarding = onboarding

    async def _state(self, user_id: UUID) -> _PathState:
        """Unlock rule (phase 1): the path is one line; a lesson opens when the previous is done."""
        profile = await self._onboarding.get_profile(user_id)
        if profile.start_stage is None:
            raise AppError("placement_required", "Take the placement test first.", 409)
        start = profile.start_stage
        stages = await self._curriculum.path(profile.domain)
        progress = {
            row.lesson_id: row
            for row in await repository.list_lesson_progress(self._session, user_id)
        }
        open_stages = [stage for stage in stages if stage.track in OPEN_TRACKS]
        # Stages below the placement stay open for practice; the line starts at `start`.
        earlier: list[tuple[str, LessonSummary]] = [
            (stage.id, lesson)
            for stage in open_stages
            if stage.position < start
            for unit in stage.units
            for lesson in unit.lessons
        ]
        sequence: list[tuple[str, LessonSummary]] = [
            (stage.id, lesson)
            for stage in open_stages
            if stage.position >= start
            for unit in stage.units
            for lesson in unit.lessons
        ]
        statuses: dict[str, LessonStatus] = {}
        current: tuple[str, str] | None = None
        fallback: tuple[str, str] | None = None
        for _, lesson in earlier:
            statuses[lesson.id] = self._status(progress.get(lesson.id), unlocked=True)
        previous_done = True
        for stage_id, lesson in sequence:
            status = self._status(progress.get(lesson.id), unlocked=previous_done)
            statuses[lesson.id] = status
            if current is None and status in ("available", "in_progress"):
                current = (stage_id, lesson.id)
            previous_done = status == "completed"
        if current is None:
            # The placed stage has no lessons yet: offer the earlier ones meanwhile.
            fallback = next(
                (
                    (stage_id, lesson.id)
                    for stage_id, lesson in earlier
                    if statuses[lesson.id] in ("available", "in_progress")
                ),
                None,
            )
        placed = next((stage.id for stage in stages if stage.position == start), None)
        current_stage = current[0] if current else placed
        lesson_id = current[1] if current else (fallback[1] if fallback else None)
        return _PathState(stages, statuses, progress, lesson_id, current_stage, start)

    @staticmethod
    def _status(row: LessonProgress | None, *, unlocked: bool) -> LessonStatus:
        if row is not None and row.times_completed > 0:
            return "completed"
        if row is not None:
            return "in_progress"
        return "available" if unlocked else "locked"

    async def path(self, user_id: UUID) -> PathOut:
        state = await self._state(user_id)
        hours = {
            row.stage_id: (row.speaking_seconds + row.listening_seconds) / 3600
            for row in await repository.list_stage_progress(self._session, user_id)
        }
        stages: list[PathStageOut] = []
        for stage in state.stages:
            lesson_statuses = [
                state.statuses.get(lesson.id, "locked")
                for unit in stage.units
                for lesson in unit.lessons
            ]
            stage_status: StageStatus
            if stage.track not in OPEN_TRACKS:
                stage_status = "coming_soon"
            elif lesson_statuses and all(s == "completed" for s in lesson_statuses):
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
