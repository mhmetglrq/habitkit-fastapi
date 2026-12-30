from pydantic import BaseModel


class KnowledgeText(BaseModel):
    text: str
    source: str


class KnowledgeHit(KnowledgeText):
    score: float
