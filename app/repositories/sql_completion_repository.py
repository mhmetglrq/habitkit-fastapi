from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.habit_completion import HabitCompletion
from app.repositories.completion_repository import CompletionRepository
from app.schemas.completions import GetHabitCompletions, ToggleCompletionResult


class SQLCompletionRepository(CompletionRepository):
    def __init__(self, session: Session):
        self.session = session

    def get_habit_completions(self, habit_completions_query) -> GetHabitCompletions:
        stmt = select(HabitCompletion).where(
            HabitCompletion.habit_id == habit_completions_query.habit_id,
            HabitCompletion.completion_date >= habit_completions_query.start_date,
            HabitCompletion.completion_date <= habit_completions_query.end_date,
        )
        completions = self.session.scalars(stmt).all()
        return GetHabitCompletions(
            habit_id=habit_completions_query.habit_id,
            completions=[completion.completion_date for completion in completions],
            end_date=habit_completions_query.end_date,
            start_date=habit_completions_query.start_date,
        )

    def toggle_completion(self, toggle_completion_query) -> ToggleCompletionResult:
        stmt = select(HabitCompletion).where(
            HabitCompletion.habit_id == toggle_completion_query.habit_id,
            HabitCompletion.completion_date == toggle_completion_query.completion_date,
        )
        completion = self.session.scalars(stmt).first()
        if completion:
            self.session.delete(completion)
            self.session.commit()
            return ToggleCompletionResult(
                habit_id=toggle_completion_query.habit_id, is_completed=False
            )
        else:
            new_completion = HabitCompletion(
                habit_id=toggle_completion_query.habit_id,
                completion_date=toggle_completion_query.completion_date,
            )
            self.session.add(new_completion)
            self.session.commit()
            return ToggleCompletionResult(
                habit_id=toggle_completion_query.habit_id, is_completed=True
            )
