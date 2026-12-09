from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ExerciseAttempted:
    """Practice time logged; gamification (E07) turns it into the daily goal and streak."""

    user_id: UUID
    lesson_id: str
    speaking_seconds: float
    listening_seconds: float


@dataclass(frozen=True, slots=True)
class LessonCompleted:
    user_id: UUID
    lesson_id: str
    score: float
    xp_reward: int
    first_completion: bool
