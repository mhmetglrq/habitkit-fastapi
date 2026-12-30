import logging

from app.llm.client import LLMClient, LLMError
from app.prompts.habit_suggestions import SYSTEM_PROMPT, build_user_prompt
from app.repositories.completion_repository import CompletionRepository
from app.schemas.knowledge import KnowledgeHit
from app.schemas.suggestion import (
    SourcedSuggestion,
    SuggestionDraft,
    SuggestionDrafts,
    SuggestionRequest,
    SuggestionResponse,
)
from app.services.knowledge_service import KnowledgeService

logger = logging.getLogger(__name__)


class SuggestionService:
    def __init__(
        self,
        completion_repo: CompletionRepository,
        llm: LLMClient,
        knowledge: KnowledgeService | None = None,
    ) -> None:
        self.completion_repo = completion_repo
        self.llm = llm
        self.knowledge = knowledge

    def suggest(self, user_id: int, request: SuggestionRequest) -> SuggestionResponse:
        stats = self.completion_repo.get_completion_stats(user_id, days=7)
        notes = self._find_notes(request.goal)

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": build_user_prompt(stats, request.count, request.goal, notes),
            },
        ]

        result = self.llm.generate_structured(messages, SuggestionDrafts)

        existing = {s.name.casefold().strip() for s in stats}
        suggestions = [
            self._with_sources(draft, notes)
            for draft in result.suggestions
            if draft.name.casefold().strip() not in existing
        ]

        return SuggestionResponse(suggestions=suggestions[: request.count])

    def _find_notes(self, goal: str | None) -> list[KnowledgeHit]:
        if self.knowledge is None or not goal or not goal.strip():
            return []
        try:
            return self.knowledge.search(goal)
        except LLMError:
            logger.warning("Knowledge search failed for goal: %s", goal, exc_info=True)
            return []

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
