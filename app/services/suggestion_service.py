from app.llm.client import LLMClient
from app.prompts.habit_suggestions import SYSTEM_PROMPT, build_user_prompt
from app.repositories.completion_repository import CompletionRepository
from app.schemas.suggestion import SuggestionRequest, SuggestionResponse


class SuggestionService:
    def __init__(self, completion_repo: CompletionRepository, llm: LLMClient) -> None:
        self.completion_repo = completion_repo
        self.llm = llm

    def suggest(self, user_id: int, request: SuggestionRequest) -> SuggestionResponse:
        stats = self.completion_repo.get_completion_stats(user_id, days=7)
        print(type(stats), stats[:2] if isinstance(stats, list) else stats)
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": build_user_prompt(stats, request.count, request.goal),
            },
        ]

        result = self.llm.generate_structured(messages, SuggestionResponse)

        existing = {s.name.casefold().strip() for s in stats}

        filtered = [
            s for s in result.suggestions if s.name.casefold().strip() not in existing
        ]

        return SuggestionResponse(suggestions=filtered[: request.count])
