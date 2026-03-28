"""Example 05 — Multi-Agent Orchestration

A supervisor agent delegates sub-tasks to specialised worker agents,
then synthesises their outputs into a final answer.

Patterns demonstrated:
  - Sequential pipeline: researcher → writer
  - Parallel pipeline: multiple fact-checkers running simultaneously
  - Supervisor pattern: one agent orchestrates others

What you learn here:
  - How Pipeline.run_sequential() chains agent outputs
  - How Pipeline.run_parallel() uses asyncio.TaskGroup
  - How to design specialised agents with focused system prompts
  - The power of decomposing complex tasks across agents

Run:
    python examples/05_multi_agent/run.py
"""

import asyncio

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule

from agency.agents.base import BaseAgent
from agency.tools.builtins.calculator import calculator_tool
from agency.tools.builtins.web_search import web_search_tool
from agency.tools.registry import ToolRegistry
from agency.workflows.pipeline import Pipeline

console = Console()


# ── Part A: Sequential pipeline ──────────────────────────────────────────────

async def demo_sequential() -> None:
    console.print(Rule("[bold blue]Part A — Sequential Pipeline: Researcher → Writer"))

    search_registry = ToolRegistry()
    search_registry.register(web_search_tool)

    researcher = BaseAgent(
        system=(
            "You are a research assistant. When given a topic, search the web and "
            "return a structured list of key facts. Be thorough and factual. "
            "Format as a bullet list."
        ),
        tools=search_registry,
    )

    writer = BaseAgent(
        system=(
            "You are a technical writer. You receive a list of research notes and "
            "transform them into a clear, well-structured paragraph for a general audience. "
            "Keep it under 150 words."
        ),
    )

    pipeline = Pipeline([researcher, writer])
    topic = "What is retrieval-augmented generation (RAG) in AI?"

    console.print(f"\n[bold yellow]Topic:[/] {topic}\n")
    results = await pipeline.run_sequential(topic)

    for i, result in enumerate(results, 1):
        labels = ["Research Notes", "Final Article"]
        console.print(
            Panel(
                result.output,
                title=f"[bold]Step {i}: {labels[i-1]}[/]",
                border_style="cyan" if i == 1 else "green",
            )
        )
        console.print(f"[dim]  tool_calls={result.tool_calls}[/]\n")


# ── Part B: Parallel pipeline ─────────────────────────────────────────────────

async def demo_parallel() -> None:
    console.print(Rule("[bold blue]Part B — Parallel Pipeline: Multiple Specialists"))

    calc_registry = ToolRegistry()
    calc_registry.register(calculator_tool)

    # Three independent specialists that all answer the same question simultaneously
    optimist = BaseAgent(
        system="You are an optimistic analyst. Focus on opportunities and upsides.",
        tools=calc_registry,
    )
    pessimist = BaseAgent(
        system="You are a risk-focused analyst. Focus on challenges, risks, and downsides.",
        tools=calc_registry,
    )
    realist = BaseAgent(
        system=(
            "You are a balanced realist analyst. "
            "Consider both opportunities and risks equally."
        ),
        tools=calc_registry,
    )

    pipeline = Pipeline([optimist, pessimist, realist])
    question = (
        "A startup wants to build an AI automation agency. "
        "They have $500,000 budget. What is your analysis?"
    )

    console.print(f"\n[bold yellow]Question (sent to all three in parallel):[/]\n{question}\n")
    results = await pipeline.run_parallel(question)

    labels = ["Optimist", "Pessimist", "Realist"]
    colors = ["green", "red", "yellow"]
    for label, color, result in zip(labels, colors, results):
        console.print(
            Panel(
                result.output,
                title=f"[bold {color}]{label}[/]",
                border_style=color,
            )
        )

    # Synthesiser reads all three perspectives
    console.print(Rule("[dim]Synthesiser agent[/]"))
    combined = "\n\n".join(
        f"### {label}\n{r.output}" for label, r in zip(labels, results)
    )
    synthesiser = BaseAgent(
        system=(
            "You synthesise multiple expert opinions into a single balanced recommendation. "
            "Be decisive. End with a clear recommendation."
        )
    )
    synthesis = await synthesiser.run(
        f"Here are three analyst perspectives on the same question:\n\n{combined}\n\n"
        "Synthesise these into a single, actionable recommendation."
    )
    console.print(
        Panel(synthesis.output, title="[bold white]Synthesis", border_style="white")
    )


async def main() -> None:
    await demo_sequential()
    console.print()
    await demo_parallel()


if __name__ == "__main__":
    asyncio.run(main())
