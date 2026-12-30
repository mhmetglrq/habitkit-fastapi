from typing import Protocol

from openai import OpenAI, OpenAIError

from app.llm.client import LLMError


class EmbeddingClient(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...


class OpenAIEmbeddingClient:
    def __init__(self, api_key: str, model: str, timeout: float = 10.0) -> None:
        self._client = OpenAI(api_key=api_key, timeout=timeout, max_retries=1)
        self._model = model

    def embed(self, texts: list[str]) -> list[list[float]]:
        try:
            response = self._client.embeddings.create(
                model=self._model, input=texts, dimensions=1536
            )
        except OpenAIError as e:
            raise LLMError(f"Embedding request failed: {type(e).__name__}") from None
        return [item.embedding for item in response.data]
