import logging
import re
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any, cast

from openai import (
    APIConnectionError,
    InternalServerError,
    OpenAI,
    OpenAIError,
    RateLimitError,
)
from openai.types import CompletionUsage
from openai.types.shared import ReasoningEffort
from pydantic import ValidationError

from app.llm.client import LLMError, T

logger = logging.getLogger(__name__)

# qwen3:8b model returns <think>...</think> tags in the response, which we want to remove
_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)

# APITimeoutError is a subclass of APIConnectionError
_RETRYABLE = (APIConnectionError, InternalServerError, RateLimitError)


class OpenAICompatibleClient:
    """A wrapper around the OpenAI client to make it compatible with the LLMClient protocol."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = 30.0,
        total_timeout: float = 45.0,
        max_retries: int = 2,
        retry_delay: float = 0.5,
        reasoning_effort: ReasoningEffort = "none",
        on_usage: Callable[[CompletionUsage], None] | None = None,
    ) -> None:
        # The loop below is the only retry mechanism, so the SDK's own is off.
        self._client = OpenAI(base_url=base_url, api_key=api_key, max_retries=0)
        self._model = model
        self._timeout = timeout
        self._total_timeout = total_timeout
        self._max_retries = max_retries
        self._retry_delay = retry_delay
        self._reasoning_effort: ReasoningEffort = reasoning_effort
        self._on_usage = on_usage  # called in the caller's thread, once per attempt

    def generate_structured(
        self,
        messages: list[dict[str, str]],
        response_model: type[T],
        temperature: float = 0.7,
    ) -> T:
        """Generate structured output from the LLM.

        All attempts together take at most `total_timeout` seconds. Logs and errors carry
        only exception type names, because their texts can contain user data or model output.

        Args:
            messages (list[dict[str,str]]): List of messages to send to the LLM.
            response_model (type[T]): Pydantic model class for the expected response.
            temperature (float, optional): Sampling temperature for generation. Defaults to 0.7."""

        deadline = time.monotonic() + self._total_timeout
        attempts = self._max_retries + 1
        last_error = "none"

        for attempt in range(1, attempts + 1):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            retry_delay = 0.0
            try:
                content = self._complete(
                    messages, response_model, temperature, min(self._timeout, remaining)
                )
                content = _THINK_RE.sub("", content)  # Remove <think>...</think> tags
                return response_model.model_validate_json(content)
            except (ValidationError, TimeoutError) as e:
                last_error = type(e).__name__
            except _RETRYABLE as e:
                last_error = type(e).__name__
                retry_delay = self._retry_delay * 2 ** (attempt - 1)
            except OpenAIError as e:
                raise LLMError(f"LLM request failed: {type(e).__name__}") from None

            logger.warning(
                "LLM attempt %d/%d failed for model %s: %s",
                attempt,
                attempts,
                self._model,
                last_error,
            )
            if attempt < attempts:
                time.sleep(min(retry_delay, max(0.0, deadline - time.monotonic())))

        raise LLMError(f"LLM gave no valid answer. Last error: {last_error}")

    def _complete(
        self,
        messages: list[dict[str, str]],
        response_model: type[T],
        temperature: float,
        timeout: float,
    ) -> str:
        # The SDK timeout applies to each network step (connect, read, ...), not to the whole
        # call. Waiting on a thread gives a hard limit.
        executor = ThreadPoolExecutor(max_workers=1)
        try:
            future = executor.submit(
                self._client.chat.completions.create,
                model=self._model,
                messages=cast(Any, messages),
                temperature=temperature,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": response_model.__name__,
                        "schema": response_model.model_json_schema(),
                    },
                },
                reasoning_effort=self._reasoning_effort,
                timeout=timeout,
            )
            completion = future.result(timeout=timeout)
        finally:
            executor.shutdown(wait=False)
        if self._on_usage and completion.usage:
            self._on_usage(completion.usage)
        return completion.choices[0].message.content or ""
