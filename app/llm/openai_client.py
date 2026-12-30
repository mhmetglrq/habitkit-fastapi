import logging
import re

from openai import OpenAI, OpenAIError
from pydantic import ValidationError

from app.llm.client import LLMError, T

logger = logging.getLogger(__name__)

# qwen3:8b model returns <think>...</think> tags in the response, which we want to remove
_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)


class OpenAICompatibleClient:
    """A wrapper around the OpenAI client to make it compatible with the LLMClient protocol."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = 120.0,
        max_retries: int = 2,
        reasoning_effort: str = "none",
    ) -> None:
        self._client = OpenAI(base_url=base_url, api_key=api_key, timeout=timeout)
        self._model = model
        self._max_retries = max_retries
        self._reasoning_effort = reasoning_effort

    def generate_structured(
        self,
        messages: list[dict[str, str]],
        response_model: type[T],
        temperature: float = 0.7,
    ) -> T:
        """Generate structured output from the LLM.

        Args:
            messages (list[dict[str,str]]): List of messages to send to the LLM.
            response_model (type[T]): Pydantic model class for the expected response.
            temperature (float, optional): Sampling temperature for generation. Defaults to 0.7."""

        response_format = {
            "type": "json_schema",
            "json_schema": {
                "name": response_model.__name__,
                "schema": response_model.model_json_schema(),
            },
        }

        last_error: Exception | None = None

        for attempt in range(1, self._max_retries + 2):
            try:
                completion = self._client.chat.completions.create(
                    model=self._model,
                    messages=messages,
                    temperature=temperature,
                    response_format=response_format,
                    reasoning_effort=self._reasoning_effort,
                )
                content = completion.choices[0].message.content or ""
                content = _THINK_RE.sub("", content)  # Remove <think>...</think> tags
                return response_model.model_validate_json(content)
            except ValidationError as e:
                last_error = e
                logger.warning(
                    "LLM response returned invalid JSON for model %s on attempt %d/%d: %s",
                    self._model,
                    attempt,
                    self._max_retries + 1,
                    e,
                )
            except OpenAIError as e:
                # Connection/timeout errors, rate limits, etc.
                raise LLMError(
                    f"LLM request failed for model {self._model} on attempt {attempt}/{self._max_retries + 1}: {e}"
                ) from e
        raise LLMError(
            f"LLM {self._max_retries + 1} attempts failed for model {self._model}. Last error: {last_error}"
        )
