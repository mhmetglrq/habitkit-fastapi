from typing import Protocol

from app.schemas.habit import HabitCreate, HabitDelete, HabitUpdate, SetHabitArchived


class HabitRepository(Protocol):
    def get_habits(
        self, user_id: int, archived: bool | None = None
    ) -> list[HabitCreate]: ...

    def create_habit(self, habit: HabitCreate) -> HabitCreate: ...

    def update_habit(self, habit: HabitUpdate) -> HabitUpdate: ...

    def delete_habit(self, habit: HabitDelete) -> int: ...

    def set_habit_archived(self, habit: SetHabitArchived) -> int: ...
