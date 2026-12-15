from typing import Literal, Self

from pydantic import BaseModel, Field, field_validator, model_validator

from echopath.modules.curriculum.schemas import DomainOut, TargetLevel

DailyGoalMinutes = Literal[10, 20, 30, 45, 60]
DAILY_GOAL_OPTIONS: tuple[DailyGoalMinutes, ...] = (10, 20, 30, 45, 60)


def _clean_goal(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


class ProfileIn(BaseModel):
    """The whole learning profile, as the onboarding form sends it."""

    domain: str = Field(min_length=1, max_length=100, examples=["it"])
    subdomain: str = Field(min_length=1, max_length=100, examples=["backend"])
    target_level: TargetLevel = "C1"
    daily_goal_minutes: DailyGoalMinutes = 20
    goal: str | None = Field(default=None, max_length=200)

    @field_validator("goal")
    @classmethod
    def _clean(cls, value: str | None) -> str | None:
        return _clean_goal(value)


class ProfileUpdateIn(BaseModel):
    """Only the fields sent are changed. A new domain needs a subdomain of that domain."""

    domain: str | None = Field(default=None, min_length=1, max_length=100)
    subdomain: str | None = Field(default=None, min_length=1, max_length=100)
    target_level: TargetLevel | None = None
    daily_goal_minutes: DailyGoalMinutes | None = None
    goal: str | None = Field(default=None, max_length=200)

    @field_validator("goal")
    @classmethod
    def _clean(cls, value: str | None) -> str | None:
        return _clean_goal(value)

    @model_validator(mode="after")
    def _domain_with_subdomain(self) -> Self:
        if self.domain is not None and self.subdomain is None:
            raise ValueError("Choose a subdomain for the new domain")
        return self


class Estimate(BaseModel):
    """How long the path to the target takes at a daily goal, from the starting stage."""

    target_level: TargetLevel
    hours: int
    months: int


class DailyGoalOption(BaseModel):
    minutes: DailyGoalMinutes
    months_to_c1: int
    months_to_c2: int


class OnboardingOptionsOut(BaseModel):
    domains: list[DomainOut]
    target_levels: list[TargetLevel]
    daily_goals: list[DailyGoalOption]


class ProfileOut(BaseModel):
    domain: str
    domain_title: str
    subdomain: str
    target_level: TargetLevel
    daily_goal_minutes: DailyGoalMinutes
    goal: str | None
    start_stage: int | None = Field(
        description="Stage position the path starts at; None until the placement test"
    )
    placement_level: str | None = Field(description="Placement result; None if skipped")
    estimate: Estimate
