from dataclasses import dataclass, field
from datetime import date


@dataclass
class HabitCompletion:
    habit_id: int
    completion_date: date = field(default_factory=date.today)
