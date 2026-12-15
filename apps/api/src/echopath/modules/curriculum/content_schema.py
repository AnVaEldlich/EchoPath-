"""Schemas of the YAML files in content/ (ADR 0007). Not API DTOs: see schemas.py."""

from dataclasses import dataclass, field
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Slug = Annotated[str, Field(min_length=2, max_length=100, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")]
Track = Literal["c1", "c2"]
Level = Literal["B1", "B1+", "B2", "B2+", "C1", "C1+", "C2"]
LessonKind = Literal["regular", "speak_up", "review", "checkpoint"]


class ContentModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Scenario(ContentModel):
    id: Slug
    title: str = Field(min_length=1, max_length=120)


class VocabularyItem(ContentModel):
    term: str = Field(min_length=1, max_length=80)
    example: str = Field(min_length=1, max_length=300)


class DomainPackFile(ContentModel):
    id: Slug
    title: str = Field(min_length=1, max_length=120)
    subdomains: list[Slug] = Field(min_length=1)
    scenarios: list[Scenario] = Field(default_factory=list)
    vocabulary: list[VocabularyItem] = Field(default_factory=list)


class StageFile(ContentModel):
    id: Slug
    order: int = Field(ge=1)
    track: Track
    level: Level
    title: str = Field(min_length=1, max_length=120)
    target_hours: int = Field(gt=0)
    checkpoint_min_score: float = Field(ge=0, le=5)
    planned_lessons: int = Field(ge=0)


class UnitFile(ContentModel):
    id: Slug
    order: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=120)
    domain: Slug | None = None  # None: the unit fits every domain


class ExerciseFile(ContentModel):
    type: str
    payload: dict[str, Any]


class LessonFile(ContentModel):
    id: Slug
    order: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=120)
    kind: LessonKind = "regular"
    estimated_minutes: int = Field(ge=1, le=60)
    xp_reward: int = Field(ge=1, le=200)
    exercises: list[ExerciseFile] = Field(min_length=1, max_length=12)


PlacementLevel = Literal["B1", "B1+", "B2", "B2+", "C1"]


class PlacementItemFile(ContentModel):
    """A listening item of the placement test, at the level it checks."""

    id: Slug
    level: PlacementLevel
    type: Literal["listen_and_answer", "dictation"]
    payload: dict[str, Any]


class PlacementTaskFile(ContentModel):
    """A spoken task of the placement test."""

    id: Slug
    type: Literal["speak_prompt"]
    payload: dict[str, Any]


class PlacementFile(ContentModel):
    """content/placement/<domain>.yaml: the placement test of one area (ADR 0009)."""

    domain: Slug
    listening: list[PlacementItemFile] = Field(min_length=4, max_length=12)
    speaking: list[PlacementTaskFile] = Field(min_length=1, max_length=3)


@dataclass(frozen=True, slots=True)
class LoadedUnit:
    unit: UnitFile
    lessons: list[LessonFile] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class LoadedStage:
    stage: StageFile
    units: list[LoadedUnit] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class Curriculum:
    """The whole content/ tree, validated and sorted by `order`."""

    domains: list[DomainPackFile]
    stages: list[LoadedStage]
    placements: list[PlacementFile] = field(default_factory=list)

    def lessons(self) -> list[tuple[StageFile, UnitFile, LessonFile]]:
        return [
            (loaded.stage, unit.unit, lesson)
            for loaded in self.stages
            for unit in loaded.units
            for lesson in unit.lessons
        ]


def exercise_id(lesson_id: str, position: int) -> str:
    """Exercises have no id in YAML; it derives from the lesson and position (1-based)."""
    return f"{lesson_id}--{position}"
