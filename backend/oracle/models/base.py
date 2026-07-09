from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from typing import Any

from pydantic import BaseModel


class ModelResponse(BaseModel):
    content: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    model_name: str
    raw_response: dict[str, Any] | None = None


class BaseLanguageModel(ABC):
    """
    Abstract Base Class for all LLM providers in ORACLE.
    Every model wrapper must implement this standard interface.
    """

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
        json_mode: bool = False,
    ) -> ModelResponse:
        """Generate a complete response."""
        pass

    @abstractmethod
    async def stream_generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
    ) -> AsyncGenerator[str]:
        """Stream the generation (yields chunks of text)."""
        yield ""

    def calculate_cost(self, input_tokens: int, output_tokens: int, model_name: str) -> float:
        """Calculate the cost based on known model pricing."""
        # This will be overridden or use a central registry in production.
        return 0.0
