from collections.abc import AsyncGenerator

import tiktoken
from openai import AsyncOpenAI

from oracle.models.base import BaseLanguageModel, ModelResponse


class OpenAICompatibleModel(BaseLanguageModel):
    """
    Generic wrapper for any model provider that offers an OpenAI-compatible API
    (e.g., DeepSeek, Moonshot/Kimi, DashScope/Qwen, XAI, OpenAI itself).
    """

    def __init__(
        self,
        api_key: str | None,
        base_url: str,
        default_model: str,
        pricing_input: float = 0.0,
        pricing_output: float = 0.0,
    ):
        super().__init__(api_key=api_key)
        self.base_url = base_url
        self.default_model = default_model
        self.pricing_input = pricing_input
        self.pricing_output = pricing_output
        self.client = AsyncOpenAI(api_key=self.api_key, base_url=self.base_url)

        # Tiktoken is approximate for non-OpenAI models, but close enough for token limits.
        # We rely on the API response's usage dict for actual billing costs.
        try:
            self.tokenizer = tiktoken.encoding_for_model("gpt-4")
        except Exception:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")

    def calculate_cost(self, input_tokens: int, output_tokens: int, model_name: str) -> float:
        # Cost per 1M tokens typically
        return (input_tokens / 1_000_000 * self.pricing_input) + (
            output_tokens / 1_000_000 * self.pricing_output
        )

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
        json_mode: bool = False,
    ) -> ModelResponse:
        from typing import Any
        messages: list[Any] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        kwargs = {
            "model": self.default_model,
            "messages": messages,
            "temperature": temperature,
        }

        if max_tokens:
            kwargs["max_tokens"] = max_tokens

        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        response = await self.client.chat.completions.create(**kwargs)  # type: ignore

        content = response.choices[0].message.content or ""

        in_tokens = response.usage.prompt_tokens if response.usage else 0
        out_tokens = response.usage.completion_tokens if response.usage else 0

        cost = self.calculate_cost(in_tokens, out_tokens, self.default_model)

        return ModelResponse(
            content=content,
            input_tokens=in_tokens,
            output_tokens=out_tokens,
            cost_usd=cost,
            model_name=self.default_model,
            raw_response=response.model_dump(),
        )

    async def stream_generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
    ) -> AsyncGenerator[str]:
        from typing import Any
        messages: list[Any] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        stream = await self.client.chat.completions.create(
            model=self.default_model, messages=messages, temperature=temperature, stream=True
        )

        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
