import datetime as dt

from pydantic import BaseModel, Field


class TodayOut(BaseModel):
    date: dt.date = Field(description="The learner's local date")
    xp: int
    practice_minutes: int = Field(description="Minutes credited to the daily goal")
    goal_minutes: int
    goal_met: bool
    lessons_completed: int
    speaking_minutes: float
    listening_minutes: float


class StreakOut(BaseModel):
    current: int
    longest: int
    freezes_available: int
    active_today: bool
    at_risk: bool = Field(description="The streak is alive but today has no practice yet")


class DayOut(BaseModel):
    date: dt.date
    active: bool
    frozen: bool
    goal_met: bool


class SummaryOut(BaseModel):
    total_xp: int
    total_practice_hours: float
    today: TodayOut
    streak: StreakOut
    week: list[DayOut] = Field(description="The last 7 local days, oldest first")
