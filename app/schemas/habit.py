from datetime import datetime

from pydantic import BaseModel, ConfigDict,  Field

class HabitResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    color: str
    icon: str
    description: str | None
    archived: bool
    created_at: datetime
    updated_at: datetime | None


class HabitCreate(BaseModel):
    name: str = Field( min_length=1, max_length=100)
    color: str = Field("#4CAF50",  pattern=r"^#[0-9A-Fa-f]{6}$")
    icon: str = Field(min_length=1, max_length=100)
    description: str | None = Field(None, min_length=1, max_length=500)



class HabitUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    color: str | None = Field(None, min_length=1, pattern=r"^#[0-9A-Fa-f]{6}$")
    icon: str | None = Field(None, min_length=1, max_length=100)
    description: str | None = Field(None, min_length=1, max_length=500)




