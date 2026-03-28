"""Unit tests for ToolRegistry."""

import pytest
from pydantic import BaseModel, Field

from agency.agents.types import ToolError
from agency.tools.definition import ToolDefinition
from agency.tools.registry import ToolRegistry


# ── Fixtures ──────────────────────────────────────────────────────────────────

class EchoInput(BaseModel):
    message: str = Field(description="Text to echo")


async def echo_handler(inp: EchoInput) -> str:
    return inp.message


echo_tool = ToolDefinition(
    name="echo",
    description="Echo a message.",
    input_model=EchoInput,
    handler=echo_handler,
)


class FailInput(BaseModel):
    message: str = Field(description="Will always fail")


async def fail_handler(inp: FailInput) -> str:
    raise RuntimeError("intentional failure")


fail_tool = ToolDefinition(
    name="fail",
    description="Always fails.",
    input_model=FailInput,
    handler=fail_handler,
)


# ── Tests ─────────────────────────────────────────────────────────────────────

def test_register_tool():
    registry = ToolRegistry()
    registry.register(echo_tool)
    assert "echo" in registry
    assert len(registry) == 1


def test_register_duplicate_raises():
    registry = ToolRegistry()
    registry.register(echo_tool)
    with pytest.raises(ValueError, match="already registered"):
        registry.register(echo_tool)


def test_to_anthropic_tools_format():
    registry = ToolRegistry()
    registry.register(echo_tool)
    tools = registry.to_anthropic_tools()

    assert len(tools) == 1
    t = tools[0]
    assert t["name"] == "echo"
    assert "description" in t
    assert "input_schema" in t
    # Pydantic title should be stripped
    assert "title" not in t["input_schema"]


async def test_dispatch_known_tool():
    registry = ToolRegistry()
    registry.register(echo_tool)
    result = await registry.dispatch("echo", {"message": "hello"})
    assert result == "hello"


async def test_dispatch_unknown_tool_raises():
    registry = ToolRegistry()
    with pytest.raises(ToolError, match="Unknown tool"):
        await registry.dispatch("nonexistent", {})


async def test_dispatch_invalid_input_raises():
    registry = ToolRegistry()
    registry.register(echo_tool)
    with pytest.raises(ToolError, match="input validation failed"):
        await registry.dispatch("echo", {"wrong_field": 123})


async def test_dispatch_handler_exception_returns_error_string():
    """Tool execution errors are returned as JSON strings, not raised."""
    registry = ToolRegistry()
    registry.register(fail_tool)
    result = await registry.dispatch("fail", {"message": "test"})
    assert "error" in result
    assert "intentional failure" in result


def test_names():
    registry = ToolRegistry()
    registry.register(echo_tool)
    assert registry.names() == ["echo"]
