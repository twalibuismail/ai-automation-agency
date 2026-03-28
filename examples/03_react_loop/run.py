"""Example 03 — ReAct Loop

A multi-step task that requires chaining multiple tool calls.

What you learn here:
  - How the ReAct loop runs: think → act → observe → think → act → ...
  - How message history grows with each tool call round
  - How structlog produces structured log output for observability
  - The max_iterations safety guard

Run:
    python examples/03_react_loop/run.py

Watch the logs to see every step of the reasoning process.
"""

import asyncio
import logging

import structlog
from rich.console import Console
from rich.panel import Panel

from agency.agents.base import BaseAgent
from agency.tools.builtins.calculator import calculator_tool
from agency.tools.builtins.datetime_tool import datetime_tool
from agency.tools.registry import ToolRegistry

# ── Configure structlog for human-readable console output ────────────────────
structlog.configure(
    processors=[
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(logging.DEBUG),
    logger_factory=structlog.PrintLoggerFactory(),
)

console = Console()


async def main() -> None:
    console.rule("[bold blue]Example 03 — ReAct Loop")
    console.print("[dim]Watch the DEBUG logs below to see every iteration of the loop.[/]\n")

    registry = ToolRegistry()
    registry.register(calculator_tool)
    registry.register(datetime_tool)

    agent = BaseAgent(
        system=(
            "You are a precise analytical assistant. "
            "Break multi-step problems into individual tool calls. "
            "Show your reasoning before each tool call."
        ),
        tools=registry,
        max_iterations=8,
    )

    # This task requires multiple sequential tool calls:
    # 1. Get today's date
    # 2. Do several calculations
    task = (
        "I need to plan a project. Today I want to know:\n"
        "1. What is today's date?\n"
        "2. What is 365 * 3 (three years of days)?\n"
        "3. What is 40 * 52 (hours per week * weeks per year)?\n"
        "4. What is 2 ** 16 (a number I keep forgetting)?\n"
        "Give me a brief summary of all four answers."
    )

    console.print(f"[bold yellow]Task:[/]\n{task}\n")
    console.rule("[dim]Agent trace[/]")

    result = await agent.run(task)

    console.rule("[dim]Final result[/]")
    console.print(Panel(result.output, title="[bold green]Agent Output", border_style="green"))
    console.print(
        f"\n[bold]Stats:[/] {result.iterations} iteration(s), "
        f"tool calls: {result.tool_calls}"
    )


if __name__ == "__main__":
    asyncio.run(main())
