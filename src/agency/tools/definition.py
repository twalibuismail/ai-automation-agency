"""ToolDefinition — the contract every tool must satisfy.

A tool is:
  - A name (string identifier Claude uses to call it)
  - A description (helps Claude decide when to use it)
  - A Pydantic model defining its input schema
  - An async handler that receives a validated input and returns a string

The Pydantic model is automatically converted to the JSON Schema format
that the Anthropic API requires. Field descriptions become parameter
descriptions in the schema — write them carefully.

Example:
    from pydantic import BaseModel, Field
    from agency.tools.definition import ToolDefinition

    class EchoInput(BaseModel):
        message: str = Field(description="The text to echo back")

    async def echo_handler(inp: EchoInput) -> str:
        return inp.message

    echo_tool = ToolDefinition(
        name="echo",
        description="Echo a message back to the caller.",
        input_model=EchoInput,
        handler=echo_handler,
    )
"""

from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel


@dataclass
class ToolDefinition:
    """Defines a tool that an agent can call."""

    name: str
    """Unique identifier. Must match [a-zA-Z0-9_-]+ (Anthropic requirement)."""

    description: str
    """Shown to Claude to explain when and how to use this tool."""

    input_model: type[BaseModel]
    """Pydantic model. Its JSON schema becomes the tool's input_schema."""

    handler: Callable[..., Coroutine[Any, Any, str]]
    """Async function: (validated_input: input_model) -> str result."""

    def to_anthropic_dict(self) -> dict[str, Any]:
        """Convert to the Anthropic API tool format."""
        schema = self.input_model.model_json_schema()
        # Remove Pydantic's title key — Anthropic doesn't need it
        schema.pop("title", None)
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": schema,
        }
