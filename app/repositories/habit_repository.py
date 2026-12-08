from typing import Protocol

from app.schemas.habit import HabitCreate, HabitResponse, HabitUpdate


class HabitRepository(Protocol):
    def get(
        self,
        user_id: int,
        habit_id: int,
    ) -> HabitResponse | None: ...

    def list(
        self, user_id: int, archived: bool | None = None
    ) -> list[HabitResponse]: ...

    def create(self, user_id: int, data: HabitCreate) -> HabitResponse: ...

    def update(
        self, user_id: int, habit_id: int, data: HabitUpdate
    ) -> HabitResponse | None: ...

    def delete(
        self,
        user_id: int,
        habit_id: int,
    ) -> bool: ...

    def set_archived(self, user_id: int, habit_id: int, archived: bool) -> bool: ...
