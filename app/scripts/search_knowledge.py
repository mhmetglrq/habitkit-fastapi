import sys

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.llm.embeddings import OpenAIEmbeddingClient
from app.repositories.sql_knowledge_repository import SQLKnowledgeRepository
from app.services.knowledge_service import KnowledgeService

TEXTS = [
    "Avoid screens for an hour before bed to fall asleep faster.",
    "Attach a new habit to something you already do every day.",
    "A short walk after meals is an easy way to move more.",
    "Keep a glass of water on your desk so you drink more often.",
    "Start with two minutes a day; consistency beats intensity.",
]


def main() -> None:
    s = get_settings()
    with SessionLocal() as session:
        service = KnowledgeService(
            SQLKnowledgeRepository(session, s.embedding_model),
            OpenAIEmbeddingClient(s.openai_api_key, s.embedding_model),
        )
        if sys.argv[1] == "--index":
            service.index(TEXTS)
            return
        for hit in service.search(sys.argv[1]):
            print(f"{hit.score:.3f}  {hit.text}")


if __name__ == "__main__":
    main()
