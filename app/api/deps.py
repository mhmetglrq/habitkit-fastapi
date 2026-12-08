from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.repositories.completion_repository import CompletionRepository
from app.repositories.habit_repository import HabitRepository
from app.repositories.sql_habit_repository import SQLHabitRepository


def get_habit_repo(session: Annotated[Session, Depends(get_db)]) -> HabitRepository:
    return SQLHabitRepository(session)


def get_completion_repo(
    session: Annotated[Session, Depends(get_db)],
) -> CompletionRepository:
    from app.repositories.sql_completion_repository import SQLCompletionRepository

    return SQLCompletionRepository(session)


HabitRepoDep = Annotated[HabitRepository, Depends(get_habit_repo)]
CompletionRepoDep = Annotated[CompletionRepository, Depends(get_completion_repo)]


def get_current_user_id() -> int:
    # Placeholder for actual user authentication logic
    return 1  # Replace with actual user ID retrieval logic


UserIdDep = Annotated[int, Depends(get_current_user_id)]
