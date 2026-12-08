from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.habit import Habit
from app.repositories.habit_repository import HabitRepository
from app.schemas.habit import HabitCreate, HabitResponse, HabitUpdate


class SQLHabitRepository(HabitRepository):
    def __init__(self, session: Session) -> None:
        self.session = session

    def _get_model(self, user_id: int, habit_id: int) -> Habit | None:
        stmt = select(Habit).where(Habit.id == habit_id, Habit.user_id == user_id)
        return self.session.scalars(stmt).first()

    def get(self, user_id: int, habit_id: int) -> HabitResponse | None:
        habit = self._get_model(user_id, habit_id)
        return HabitResponse.model_validate(habit) if habit else None

    def create(self, user_id, data: HabitCreate) -> HabitResponse:
        habit = Habit(user_id=user_id, **data.model_dump())
        self.session.add(habit)
        self.session.commit()
        self.session.refresh(habit)
        return HabitResponse.model_validate(habit)

    def update(
        self, user_id: int, habit_id: int, data: HabitUpdate
    ) -> HabitResponse | None:
        habit = self._get_model(user_id, habit_id)
        if not habit:
            return None
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(habit, key, value)
        self.session.commit()
        self.session.refresh(habit)
        return HabitResponse.model_validate(habit)

    def delete(self, user_id: int, habit_id: int) -> bool:
        habit = self._get_model(user_id, habit_id)
        if not habit:
            return False
        self.session.delete(habit)
        self.session.commit()
        return True

    def list(self, user_id: int, archived: bool | None = None) -> list[HabitResponse]:
        stmt = select(Habit).where(Habit.user_id == user_id)
        if archived is not None:
            stmt = stmt.where(Habit.archived == archived)
        habits = self.session.scalars(stmt).all()
        return [HabitResponse.model_validate(habit) for habit in habits]

    def set_archived(self, user_id: int, habit_id: int, archived: bool) -> bool:
        habit = self._get_model(user_id, habit_id)
        if not habit:
            return False
        habit.archived = archived
        self.session.commit()
        return True
