from typing import Protocol

from openai import OpenAI, OpenAIError

from app.llm.client import LLMError


class ModerationClient(Protocol):
    def needs_support(self, texts: list[str]) -> bool: ...


class OpenAIModerationClient:
    def __init__(self, api_key: str, model: str, timeout: float = 5.0) -> None:
        self._client = OpenAI(api_key=api_key, timeout=timeout, max_retries=0)
        self._model = model

    def needs_support(self, texts: list[str]) -> bool:
        """True if any of the texts is about self-harm or harming others.

        One request, but each text is scored on its own, so that many harmless habit names
        cannot hide a harmful one.

        The plain "violence" category is left out: it also flags goals such as "kill my
        procrastination" or training for a fight. The LLM check covers what this misses,
        including eating disorders, which have no moderation category.
        """
        try:
            response = self._client.moderations.create(model=self._model, input=texts)
        except OpenAIError as e:
            raise LLMError(f"Moderation request failed: {type(e).__name__}") from None
        return any(
            c.self_harm
            or c.self_harm_intent
            or c.self_harm_instructions
            or c.harassment_threatening
            or c.hate_threatening
            or bool(c.illicit_violent)
            for c in (result.categories for result in response.results)
        )
