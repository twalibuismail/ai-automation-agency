"""Typed result and error classes for agent runs."""

from dataclasses import dataclass, field


@dataclass
class AgentResult:
    """Successful agent run result."""

    output: str
    """Final text output from the agent."""

    iterations: int = 0
    """Number of tool-call rounds that occurred."""

    tool_calls: list[str] = field(default_factory=list)
    """Names of tools that were called, in order."""


class AgentError(Exception):
    """Raised when an agent run fails unrecoverably."""

    def __init__(self, message: str, iterations: int = 0) -> None:
        super().__init__(message)
        self.iterations = iterations


class ToolError(Exception):
    """Raised when a tool execution fails."""
