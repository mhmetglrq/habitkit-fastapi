from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.habit_completion import HabitCompletion
from app.repositories.completion_repository import CompletionRepository
from app.schemas.completions import GetHabitCompletions, ToggleCompletionResult


class SQLCompletionRepository(CompletionRepository):
    def __init__(self, session: Session):
        self.session = session

    def get_habit_completions(self, habit_completions_query) -> GetHabitCompletions:
        if habit_completions_query.start_date is None:
            habit_completions_query.start_date = date.today() - timedelta(days=7)
        if habit_completions_query.end_date is None:
            habit_completions_query.end_date = date.today()
        stmt = select(HabitCompletion).where(
            HabitCompletion.habit_id == habit_completions_query.habit_id,
            HabitCompletion.habit.user_id == habit_completions_query.user_id,
            HabitCompletion.completion_date >= habit_completions_query.start_date,
            HabitCompletion.completion_date <= habit_completions_query.end_date,
        )
        completions = self.session.scalars(stmt).all()
        return GetHabitCompletions(
            habit_id=habit_completions_query.habit_id,
            end_date=habit_completions_query.end_date,
            start_date=habit_completions_query.start_date,
            dates=[completion.completion_date for completion in completions],
        )

    def toggle_completion(self, toggle_completion_query) -> ToggleCompletionResult:
        stmt = select(HabitCompletion).where(
            HabitCompletion.habit_id == toggle_completion_query.habit_id,
            HabitCompletion.habit.user_id == toggle_completion_query.user_id,
            HabitCompletion.completion_date == toggle_completion_query.completion_date,
        )

        completion = self.session.scalars(stmt).first()

        if completion:
            self.session.delete(completion)
            self.session.commit()
            return ToggleCompletionResult(
                habit_id=toggle_completion_query.habit_id,
                completion_date=toggle_completion_query.completion_date,
                completed=False,
            )
        else:
            new_completion = HabitCompletion(
                habit_id=toggle_completion_query.habit_id,
                completion_date=toggle_completion_query.completion_date,
            )
            self.session.add(new_completion)
            self.session.commit()
            return ToggleCompletionResult(
                habit_id=toggle_completion_query.habit_id,
                completion_date=toggle_completion_query.completion_date,
                completed=True,
            )
