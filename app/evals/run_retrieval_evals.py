import json
import sys
from pathlib import Path

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.llm.embeddings import OpenAIEmbeddingClient
from app.repositories.sql_knowledge_repository import SQLKnowledgeRepository
from app.schemas.knowledge import KnowledgeHit
from app.services.knowledge_service import KnowledgeService

CASES_FILE = sys.argv[1] if len(sys.argv) > 1 else "retrieval_cases.json"
CASES_PATH = Path(__file__).parent / CASES_FILE


def heading(hit: KnowledgeHit) -> str:
    return hit.text.split("\n", 1)[0].split(" - ", 1)[1]


def first_correct_rank(hits: list[KnowledgeHit], expected: list[str]) -> int | None:
    for rank, hit in enumerate(hits, start=1):
        if heading(hit) in expected:
            return rank
    return None


def main() -> None:
    s = get_settings()
    ranks: list[int | None] = []
    with SessionLocal() as session:
        service = KnowledgeService(
            SQLKnowledgeRepository(session, s.embedding_model),
            OpenAIEmbeddingClient(s.openai_api_key, s.embedding_model),
        )
        for case in json.loads(CASES_PATH.read_text(encoding="utf-8")):
            hits = service.search(case["goal"])
            if case["expected"]:
                rank = first_correct_rank(hits, case["expected"])
                ranks.append(rank)
                label = f"sira {rank}" if rank is not None else "basarisiz"
            else:
                label = "belge yok"
            print(
                f"{label:<10} {hits[0].score:.3f}  {case['goal']}  ->  {heading(hits[0])}"
            )

    found = [rank for rank in ranks if rank]
    print(f"\nhit@3: {len(found)}/{len(ranks)}")
    print(f"hit@1: {found.count(1)}/{len(ranks)}")
    print(f"MRR:   {sum(1 / rank for rank in found) / len(ranks):.2f}")


if __name__ == "__main__":
    main()
