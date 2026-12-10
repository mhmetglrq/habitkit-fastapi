from typing import Protocol

from app.schemas.completions import (
    GetCompletionsQuery,
    GetHabitCompletions,
    HabitCompletionStats,
    ToggleCompletion,
    ToggleCompletionResult,
)


class CompletionRepository(Protocol):
    def get_habit_completions(
        self, habit_completions_query: GetCompletionsQuery
    ) -> GetHabitCompletions: ...

    def toggle_completion(
        self, toggle_completion_query: ToggleCompletion
    ) -> ToggleCompletionResult | None: ...

    def get_completion_stats(
        self, user_id, days: int = 7
    ) -> list[HabitCompletionStats]: ...
