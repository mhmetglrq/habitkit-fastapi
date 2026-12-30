from pydantic import BaseModel, Field


class SuggestionRequest(BaseModel):
    count: int = Field(3, ge=1, le=5, description="Number of suggestions to generate")
    goal: str | None = Field(
        None,
        max_length=300,
        description="The goal for which suggestions are being generated",
    )


class HabitSuggestion(BaseModel):
    name: str = Field(
        ..., min_length=1, max_length=100, description="Name of the suggested habit"
    )
    icon: str = Field(
        ..., min_length=1, max_length=100, description="Icon of the suggested habit"
    )
    color: str = Field(
        ...,
        pattern=r"^#[0-9A-Fa-f]{6}$",
        description="Color of the suggested habit in hex format",
    )
    description: str = Field(
        ...,
        max_length=500,
        description="Description of the suggested habit",
    )
    reason: str = Field(
        ...,
        max_length=500,
        description="Reason for suggesting this habit",
    )

class SuggestionDraft(HabitSuggestion):
    source_ids: list[int] = Field(
        ..., description="Numbers of the notes this suggestion is based on"
    )


class SuggestionDrafts(BaseModel):
    suggestions: list[SuggestionDraft]


class SourcedSuggestion(HabitSuggestion):
    sources: list[str] = Field(default_factory=list)


class SuggestionResponse(BaseModel):
    suggestions: list[SourcedSuggestion] = Field(
        ..., description="List of suggested habits", max_length=5
    )