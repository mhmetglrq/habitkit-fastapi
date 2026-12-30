from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.knowledge import KnowledgeChunk
from app.schemas.knowledge import KnowledgeHit, KnowledgeText


class SQLKnowledgeRepository:
    def __init__(self, session: Session, embedding_model: str) -> None:
        self.session = session
        self.embedding_model = embedding_model

    def replace_all(
        self, chunks: list[KnowledgeText], embeddings: list[list[float]]
    ) -> None:
        self.session.execute(
            delete(KnowledgeChunk).where(
                KnowledgeChunk.embedding_model == self.embedding_model
            )
        )

        self.session.add_all(
            KnowledgeChunk(
                text=chunk.text,
                source=chunk.source,
                embedding=embedding,
                embedding_model=self.embedding_model,
            )
            for chunk, embedding in zip(chunks, embeddings, strict=True)
        )
        self.session.commit()

    def search(self, embedding: list[float], limit: int = 3) -> list[KnowledgeHit]:
        distance = KnowledgeChunk.embedding.cosine_distance(embedding)
        stmt = (
            select(
                KnowledgeChunk.text, KnowledgeChunk.source, distance.label("distance")
            )
            .where(KnowledgeChunk.embedding_model == self.embedding_model)
            .order_by(distance)
            .limit(limit)
        )
        hits = [
            KnowledgeHit(text=row.text, source=row.source, score=1 - row.distance)
            for row in self.session.execute(stmt)
        ]
        self.session.rollback()  # free the connection before the slow LLM call
        return hits
