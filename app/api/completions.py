from datetime import date

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CompletionRepoDep, UserIdDep
from app.schemas.completions import (
    GetCompletionsQuery,
    GetHabitCompletions,
    ToggleCompletion,
    ToggleCompletionResult,
)

router = APIRouter(prefix="/completions", tags=["completions"])


@router.get("/{habit_id}", response_model=GetHabitCompletions)
def get_habit_completions(
    habit_id: int,
    user_id: UserIdDep,
    completion_repo: CompletionRepoDep,
    start_date: date | None = None,
    end_date: date | None = None,
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Start date cannot be after end date",
        )

    habit_completions_query = GetCompletionsQuery(
        habit_id=habit_id, user_id=user_id, start_date=start_date, end_date=end_date
    )
    habit_completions = completion_repo.get_habit_completions(habit_completions_query)
    if habit_completions is None:
        raise HTTPException(status_code=404, detail="Habit completions not found")
    return habit_completions


@router.post("/{habit_id}/toggle", response_model=ToggleCompletionResult)
def toggle_completion(
    habit_id: int,
    user_id: UserIdDep,
    completion_date: date,
    completion_repo: CompletionRepoDep,
):
    if completion_date > date.today():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Completion date cannot be in the future",
        )
    toggle_completion_query = ToggleCompletion(
        habit_id=habit_id,
        user_id=user_id,
        completion_date=completion_date,
        timezone="Europe/Istanbul",
    )
    result = completion_repo.toggle_completion(toggle_completion_query)
    if result is None:
        raise HTTPException(status_code=404, detail="Habit not found")
    return result
