from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from sqlalchemy.orm import Session

from app.models.knowledge import KnowledgeChunk
from app.schemas.knowledge import KnowledgeHit


class SQLKnowledgeRepository:
    def __init__(self, session: Session, embedding_model: str) -> None:
        self.session = session
        self.embedding_model = embedding_model

    def add(self, text: str, embedding: list[float]) -> None:
        stmt = insert(KnowledgeChunk).values(
            text=text,
            embedding=embedding,
            embedding_model=self.embedding_model
        )
        self.session.execute(stmt.on_conflict_do_nothing())
        self.session.commit()

    def search(self,embedding: list[float], limit: int = 3) -> list[KnowledgeHit]:
        distance = KnowledgeChunk.embedding.cosine_distance(embedding)
        stmt = (
            select(KnowledgeChunk.text, distance.label("distance"))
            .where(KnowledgeChunk.embedding_model == self.embedding_model)
            .order_by(distance)
            .limit(limit)
        )
        return [
            KnowledgeHit(text=row.text, score=1 - row.distance)
            for row in self.session.execute(stmt)
        ]