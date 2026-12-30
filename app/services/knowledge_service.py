from app.llm.embeddings import EmbeddingClient
from app.repositories.knowledge_repository import KnowledgeRepository
from app.schemas.knowledge import KnowledgeHit, KnowledgeText


class KnowledgeService:
    def __init__(self, repo: KnowledgeRepository, embeddings: EmbeddingClient):
        self.repo = repo
        self.embeddings = embeddings

    def index(self, chunks: list[KnowledgeText]) -> None:
       embeddings = self.embeddings.embed([chunk.text for chunk in chunks])
       self.repo.replace_all(chunks, embeddings)

    def search(self, query: str, limit: int = 3) -> list[KnowledgeHit]:
        return self.repo.search(self.embeddings.embed([query])[0], limit)
