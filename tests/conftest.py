"""Shared pytest fixtures.

These fixtures are available to all tests without importing.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from agency.agents.types import AgentResult
from agency.tools.registry import ToolRegistry


@pytest.fixture
def mock_llm_client(monkeypatch):
    """Return a mock LLMClient whose .chat() method can be configured per-test.

    Usage:
        async def test_something(mock_llm_client):
            mock_llm_client.chat.return_value = make_end_turn_response("Hello!")
    """
    from agency.connectors import llm as llm_module

    mock = MagicMock()
    mock.chat = AsyncMock()
    mock.model = "mock-model"

    monkeypatch.setattr(llm_module, "LLMClient", lambda **kwargs: mock)
    return mock


@pytest.fixture
def empty_registry() -> ToolRegistry:
    """An empty ToolRegistry."""
    return ToolRegistry()


def make_end_turn_response(text: str):
    """Build a minimal mock Anthropic Message with stop_reason='end_turn'."""
    block = MagicMock()
    block.type = "text"
    block.text = text

    response = MagicMock()
    response.stop_reason = "end_turn"
    response.content = [block]
    return response


def make_tool_use_response(tool_name: str, tool_id: str, tool_input: dict):
    """Build a mock Anthropic Message with stop_reason='tool_use'."""
    from anthropic.types import ToolUseBlock

    tool_block = MagicMock(spec=ToolUseBlock)
    tool_block.type = "tool_use"
    tool_block.id = tool_id
    tool_block.name = tool_name
    tool_block.input = tool_input

    response = MagicMock()
    response.stop_reason = "tool_use"
    response.content = [tool_block]
    return response
