from fastapi import APIRouter, HTTPException, status

from app.api.deps import HabitRepoDep, UserIdDep
from app.schemas.habit import HabitCreate, HabitResponse, HabitUpdate

router = APIRouter(prefix="/habits", tags=["habits"])


@router.post("", response_model=HabitResponse, status_code=status.HTTP_201_CREATED)
def create_habit(habit_data: HabitCreate, habit_repo: HabitRepoDep, user_id: UserIdDep):
    return habit_repo.create(user_id, habit_data)


@router.get("/{habit_id}", response_model=HabitResponse)
def get_habit(
    habit_id: int,
    repo: HabitRepoDep,
    user_id: UserIdDep,
):
    habit = repo.get(user_id, habit_id)
    if not habit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Habit not found"
        )
    return habit


@router.get("/", response_model=list[HabitResponse])
def get_habits(repo: HabitRepoDep, user_id: UserIdDep, archived: bool | None = None):
    return repo.list(user_id, archived=archived)


@router.patch("/{habit_id}", response_model=HabitResponse)
def update_habit(
    habit_id: int, habit_data: HabitUpdate, repo: HabitRepoDep, user_id: UserIdDep
):
    habit = repo.update(user_id, habit_id, habit_data)
    if not habit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Habit not found"
        )
    return habit


@router.delete("/{habit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_habit(habit_id: int, repo: HabitRepoDep, user_id: UserIdDep):
    success = repo.delete(user_id, habit_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Habit not found"
        )


@router.post("/{habit_id}/archive", status_code=status.HTTP_204_NO_CONTENT)
def archive_habit(habit_id: int, repo: HabitRepoDep, user_id: UserIdDep):
    success = repo.set_archived(user_id, habit_id, archived=True)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Habit not found"
        )
