from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field


class HabitCreate(BaseModel):
    user_id: int
    name: str = Field(..., min_length=1, max_length=100)
    color: str = Field("#4CAF50", min_length=1, pattern=r"^#[0-9A-Fa-f]{6}$")
    icon: str = Field(..., min_length=1, max_length=100)
    description: str | None = Field(None, min_length=1, max_length=500)


class HabitDelete(BaseModel):
    habit_id: int
    user_id: int


class HabitUpdate(BaseModel):
    habit_id: int
    user_id: int
    name: str = Field(..., min_length=1, max_length=100)
    color: str = Field("#4CAF50", min_length=1, pattern=r"^#[0-9A-Fa-f]{6}$")
    icon: str = Field(..., min_length=1, max_length=100)
    description: str | None = Field(None, min_length=1, max_length=500)
    archived: bool = Field(False, description="Whether the habit is archived or not")
    updated_at: datetime = Field(datetime.now(ZoneInfo("Europe/Istanbul")).date())


class GetHabits(BaseModel):
    user_id: int
    archived: bool | None = Field(None, description="Filter habits by archived status")


class SetHabitArchived(BaseModel):
    habit_id: int
    user_id: int
    archived: bool
