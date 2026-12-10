"""Subscribers to learning events. Each event runs in its own database session."""

from echopath.core.db import SessionFactory
from echopath.core.events import EventBus
from echopath.core.redis import redis_client
from echopath.modules.gamification.dependencies import build_service
from echopath.modules.learning.events import ExerciseAttempted, LessonCompleted


async def on_exercise_attempted(event: ExerciseAttempted) -> None:
    async with SessionFactory() as session:
        await build_service(session, redis_client).record_practice(
            event.user_id, event.occurred_at, event.speaking_seconds, event.listening_seconds
        )


async def on_lesson_completed(event: LessonCompleted) -> None:
    async with SessionFactory() as session:
        await build_service(session, redis_client).record_lesson(
            event.user_id,
            lesson_id=event.lesson_id,
            run=event.run,
            xp_reward=event.xp_reward,
            first_completion=event.first_completion,
            estimated_minutes=event.estimated_minutes,
            at=event.occurred_at,
        )


def register_handlers(bus: EventBus) -> None:
    bus.subscribe(ExerciseAttempted, on_exercise_attempted)
    bus.subscribe(LessonCompleted, on_lesson_completed)
