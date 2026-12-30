import pytest

from app.repositories.knowledge_repository import (
    InMemoryKnowledgeRepository,
    cosine_similarity,
)
from app.schemas.knowledge import KnowledgeText
from app.schemas.suggestion import SuggestionDrafts, SuggestionRequest
from app.services.chunking import chunk_markdown
from app.services.knowledge_service import KnowledgeService
from app.services.suggestion_service import SuggestionService


def test_cosine_similarity():
    assert cosine_similarity([1, 0], [1, 0]) == pytest.approx(1)
    assert cosine_similarity([1, 0], [0, 1]) == pytest.approx(0)
    assert cosine_similarity([1, 2], [2, 4]) == pytest.approx(1)


def test_search_returns_closest_first():
    repo = InMemoryKnowledgeRepository()
    names = ["water", "sleep", "nap"]
    repo.replace_all(
        [KnowledgeText(text=name, source="test") for name in names],
        [[0.0, 1.0], [1.0, 0.0], [0.9, 0.1]],
    )

    hits = repo.search([1.0, 0.0], limit=2)

    assert [h.text for h in hits] == ["sleep", "nap"]


def test_chunk_keeps_title_heading_and_source():
    chunks = chunk_markdown("# Sleep\nSource: https://x.com\n\n## Screens\nNo phone.\n")

    assert chunks == [
        KnowledgeText(text="Sleep - Screens\nNo phone.", source="https://x.com")
    ]


class FakeCompletionRepo:
    def get_completion_stats(self, user_id, days=7):
        return []


class FakeEmbeddings:
    def embed(self, texts):
        return [[1.0, 0.0] for _ in texts]


class FakeLLM:
    def __init__(self, source_ids):
        self.source_ids = source_ids
        self.prompt = ""

    def generate_structured(self, messages, response_model, temperature=0.7):
        self.prompt = messages[1]["content"]
        draft = {
            "name": "Telefonu bırak",
            "icon": "🌙",
            "color": "#112233",
            "description": "Yatmadan önce telefonu bırak.",
            "reason": "Uykuya yardımcı olur.",
            "source_ids": self.source_ids,
        }
        return SuggestionDrafts.model_validate({"suggestions": [draft]})


def suggest(llm, goal):
    knowledge = KnowledgeService(InMemoryKnowledgeRepository(), FakeEmbeddings())
    knowledge.index([KnowledgeText(text="No screens.", source="https://cdc.gov")])
    service = SuggestionService(FakeCompletionRepo(), llm, knowledge)
    return service.suggest(1, SuggestionRequest(count=1, goal=goal)).suggestions[0]


def test_note_reaches_prompt_and_source_reaches_response():
    llm = FakeLLM(source_ids=[1])

    suggestion = suggest(llm, "Uyuyamıyorum")

    assert "[1] No screens." in llm.prompt
    assert suggestion.sources == ["https://cdc.gov"]


def test_invented_source_number_is_ignored():
    assert suggest(FakeLLM(source_ids=[7]), "Uyuyamıyorum").sources == []


def test_no_goal_means_no_notes():
    llm = FakeLLM(source_ids=[1])

    assert suggest(llm, None).sources == []
    assert "No screens." not in llm.prompt
