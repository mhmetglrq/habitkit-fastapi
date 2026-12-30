from typing import Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Custom exception for LLM errors."""


class LLMClient(Protocol):
    """Protocol for LLM clients."""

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
        ...

