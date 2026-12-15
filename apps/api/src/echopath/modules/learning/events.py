from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ExerciseAttempted:
    """Practice time logged; gamification adds it to the learner's day."""

    user_id: UUID
    lesson_id: str
    speaking_seconds: float
    listening_seconds: float
    occurred_at: datetime


@dataclass(frozen=True, slots=True)
class LessonCompleted:
    user_id: UUID
    lesson_id: str
    score: float
    xp_reward: int
    first_completion: bool
    # How many times the lesson has been completed, this one included (1 = first time).
    run: int
    estimated_minutes: int
    occurred_at: datetime
