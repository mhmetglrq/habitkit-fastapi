from datetime import date

from sqlalchemy import delete, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.ai_usage import AIUsage


class SQLUsageRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def increment(self, day: date, key: str, limit: int) -> int | None:
        """Adds one and returns the new count, or None if the limit is reached."""
        stmt = (
            insert(AIUsage)
            .values(day=day, key=key, count=1)
            .on_conflict_do_update(
                index_elements=[AIUsage.day, AIUsage.key],
                set_={"count": AIUsage.count + 1},
                where=AIUsage.count < limit,
            )
            .returning(AIUsage.count)
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def decrement(self, day: date, key: str) -> None:
        self.session.execute(
            update(AIUsage)
            .where(AIUsage.day == day, AIUsage.key == key, AIUsage.count > 0)
            .values(count=AIUsage.count - 1)
        )

    def delete_before(self, day: date) -> None:
        self.session.execute(delete(AIUsage).where(AIUsage.day < day))

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()
