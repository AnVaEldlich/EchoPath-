from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from echopath.modules.curriculum.schemas import StageRef, TargetLevel

PlacementStatus = Literal["in_progress", "completed", "skipped"]
PlacementLevel = Literal["A2", "B1", "B1+", "B2", "B2+", "C1"]


class PlacementItemOut(BaseModel):
    """A placement item without its answers. `level` is hidden too."""

    id: str
    type: str
    payload: dict[str, Any]


class PlacementResultOut(BaseModel):
    level: PlacementLevel
    admitted: bool
    provisional: bool = Field(description="True while speaking is not graded yet (ADR 0009)")
    start_stage: StageRef | None
    target_level: TargetLevel | None
    retake_after: datetime | None
    can_retake: bool = Field(description="Not admitted, and the waiting time is over")


class PlacementOut(BaseModel):
    id: UUID
    status: PlacementStatus
    listening: list[PlacementItemOut]
    speaking: list[PlacementItemOut]
    answered: list[str] = Field(description="Ids of the items already answered")
    listening_done: bool = Field(
        description="No listening item is left, or a level band was failed (the rest is skipped)"
    )
    result: PlacementResultOut | None
    can_start_new: bool = Field(
        description="A new test can start now: never placed, skipped, or the waiting time is over"
    )
    new_test_from: datetime | None = Field(
        description="When a new test can start, if it has to wait"
    )


class PlacementAnswerIn(BaseModel):
    item_id: str = Field(min_length=1, max_length=100)
    answer: dict[str, Any]
    speaking_seconds: float = Field(default=0, ge=0, le=600)


class PlacementAnswerOut(BaseModel):
    """No feedback during the test: only what the player needs to go on."""

    item_id: str
    listening_done: bool
