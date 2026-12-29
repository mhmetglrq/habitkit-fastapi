import pytest

from app.repositories.knowledge_repository import (
    InMemoryKnowledgeRepository,
    cosine_similarity,
)


def test_cosine_similarity():
    assert cosine_similarity([1, 0], [1, 0]) == pytest.approx(1)
    assert cosine_similarity([1, 0], [0, 1]) == pytest.approx(0)
    assert cosine_similarity([1, 2], [2, 4]) == pytest.approx(1)


def test_search_returns_closest_first():
    repo = InMemoryKnowledgeRepository()
    repo.add("water", [0.0, 1.0])
    repo.add("sleep", [1.0, 0.0])
    repo.add("nap", [0.9, 0.1])

    hits = repo.search([1.0, 0.0], limit=2)

    assert [h.text for h in hits] == ["sleep", "nap"]
