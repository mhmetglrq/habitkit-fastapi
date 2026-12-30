import math
from typing import Protocol

from app.schemas.knowledge import KnowledgeHit, KnowledgeText


class KnowledgeRepository(Protocol):
    def replace_all(
        self, chunks: list[KnowledgeText], embeddings: list[list[float]]
    ) -> None: ...
    def search(self, embedding: list[float], limit: int = 3) -> list[KnowledgeHit]: ...


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    length_a = math.sqrt(sum(x * x for x in a))
    length_b = math.sqrt(sum(y * y for y in b))
    return dot / (length_a * length_b)


class InMemoryKnowledgeRepository:
    def __init__(self) -> None:
        self._items: list[tuple[KnowledgeText, list[float]]] = []

    def replace_all(
        self, chunks: list[KnowledgeText], embeddings: list[list[float]]
    ) -> None:
        self._items = list(zip(chunks, embeddings, strict=True))

    def search(self, embedding: list[float], limit: int = 3) -> list[KnowledgeHit]:
        hits = [
            KnowledgeHit(
                text=chunk.text,
                score=cosine_similarity(embedding, vector),
                source=chunk.source,
            )
            for chunk, vector in self._items
        ]
        return sorted(hits, key=lambda h: h.score, reverse=True)[:limit]
