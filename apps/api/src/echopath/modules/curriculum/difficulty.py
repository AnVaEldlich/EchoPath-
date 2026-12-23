"""Checks that difficulty grows from stage to stage (docs/progresion-de-dificultad.md).

The bounds are design targets, not grading rules: they flag a stage whose lessons are easier
than its level says, or that is not harder than the previous one.
"""

import itertools
from dataclasses import dataclass, field
from statistics import mean

from echopath.modules.curriculum.content_schema import Curriculum, LessonFile


@dataclass(frozen=True, slots=True)
class Bounds:
    """Per-stage expectations. `scaffold_max` is a ceiling; the rest are floors."""

    shadowing_words: int
    speak_max_seconds: int
    scaffold_max: float
    exercises: float


# Floors sit a little under the ranges in the guide, so honest variation does not trip them.
BOUNDS: dict[int, Bounds] = {
    1: Bounds(shadowing_words=25, speak_max_seconds=90, scaffold_max=4.0, exercises=5.0),
    2: Bounds(shadowing_words=45, speak_max_seconds=120, scaffold_max=5.0, exercises=7.0),
    3: Bounds(shadowing_words=70, speak_max_seconds=180, scaffold_max=3.5, exercises=7.5),
    4: Bounds(shadowing_words=95, speak_max_seconds=240, scaffold_max=3.0, exercises=8.0),
    5: Bounds(shadowing_words=130, speak_max_seconds=300, scaffold_max=2.0, exercises=8.5),
    6: Bounds(shadowing_words=180, speak_max_seconds=420, scaffold_max=1.0, exercises=8.5),
    7: Bounds(shadowing_words=230, speak_max_seconds=540, scaffold_max=0.5, exercises=9.0),
}


@dataclass(frozen=True, slots=True)
class StageDifficulty:
    order: int
    stage_id: str
    lessons: int
    exercises: float
    shadowing_words: float | None
    speak_max_seconds: float | None
    scaffold: float | None
    warnings: list[str] = field(default_factory=list)


def _metrics(lessons: list[LessonFile]) -> tuple[float, float | None, float | None, float | None]:
    shadow: list[int] = []
    speak: list[int] = []
    scaffold: list[int] = []
    for lesson in lessons:
        for exercise in lesson.exercises:
            payload = exercise.payload
            if exercise.type == "shadowing":
                shadow.append(len(str(payload.get("audio", {}).get("text", "")).split()))
            elif exercise.type == "speak_prompt":
                speak.append(int(payload.get("max_seconds", 90)))
                scaffold.append(len(payload.get("target_language", [])))
    return (
        mean(len(lesson.exercises) for lesson in lessons),
        mean(shadow) if shadow else None,
        mean(speak) if speak else None,
        mean(scaffold) if scaffold else None,
    )


def difficulty_report(curriculum: Curriculum) -> list[StageDifficulty]:
    """One row per stage that has lessons; warnings explain what is off."""
    rows: list[StageDifficulty] = []
    for loaded in curriculum.stages:
        lessons = [lesson for unit in loaded.units for lesson in unit.lessons]
        if not lessons:
            continue
        order = loaded.stage.order
        exercises, words, speak, scaffold = _metrics(lessons)
        warnings: list[str] = []
        bounds = BOUNDS.get(order)
        if bounds:
            if words is not None and words < bounds.shadowing_words:
                warnings.append(
                    f"shadowing texts average {words:.0f} words (min {bounds.shadowing_words})"
                )
            if speak is not None and speak < bounds.speak_max_seconds:
                warnings.append(
                    f"spoken answers allow {speak:.0f} s (min {bounds.speak_max_seconds})"
                )
            if scaffold is not None and scaffold > bounds.scaffold_max:
                warnings.append(
                    f"{scaffold:.1f} target phrases per answer (max {bounds.scaffold_max})"
                )
            if exercises < bounds.exercises:
                warnings.append(f"{exercises:.1f} exercises per lesson (min {bounds.exercises})")
        rows.append(
            StageDifficulty(
                order, loaded.stage.id, len(lessons), exercises, words, speak, scaffold, warnings
            )
        )
    for before, after in itertools.pairwise(rows):
        for label, a, b in (
            ("shadowing length", before.shadowing_words, after.shadowing_words),
            ("spoken answer length", before.speak_max_seconds, after.speak_max_seconds),
        ):
            if a is not None and b is not None and b <= a:
                after.warnings.append(
                    f"{label} is not higher than stage {before.order} ({b:.0f} vs {a:.0f})"
                )
    return rows


def render_difficulty(rows: list[StageDifficulty]) -> str:
    header = (
        f"{'stage':<36} {'lessons':>7} {'ex/lesson':>9} {'shadow words':>12} "
        f"{'speak max s':>11} {'phrases':>7}"
    )
    lines = [header, "-" * len(header)]

    def cell(value: float | None, width: int, digits: int = 0) -> str:
        return f"{'-':>{width}}" if value is None else f"{value:>{width}.{digits}f}"

    for r in rows:
        lines.append(
            f"{r.stage_id:<36} {r.lessons:>7} {cell(r.exercises, 9, 1)} "
            f"{cell(r.shadowing_words, 12)} {cell(r.speak_max_seconds, 11)} "
            f"{cell(r.scaffold, 7, 1)}"
        )
        lines.extend(f"    WARN {w}" for w in r.warnings)
    total = sum(len(r.warnings) for r in rows)
    lines.append("")
    lines.append(
        f"{total} warning(s). Targets: docs/progresion-de-dificultad.md"
        if total
        else "Difficulty grows as planned."
    )
    return "\n".join(lines)
