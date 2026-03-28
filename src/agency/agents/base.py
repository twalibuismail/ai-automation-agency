"""BaseAgent — the ReAct loop.

This is the heart of the codebase. Every agent extends this class.

The loop:
    1. Send messages (+ optional tools) to Claude
    2. If stop_reason == "end_turn" → return final text
    3. If stop_reason == "tool_use" → execute each tool call, append results, go to 1
    4. If max_iterations exceeded → raise AgentError

Usage:
    from agency.agents.base import BaseAgent
    from agency.tools.registry import ToolRegistry

    registry = ToolRegistry()
    registry.register(calculator_tool)

    agent = BaseAgent(system="You are a helpful assistant.", tools=registry)
    result = await agent.run("What is 2 ** 10?")
    print(result.output)
"""

import structlog
from anthropic.types import MessageParam, ToolUseBlock

from agency.agents.types import AgentError, AgentResult
from agency.config import settings
from agency.connectors.llm import LLMClient

logger = structlog.get_logger(__name__)


class BaseAgent:
    """An autonomous agent that runs the ReAct (Reason + Act) loop.

    Subclass this to create specialised agents. Override `system` to give
    the agent a persona, and pass a `ToolRegistry` to enable tool use.
    """

    def __init__(
        self,
        system: str = "You are a helpful AI assistant.",
        tools: "ToolRegistry | None" = None,  # type: ignore[name-defined]  # noqa: F821
        model: str | None = None,
        max_iterations: int | None = None,
    ) -> None:
        self.system = system
        self.tools = tools
        self.client = LLMClient(model=model)
        self.max_iterations = max_iterations or settings.max_iterations
        self._log = logger.bind(agent=self.__class__.__name__)

    async def run(self, user_message: str) -> AgentResult:
        """Run the agent on a user message and return the result.

        Args:
            user_message: The initial prompt from the user.

        Returns:
            AgentResult with the final text output and execution stats.

        Raises:
            AgentError: If the agent exceeds max_iterations or encounters
                        an unrecoverable error.
        """
        messages: list[MessageParam] = [{"role": "user", "content": user_message}]
        tool_definitions = self.tools.to_anthropic_tools() if self.tools else None
        iterations = 0
        tool_calls_made: list[str] = []

        self._log.info("agent.run.start", user_message=user_message[:100])

        while iterations < self.max_iterations:
            response = await self.client.chat(
                messages=messages,
                system=self.system,
                tools=tool_definitions,
            )

            self._log.debug(
                "agent.llm.response",
                stop_reason=response.stop_reason,
                iteration=iterations,
            )

            # Append assistant message to history
            messages.append({"role": "assistant", "content": response.content})  # type: ignore[arg-type]

            if response.stop_reason == "end_turn":
                # Extract the final text response
                final_text = ""
                for block in response.content:
                    if hasattr(block, "text"):
                        final_text += block.text

                self._log.info(
                    "agent.run.complete",
                    iterations=iterations,
                    tool_calls=tool_calls_made,
                )
                return AgentResult(
                    output=final_text,
                    iterations=iterations,
                    tool_calls=tool_calls_made,
                )

            if response.stop_reason == "tool_use":
                if self.tools is None:
                    raise AgentError("Agent received tool_use but has no tools registered.")

                # Execute each tool call and collect results
                tool_results = []
                for block in response.content:
                    if not isinstance(block, ToolUseBlock):
                        continue

                    tool_calls_made.append(block.name)
                    self._log.info("agent.tool.call", tool=block.name, input=block.input)

                    result_content = await self.tools.dispatch(block.name, block.input)

                    self._log.debug("agent.tool.result", tool=block.name, result=result_content[:200])

                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result_content,
                        }
                    )

                messages.append({"role": "user", "content": tool_results})  # type: ignore[arg-type]
                iterations += 1
                continue

            # Unexpected stop_reason
            raise AgentError(
                f"Unexpected stop_reason: {response.stop_reason}",
                iterations=iterations,
            )

        raise AgentError(
            f"Agent exceeded max_iterations ({self.max_iterations})",
            iterations=iterations,
        )


# Avoid circular import — import ToolRegistry type only for annotation
from agency.tools.registry import ToolRegistry  # noqa: E402, F401
