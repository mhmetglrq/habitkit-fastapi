import sys

from app.core.config import get_settings
from app.llm.embeddings import OpenAIEmbeddingClient
from app.repositories.knowledge_repository import InMemoryKnowledgeRepository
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
    service = KnowledgeService(
        InMemoryKnowledgeRepository(),
        OpenAIEmbeddingClient(s.openai_api_key, s.embedding_model),
    )
    service.index(TEXTS)
    for hit in service.search(sys.argv[1]):
        print(f"{hit.score:.3f}  {hit.text}")


if __name__ == "__main__":
    main()
