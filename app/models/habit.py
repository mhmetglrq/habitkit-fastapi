from dataclasses import dataclass, field
from datetime import date

from .habit_completion import HabitCompletion


@dataclass
class Habit:
    id: int
    user_id: int
    name: str
    color: str
    icon: str
    archived: bool = field(default=False)
    created_at: date = field(default_factory=date.today)
    updated_at: date
    description: str | None = field(default=None)
    completions: set[HabitCompletion] = field(default_factory=set)
