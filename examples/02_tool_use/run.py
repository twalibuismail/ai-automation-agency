"""Example 02 — Tool Use

An agent with two tools: a calculator and a datetime tool.

What you learn here:
  - How ToolDefinition wraps a Pydantic model + async handler
  - How ToolRegistry converts tools to Anthropic API format
  - How the agent's single tool_use round works (one LLM call → tool call → result → final answer)
  - The difference between stop_reason "tool_use" vs "end_turn"

Run:
    python examples/02_tool_use/run.py
"""

import asyncio

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from agency.agents.base import BaseAgent
from agency.tools.builtins.calculator import calculator_tool
from agency.tools.builtins.datetime_tool import datetime_tool
from agency.tools.registry import ToolRegistry

console = Console()


async def main() -> None:
    console.rule("[bold blue]Example 02 — Tool Use")

    # Build a registry with our two tools
    registry = ToolRegistry()
    registry.register(calculator_tool)
    registry.register(datetime_tool)

    # Show what tools look like in Anthropic API format
    tools_table = Table(title="Registered Tools", show_lines=True)
    tools_table.add_column("Name", style="cyan")
    tools_table.add_column("Description")
    for tool_dict in registry.to_anthropic_tools():
        tools_table.add_row(tool_dict["name"], tool_dict["description"])
    console.print(tools_table)

    agent = BaseAgent(
        system=(
            "You are a helpful assistant with access to a calculator and a clock. "
            "Always use the calculator tool for any arithmetic, even simple sums."
        ),
        tools=registry,
    )

    prompts = [
        "What is 1337 * 42?",
        "What is the current date and time in UTC?",
        "If I have 17 items at $4.99 each, what is the total cost?",
    ]

    for prompt in prompts:
        console.print(f"\n[bold yellow]User:[/] {prompt}")
        result = await agent.run(prompt)

        console.print(
            Panel(result.output, title="[bold green]Agent", border_style="green")
        )
        console.print(
            f"[dim]  tool_calls={result.tool_calls}  iterations={result.iterations}[/]"
        )


if __name__ == "__main__":
    asyncio.run(main())
