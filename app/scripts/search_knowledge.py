import sys
from pathlib import Path

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.llm.embeddings import OpenAIEmbeddingClient
from app.repositories.sql_knowledge_repository import SQLKnowledgeRepository
from app.services.chunking import chunk_markdown
from app.services.knowledge_service import KnowledgeService

KNOWLEDGE_DIR = Path(__file__).parents[1] / "knowledge"

def main() -> None:
    s = get_settings()
    with SessionLocal() as session:
        service = KnowledgeService(
            SQLKnowledgeRepository(session, s.embedding_model),
            OpenAIEmbeddingClient(s.openai_api_key, s.embedding_model),
        )
        if sys.argv[1] == "--index":
            chunks = [
                chunk
                for path in sorted(KNOWLEDGE_DIR.glob("*.md"))
                for chunk in chunk_markdown(path.read_text(encoding="utf-8"), path.name)
            ]
            
            service.index(chunks)
            print(f"{len(chunks)} chunks indexed")
            return
        for hit in service.search(sys.argv[1]):
            print(f"{hit.score:.3f}  {hit.text}\n   {hit.source}\n")


if __name__ == "__main__":
    main()
