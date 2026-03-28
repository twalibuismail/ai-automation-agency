"""Example 01 — Hello Agent

The simplest possible agent: a single LLM call with no tools.

What you learn here:
  - How LLMClient wraps the Anthropic SDK
  - How BaseAgent manages the system prompt and message history
  - What an AgentResult looks like

Run:
    python examples/01_hello_agent/run.py
"""

import asyncio

from rich.console import Console
from rich.panel import Panel

from agency.agents.base import BaseAgent

console = Console()


async def main() -> None:
    console.rule("[bold blue]Example 01 — Hello Agent")

    # Create an agent with a custom system prompt and no tools
    agent = BaseAgent(
        system=(
            "You are a friendly AI assistant named Agency. "
            "Keep your answers concise and helpful."
        )
    )

    questions = [
        "What is an AI agent?",
        "What is the ReAct pattern in AI?",
        "Name three real-world use cases for autonomous AI agents.",
    ]

    for question in questions:
        console.print(f"\n[bold yellow]User:[/] {question}")

        result = await agent.run(question)

        console.print(
            Panel(
                result.output,
                title="[bold green]Agent",
                border_style="green",
            )
        )
        console.print(f"[dim]  iterations={result.iterations}  tool_calls={result.tool_calls}[/]")


if __name__ == "__main__":
    asyncio.run(main())
