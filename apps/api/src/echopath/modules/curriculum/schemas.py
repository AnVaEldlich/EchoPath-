from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

TargetLevel = Literal["C1", "C2"]


class DomainOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    subdomains: list[str]


class LessonSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    unit_id: str
    position: int
    title: str
    kind: str
    estimated_minutes: int
    xp_reward: int


class UnitSummary(BaseModel):
    id: str
    stage_id: str
    position: int
    title: str
    lessons: list[LessonSummary]


class StageSummary(BaseModel):
    id: str
    position: int
    track: str
    level: str
    title: str
    target_hours: int
    planned_lessons: int
    units: list[UnitSummary]


class ExerciseData(BaseModel):
    """A full exercise, answers included. Internal: never send `payload` as is to a learner."""

    id: str
    lesson_id: str
    position: int
    type: str
    payload: dict[str, Any]
    media: dict[str, Any]


class LessonDetail(LessonSummary):
    unit_title: str
    stage_id: str
    stage_title: str
    exercises: list[ExerciseData]


class StageRef(BaseModel):
    id: str
    position: int
    level: str
    title: str


class PlacementItem(BaseModel):
    """A placement item or task, answers included. Internal: strip them before sending."""

    id: str
    level: str | None
    type: str
    payload: dict[str, Any]


class PlacementBank(BaseModel):
    version: str
    listening: list[PlacementItem]
    speaking: list[PlacementItem]
