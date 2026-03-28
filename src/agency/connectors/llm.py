"""LLMClient — thin wrapper over anthropic.AsyncAnthropic.

This is the only place in the codebase that imports `anthropic` directly.
All agents call this client instead of the SDK directly, so:
  - The model name lives in one place (settings.model)
  - Retries and error handling are centralised
  - Tests can mock this class without patching anthropic internals

Usage:
    from agency.connectors.llm import LLMClient
    client = LLMClient()
    message = await client.chat(messages=[{"role": "user", "content": "Hello"}])
"""

from anthropic import AsyncAnthropic
from anthropic.types import Message, MessageParam
from tenacity import retry, stop_after_attempt, wait_exponential

from agency.config import settings


class LLMClient:
    """Async wrapper around the Anthropic Messages API."""

    def __init__(self, model: str | None = None) -> None:
        self._client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        self.model = model or settings.model

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(4),
        reraise=True,
    )
    async def chat(
        self,
        messages: list[MessageParam],
        *,
        system: str | None = None,
        tools: list[dict] | None = None,  # type: ignore[type-arg]
        max_tokens: int = 4096,
    ) -> Message:
        """Send a chat request and return the full Message response.

        Args:
            messages: Conversation history in Anthropic MessageParam format.
            system: Optional system prompt.
            tools: Optional list of tool definitions (Anthropic format).
            max_tokens: Maximum tokens in the response.

        Returns:
            Anthropic Message object. Check `.stop_reason` and `.content`.
        """
        kwargs: dict = {  # type: ignore[type-arg]
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": messages,
        }
        if system:
            kwargs["system"] = system
        if tools:
            kwargs["tools"] = tools

        return await self._client.messages.create(**kwargs)
