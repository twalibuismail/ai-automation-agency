"""Unit tests for BaseAgent — mocked LLM, no real API calls."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from agency.agents.base import BaseAgent
from agency.agents.types import AgentError
from tests.conftest import make_end_turn_response, make_tool_use_response


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_agent_with_mock_client(mock_response_sequence: list) -> tuple[BaseAgent, MagicMock]:
    """Create a BaseAgent whose LLMClient.chat returns values from the sequence."""
    agent = BaseAgent(system="Test agent")
    mock_client = MagicMock()
    mock_client.chat = AsyncMock(side_effect=mock_response_sequence)
    agent.client = mock_client
    return agent, mock_client


# ── Tests ─────────────────────────────────────────────────────────────────────

async def test_simple_end_turn():
    """Agent returns output when LLM gives end_turn on first call."""
    response = make_end_turn_response("Hello, world!")
    agent, _ = _make_agent_with_mock_client([response])

    result = await agent.run("Say hello")
    assert result.output == "Hello, world!"
    assert result.iterations == 0
    assert result.tool_calls == []


async def test_tool_use_then_end_turn():
    """Agent executes a tool and returns the final answer."""
    from pydantic import BaseModel, Field
    from agency.tools.definition import ToolDefinition
    from agency.tools.registry import ToolRegistry

    class EchoInput(BaseModel):
        msg: str = Field(description="message")

    async def echo(inp: EchoInput) -> str:
        return f"echo: {inp.msg}"

    tool = ToolDefinition(name="echo", description="echo", input_model=EchoInput, handler=echo)
    registry = ToolRegistry()
    registry.register(tool)

    tool_use_response = make_tool_use_response("echo", "tool_123", {"msg": "hi"})
    end_turn_response = make_end_turn_response("The echo said: echo: hi")

    agent, mock_client = _make_agent_with_mock_client([tool_use_response, end_turn_response])
    agent.tools = registry

    result = await agent.run("Echo 'hi'")
    assert result.output == "The echo said: echo: hi"
    assert result.iterations == 1
    assert result.tool_calls == ["echo"]


async def test_max_iterations_raises():
    """Agent raises AgentError when max_iterations is exceeded."""
    # Always return tool_use to force infinite loop
    tool_use = make_tool_use_response("nonexistent", "id1", {})

    # We need a registry so the agent doesn't fail on the "no tools" check
    from pydantic import BaseModel, Field
    from agency.tools.definition import ToolDefinition
    from agency.tools.registry import ToolRegistry

    class DummyInput(BaseModel):
        x: str = Field(description="x")

    tool = ToolDefinition(
        name="nonexistent",
        description="d",
        input_model=DummyInput,
        handler=AsyncMock(return_value="ok"),
    )
    registry = ToolRegistry()
    registry.register(tool)

    agent, mock_client = _make_agent_with_mock_client([tool_use] * 10)
    agent.tools = registry
    agent.max_iterations = 2

    with pytest.raises(AgentError, match="max_iterations"):
        await agent.run("loop forever")


async def test_tool_use_without_registry_raises():
    """Agent raises AgentError if LLM calls a tool but no registry is set."""
    tool_use = make_tool_use_response("some_tool", "id1", {})
    agent, _ = _make_agent_with_mock_client([tool_use])
    agent.tools = None

    with pytest.raises(AgentError, match="no tools registered"):
        await agent.run("do something")
