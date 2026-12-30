import pytest

from app.repositories.knowledge_repository import (
    InMemoryKnowledgeRepository,
    cosine_similarity,
)
from app.schemas.knowledge import KnowledgeText
from app.services.chunking import chunk_markdown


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
