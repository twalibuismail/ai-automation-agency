"""Short-term (in-memory) conversation history.

Keeps the message list that gets sent to the LLM on every turn.
Handles the Anthropic message format correctly, including tool results.

Usage:
    from agency.memory.short_term import ConversationHistory

    history = ConversationHistory(system="You are a helpful assistant.")
    history.add_user("What is the capital of France?")
    # ... call LLM ...
    history.add_assistant(response.content)
    print(history.messages)
"""

from anthropic.types import ContentBlock, MessageParam


class ConversationHistory:
    """Typed, append-only conversation history for a single agent session."""

    def __init__(self, system: str | None = None) -> None:
        self.system = system
        self._messages: list[MessageParam] = []

    @property
    def messages(self) -> list[MessageParam]:
        """Return a copy of the current message list."""
        return list(self._messages)

    def add_user(self, content: str) -> None:
        """Append a plain user text message."""
        self._messages.append({"role": "user", "content": content})

    def add_assistant(self, content: list[ContentBlock] | str) -> None:
        """Append an assistant message (text or content block list)."""
        self._messages.append({"role": "assistant", "content": content})  # type: ignore[arg-type]

    def add_tool_results(self, results: list[dict]) -> None:  # type: ignore[type-arg]
        """Append tool results as a user message (Anthropic format)."""
        self._messages.append({"role": "user", "content": results})  # type: ignore[arg-type]

    def clear(self) -> None:
        """Reset conversation history."""
        self._messages.clear()

    def __len__(self) -> int:
        return len(self._messages)

    def __repr__(self) -> str:
        return f"ConversationHistory(turns={len(self._messages)})"
