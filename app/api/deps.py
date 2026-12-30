from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.llm.client import LLMClient
from app.llm.embeddings import EmbeddingClient, OpenAIEmbeddingClient
from app.llm.openai_client import OpenAICompatibleClient
from app.repositories.completion_repository import CompletionRepository
from app.repositories.habit_repository import HabitRepository
from app.repositories.sql_habit_repository import SQLHabitRepository
from app.repositories.sql_knowledge_repository import SQLKnowledgeRepository
from app.services.knowledge_service import KnowledgeService
from app.services.suggestion_service import SuggestionService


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


@lru_cache
def get_llm_client() -> LLMClient:
    s = get_settings()
    return OpenAICompatibleClient(
        base_url=s.llm_base_url,
        api_key=s.openai_api_key, 
        model=s.llm_model,
        timeout=s.llm_timeout,
        max_retries=s.llm_max_retries,
        reasoning_effort=s.llm_reasoning_effort,
    )


LLMClientDep = Annotated[LLMClient, Depends(get_llm_client)]


@lru_cache
def get_embedding_client() -> EmbeddingClient:
    s = get_settings()
    return OpenAIEmbeddingClient(s.openai_api_key, s.embedding_model)


def get_knowledge_service(
    session: Annotated[Session, Depends(get_db)],
    embeddings: Annotated[EmbeddingClient, Depends(get_embedding_client)],
) -> KnowledgeService:
    repo = SQLKnowledgeRepository(session, get_settings().embedding_model)
    return KnowledgeService(repo, embeddings)


KnowledgeServiceDep = Annotated[KnowledgeService, Depends(get_knowledge_service)]


def get_suggestion_service(
    completion_repo: CompletionRepoDep,
    llm: LLMClientDep,
    knowledge: KnowledgeServiceDep,
) -> SuggestionService:
    return SuggestionService(completion_repo, llm, knowledge)


SuggestionServiceDep = Annotated[SuggestionService, Depends(get_suggestion_service)]
