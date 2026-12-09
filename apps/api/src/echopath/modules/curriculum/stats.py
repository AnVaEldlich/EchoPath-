"""How much content is written versus the plan in docs/sizing.md (ADR 0007)."""

from collections import Counter
from dataclasses import dataclass

from echopath.modules.curriculum.content_schema import Curriculum


@dataclass(frozen=True, slots=True)
class StageStats:
    stage_id: str
    track: str
    level: str
    target_hours: int
    planned_lessons: int
    lessons: int
    units: int
    exercises: int
    lesson_minutes: int

    @property
    def coverage(self) -> float:
        return self.lessons / self.planned_lessons if self.planned_lessons else 0.0


@dataclass(frozen=True, slots=True)
class ContentStats:
    stages: list[StageStats]
    exercises_by_type: dict[str, int]
    lessons_by_domain: dict[str, int]

    def total(self, track: str | None = None) -> tuple[int, int]:
        """(lessons written, lessons planned) for one track or all of them."""
        rows = [s for s in self.stages if track is None or s.track == track]
        return sum(s.lessons for s in rows), sum(s.planned_lessons for s in rows)


def content_stats(curriculum: Curriculum) -> ContentStats:
    stages: list[StageStats] = []
    by_type: Counter[str] = Counter()
    by_domain: Counter[str] = Counter()
    for loaded in curriculum.stages:
        lessons = [lesson for unit in loaded.units for lesson in unit.lessons]
        for unit in loaded.units:
            by_domain[unit.unit.domain or "all"] += len(unit.lessons)
        for lesson in lessons:
            by_type.update(exercise.type for exercise in lesson.exercises)
        stage = loaded.stage
        stages.append(
            StageStats(
                stage_id=stage.id,
                track=stage.track,
                level=stage.level,
                target_hours=stage.target_hours,
                planned_lessons=stage.planned_lessons,
                lessons=len(lessons),
                units=len(loaded.units),
                exercises=sum(len(lesson.exercises) for lesson in lessons),
                lesson_minutes=sum(lesson.estimated_minutes for lesson in lessons),
            )
        )
    return ContentStats(
        stages=stages, exercises_by_type=dict(by_type), lessons_by_domain=dict(by_domain)
    )


def render_stats(stats: ContentStats) -> str:
    header = f"{'stage':<36} {'level':<5} {'hours':>5} {'lessons':>12} {'cover':>6} {'units':>5}"
    lines = [header, "-" * len(header)]
    for s in stats.stages:
        written = f"{s.lessons}/{s.planned_lessons}"
        lines.append(
            f"{s.stage_id:<36} {s.level:<5} {s.target_hours:>5} {written:>12} "
            f"{s.coverage:>6.0%} {s.units:>5}"
        )
    lines.append("-" * len(header))
    for label, track in (("C1 track", "c1"), ("C2 track", "c2"), ("Total", None)):
        done, planned = stats.total(track)
        share = done / planned if planned else 0.0
        lines.append(f"{label:<36} {'':<5} {'':>5} {f'{done}/{planned}':>12} {share:>6.0%}")
    if stats.exercises_by_type:
        types = ", ".join(f"{k} {v}" for k, v in sorted(stats.exercises_by_type.items()))
        lines.append(f"\nExercises by type: {types}")
    if stats.lessons_by_domain:
        domains = ", ".join(f"{k} {v}" for k, v in sorted(stats.lessons_by_domain.items()))
        lines.append(f"Lessons by domain: {domains}")
    return "\n".join(lines)
