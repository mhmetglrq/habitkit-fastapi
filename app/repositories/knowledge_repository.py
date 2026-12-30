import math
from typing import Protocol

from app.schemas.knowledge import KnowledgeHit


class KnowledgeRepository(Protocol):
    def add(self, text: str, embedding: list[float]) -> None: ...
    def search(self, embedding: list[float], limit: int = 3) -> list[KnowledgeHit]: ...


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    length_a = math.sqrt(sum(x * x for x in a))
    length_b = math.sqrt(sum(y * y for y in b))
    return dot / (length_a * length_b)


class InMemoryKnowledgeRepository:
    def __init__(self) -> None:
        self._items: list[tuple[str, list[float]]] = []

    def add(self, text: str, embedding: list[float]) -> None:
        self._items.append((text, embedding))

    def search(self, embedding: list[float], limit: int = 3) -> list[KnowledgeHit]:
        hits = [
            KnowledgeHit(text=text, score=cosine_similarity(embedding, vector))
            for text, vector in self._items
        ]
        return sorted(hits, key=lambda h: h.score, reverse=True)[:limit]
