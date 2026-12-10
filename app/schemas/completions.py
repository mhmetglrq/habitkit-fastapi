from datetime import date

from pydantic import BaseModel, Field


class GetHabitCompletions(BaseModel):
    habit_id: int
    start_date: date | None = Field(
        None, description="Start date for filtering completions"
    )
    end_date: date | None = Field(
        None, description="End date for filtering completions"
    )
    dates: set[date] | None = Field(
        None, description="Specific dates for filtering completions"
    )


class GetCompletionsQuery(BaseModel):
    habit_id: int = Field(
        ..., description="ID of the habit to retrieve completions for"
    )
    user_id: int = Field(..., description="ID of the user to retrieve completions for")
    start_date: date | None = Field(
        None, description="Start date for filtering completions"
    )
    end_date: date | None = Field(
        None, description="End date for filtering completions"
    )


class ToggleCompletionResult(BaseModel):
    habit_id: int = Field(
        ..., description="ID of the habit for which completion was toggled"
    )
    user_id: int = Field(..., description="ID of the user who toggled the completion")
    completion_date: date = Field(
        ..., description="Date of the completion that was toggled"
    )
    completed: bool = Field(
        ..., description="Indicates whether the habit is now completed or not"
    )


class ToggleCompletion(BaseModel):
    habit_id: int = Field(
        ..., description="ID of the habit for which completion is being toggled"
    )
    user_id: int = Field(..., description="ID of the user toggling the completion")
    completion_date: date = Field(
        ..., description="Date of the completion to be toggled"
    )
    timezone: str = Field(
        "Europe/Istanbul", description="Timezone of the user toggling the completion"
    )


class HabitCompletionStats(BaseModel):
    habit_id: int
    name: str
    completed_days: int = Field(
        ..., description="Number of days the habit was completed"
    )
    total_days: int = Field(
        ..., description="Total number of days tracked for the habit"
    )
