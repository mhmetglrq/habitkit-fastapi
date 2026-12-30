from datetime import date

from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class AIUsage(Base):
    __tablename__ = "ai_usage"

    day: Mapped[date] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(primary_key=True)
    count: Mapped[int]
