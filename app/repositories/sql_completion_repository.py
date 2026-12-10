from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.habit import Habit
from app.models.habit_completion import HabitCompletion
from app.repositories.completion_repository import CompletionRepository
from app.schemas.completions import (
    GetHabitCompletions,
    HabitCompletionStats,
    ToggleCompletionResult,
)


class SQLCompletionRepository(CompletionRepository):
    def __init__(self, session: Session):
        self.session = session

    def _habit_belongs_to_user(self, habit_id: int, user_id: int) -> bool:
        stmt = select(Habit.id).where(Habit.id == habit_id, Habit.user_id == user_id)
        return self.session.scalar(stmt) is not None

    def get_habit_completions(self, habit_completions_query) -> GetHabitCompletions:
        if habit_completions_query.start_date is None:
            habit_completions_query.start_date = date.today() - timedelta(days=7)
        if habit_completions_query.end_date is None:
            habit_completions_query.end_date = date.today()
        stmt = (
            select(HabitCompletion)
            .join(Habit)
            .where(
                HabitCompletion.habit_id == habit_completions_query.habit_id,
                Habit.user_id == habit_completions_query.user_id,
                HabitCompletion.completion_date >= habit_completions_query.start_date,
                HabitCompletion.completion_date <= habit_completions_query.end_date,
            )
        )
        completions = self.session.scalars(stmt).all()
        return GetHabitCompletions(
            habit_id=habit_completions_query.habit_id,
            end_date=habit_completions_query.end_date,
            start_date=habit_completions_query.start_date,
            dates=[completion.completion_date for completion in completions],
        )

    def toggle_completion(
        self, toggle_completion_query
    ) -> ToggleCompletionResult | None:
        q = toggle_completion_query
        if not self._habit_belongs_to_user(q.habit_id, q.user_id):
            return None  # endpoint 404 döner

        # Sahiplik yukarıda doğrulandı, burada JOIN'e gerek yok
        stmt = select(HabitCompletion).where(
            HabitCompletion.habit_id == q.habit_id,
            HabitCompletion.completion_date == q.completion_date,
        )
        completion = self.session.scalars(stmt).first()

        if completion:
            self.session.delete(completion)
            completed = False
        else:
            self.session.add(
                HabitCompletion(habit_id=q.habit_id, completion_date=q.completion_date)
            )
            completed = True
        self.session.commit()

        return ToggleCompletionResult(
            habit_id=q.habit_id,
            user_id=q.user_id,
            completion_date=q.completion_date,
            completed=completed,
        )

    def get_completion_stats(
        self, user_id, days: int = 7
    ) -> list[HabitCompletionStats]:
        since = date.today() - timedelta(days=days - 1)
        stmt = (
            select(Habit.id, Habit.name, func.count(HabitCompletion.id))
            .outerjoin(
                HabitCompletion,
                (HabitCompletion.habit_id == Habit.id)
                & (HabitCompletion.completion_date >= since),
            )
            .where(Habit.user_id == user_id, Habit.archived.is_(False))
            .group_by(Habit.id, Habit.name)
        )
        return [
            HabitCompletionStats(
                habit_id=habit_id, name=name, completed_days=count, total_days=days
            )
            for habit_id, name, count in self.session.execute(stmt).all()
        ]
