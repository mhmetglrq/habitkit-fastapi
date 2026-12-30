import logging

from app.llm.client import LLMClient, LLMError
from app.llm.moderation import ModerationClient
from app.prompts.habit_suggestions import SYSTEM_PROMPT, build_user_prompt
from app.schemas.knowledge import KnowledgeHit
from app.schemas.suggestion import (
    HabitInput,
    SourcedSuggestion,
    SuggestionDraft,
    SuggestionDrafts,
    SuggestionRequest,
    SuggestionResponse,
)
from app.services.knowledge_service import KnowledgeService
from app.services.support import support_message

logger = logging.getLogger(__name__)


class SuggestionService:
    def __init__(
        self,
        llm: LLMClient,
        knowledge: KnowledgeService | None = None,
        moderation: ModerationClient | None = None,
    ) -> None:
        self.llm = llm
        self.knowledge = knowledge
        self.moderation = moderation

    def suggest(self, request: SuggestionRequest) -> SuggestionResponse:
        goal = (request.goal or "").strip() or None

        if self._is_flagged(goal, request.habits):
            return self._support_response(request.language)

        notes = self._find_notes(goal)
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": build_user_prompt(
                    request.habits, request.count, request.language, goal, notes
                ),
            },
        ]

        result = self.llm.generate_structured(messages, SuggestionDrafts)
        if result.needs_support:
            return self._support_response(request.language)

        existing = {habit.name.casefold().strip() for habit in request.habits}
        suggestions = [
            self._with_sources(draft, notes)
            for draft in result.suggestions
            if draft.name.casefold().strip() not in existing
        ]

        return SuggestionResponse(suggestions=suggestions[: request.count])

    def _is_flagged(self, goal: str | None, habits: list[HabitInput]) -> bool:
        texts = [goal] if goal else []
        texts += [habit.name for habit in habits]
        if self.moderation is None or not texts:
            return False
        try:
            return self.moderation.needs_support(texts)
        except LLMError:
            # needs_support in the LLM schema still covers this request.
            logger.warning("Moderation failed, relying on the LLM safety check")
            return False

    def _find_notes(self, goal: str | None) -> list[KnowledgeHit]:
        if self.knowledge is None or goal is None:
            return []
        try:
            return self.knowledge.search(goal)
        except LLMError:
            logger.warning("Knowledge search failed, continuing without notes")
            return []

    @staticmethod
    def _support_response(language: str) -> SuggestionResponse:
        return SuggestionResponse(
            suggestions=[], support_message=support_message(language)
        )

    @staticmethod
    def _with_sources(
        draft: SuggestionDraft,
        notes: list[KnowledgeHit],
    ) -> SourcedSuggestion:
        sources = [
            notes[i - 1].source for i in draft.source_ids if 1 <= i <= len(notes)
        ]
        return SourcedSuggestion(
            **draft.model_dump(exclude={"source_ids"}),
            sources=list(dict.fromkeys(sources)),
        )
