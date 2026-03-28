"""ToolRegistry — register tools and dispatch tool_use calls from Claude.

The registry:
  1. Stores ToolDefinition objects keyed by name
  2. Converts them to the Anthropic API format (list[dict])
  3. Dispatches incoming tool_use blocks: validates input, calls handler

Usage:
    from agency.tools.registry import ToolRegistry

    registry = ToolRegistry()
    registry.register(calculator_tool)
    registry.register(web_search_tool)

    # Inside your agent loop:
    tools_for_api = registry.to_anthropic_tools()
    result_str = await registry.dispatch("calculator", {"expression": "2 + 2"})
"""

import json
from typing import Any

import structlog

from agency.agents.types import ToolError
from agency.tools.definition import ToolDefinition

logger = structlog.get_logger(__name__)


class ToolRegistry:
    """Registry for tool definitions used by an agent."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        """Register a tool definition."""
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' is already registered.")
        self._tools[tool.name] = tool
        logger.debug("tool.registered", name=tool.name)

    def to_anthropic_tools(self) -> list[dict[str, Any]]:
        """Return all tools in the Anthropic API format."""
        return [t.to_anthropic_dict() for t in self._tools.values()]

    async def dispatch(self, name: str, raw_input: dict[str, Any]) -> str:
        """Validate input and execute a tool by name.

        Args:
            name: Tool name as returned by the LLM in a tool_use block.
            raw_input: Raw dict from the tool_use block's `input` field.

        Returns:
            String result to be sent back as a tool_result.

        Raises:
            ToolError: If the tool is not found or execution fails.
        """
        if name not in self._tools:
            raise ToolError(f"Unknown tool: '{name}'. Registered: {list(self._tools)}")

        tool = self._tools[name]

        try:
            validated = tool.input_model.model_validate(raw_input)
        except Exception as exc:
            raise ToolError(f"Tool '{name}' input validation failed: {exc}") from exc

        try:
            result = await tool.handler(validated)
        except ToolError:
            raise
        except Exception as exc:
            logger.warning("tool.execution.error", tool=name, error=str(exc))
            # Return the error as a string so the agent can react to it
            return json.dumps({"error": str(exc)})

        return result

    def __contains__(self, name: str) -> bool:
        return name in self._tools

    def __len__(self) -> int:
        return len(self._tools)

    def names(self) -> list[str]:
        return list(self._tools.keys())
