from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, StringConstraints, model_validator

# SF Symbols the iOS app can render.
HabitIcon = Literal[
    "figure.run",
    "book.fill",
    "drop.fill",
    "dumbbell.fill",
    "moon.fill",
    "leaf.fill",
    "pencil",
    "cup.and.saucer.fill",
    "music.note",
    "heart.fill",
    "bolt.fill",
    "sun.max.fill",
    "figure.walk",
    "figure.yoga",
    "bicycle",
    "figure.mind.and.body",
    "fork.knife",
    "carrot.fill",
    "bed.double.fill",
    "brain.head.profile",
    "graduationcap.fill",
    "lightbulb.fill",
    "character.book.closed.fill",
    "laptopcomputer",
    "banknote.fill",
    "house.fill",
    "person.2.fill",
    "phone.down.fill",
    "nosign",
    "timer",
    "star.fill",
]


class HabitInput(BaseModel):
    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]
    completed_days: int = Field(ge=0)
    total_days: int = Field(ge=0)

    @model_validator(mode="after")
    def check_days(self) -> Self:
        if self.completed_days > self.total_days:
            raise ValueError("completed_days cannot be greater than total_days")
        return self


class SuggestionRequest(BaseModel):
    count: int = Field(
        default=3, ge=1, le=5, description="Number of suggestions to generate"
    )
    goal: str | None = Field(
        default=None,
        max_length=300,
        description="The goal for which suggestions are being generated",
    )
    # The pattern matters: this value is placed in the prompt outside the user data block.
    language: str = Field(
        default="en",
        max_length=35,
        pattern=r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$",
        description="Language tag for the generated texts, e.g. en, tr, pt-BR",
    )
    habits: list[HabitInput] = Field(
        default_factory=list, max_length=30, description="The user's current habits"
    )


class HabitSuggestion(BaseModel):
    name: str = Field(
        min_length=1, max_length=100, description="Name of the suggested habit"
    )
    icon: HabitIcon = Field(description="SF Symbol name for the suggested habit")
    color: str = Field(
        pattern=r"^#[0-9A-Fa-f]{6}$",
        description="Color of the suggested habit in hex format",
    )
    description: str = Field(
        max_length=500, description="Description of the suggested habit"
    )
    reason: str = Field(max_length=500, description="Reason for suggesting this habit")


class SuggestionDraft(HabitSuggestion):
    source_ids: list[int] = Field(
        description="Numbers of the notes this suggestion is based on"
    )


class SuggestionDrafts(BaseModel):
    # First and required: the model decides on safety before it writes suggestions.
    needs_support: bool = Field(
        description="True if the goal or habits show signs of self-harm, harming "
        "others or an eating disorder"
    )
    suggestions: list[SuggestionDraft]


class SourcedSuggestion(HabitSuggestion):
    sources: list[str] = Field(default_factory=list)


class SuggestionResponse(BaseModel):
    suggestions: list[SourcedSuggestion] = Field(
        description="List of suggested habits", max_length=5
    )
    support_message: str | None = Field(
        default=None,
        description="Set, with no suggestions, when the goal or habits need human support",
    )
