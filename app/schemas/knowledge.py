from pydantic import BaseModel

class KnowledgeHit(BaseModel):
    text: str
    score: float