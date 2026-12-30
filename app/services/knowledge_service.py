from app.llm.embeddings import EmbeddingClient
from app.repositories.knowledge_repository import KnowledgeRepository
from app.schemas.knowledge import KnowledgeHit


class KnowledgeService:
    def __init__(self, repo: KnowledgeRepository, embeddings: EmbeddingClient):
        self.repo = repo
        self.embeddings = embeddings

    def index(self, texts: list[str]) -> None:
        for text, vector in zip(texts, self.embeddings.embed(texts), strict=True):
            self.repo.add(text, vector)

    def search(self, query: str, limit: int = 3) -> list[KnowledgeHit]:
        return self.repo.search(self.embeddings.embed([query])[0], limit)
