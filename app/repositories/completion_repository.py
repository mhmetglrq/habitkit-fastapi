from typing import Protocol

from app.schemas.completions import (
    GetCompletionsQuery,
    GetHabitCompletions,
    ToggleCompletion,
    ToggleCompletionResult,
)


class CompletionRepository(Protocol):
    def get_habit_completions(
        self, habit_completions_query: GetCompletionsQuery
    ) -> GetHabitCompletions: ...

    def toggle_completion(
        self, toggle_completion_query: ToggleCompletion
    ) -> ToggleCompletionResult: ...
