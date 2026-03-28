"""Example 06 — Real Workflow: Research Assistant

A complete, end-to-end autonomous research assistant that:
  1. Searches the web for information on a topic
  2. Stores findings in long-term vector memory
  3. Generates a structured research report
  4. Answers follow-up questions using the stored knowledge (RAG)

This brings together everything from examples 01–05:
  ✓ BaseAgent with ReAct loop
  ✓ Tool use (web_search, calculator)
  ✓ Short-term memory (conversation history)
  ✓ Long-term memory (ChromaDB RAG)
  ✓ Multi-agent pipeline (researcher → report writer)

Run:
    python examples/06_real_workflow/run.py
"""

import asyncio

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.rule import Rule

from agency.agents.base import BaseAgent
from agency.memory.long_term import VectorMemory
from agency.tools.builtins.calculator import calculator_tool
from agency.tools.builtins.web_search import web_search_tool
from agency.tools.definition import ToolDefinition
from agency.tools.registry import ToolRegistry
from agency.workflows.pipeline import Pipeline

console = Console()

RESEARCH_TOPIC = "AI agents and autonomous systems in 2025"


# ── Custom tool: save to vector memory ───────────────────────────────────────

def make_memory_tool(memory: VectorMemory) -> ToolDefinition:
    """Create a tool that lets an agent save findings to long-term memory."""
    from pydantic import BaseModel, Field

    class SaveMemoryInput(BaseModel):
        text: str = Field(description="The text or finding to save to memory.")
        topic: str = Field(description="A short topic label for this piece of knowledge.")

    async def save_to_memory(inp: SaveMemoryInput) -> str:
        doc_id = memory.add(inp.text, metadata={"topic": inp.topic})
        return f"Saved to memory with ID: {doc_id[:8]}"

    return ToolDefinition(
        name="save_to_memory",
        description=(
            "Save an important finding or piece of information to long-term memory "
            "so it can be retrieved later."
        ),
        input_model=SaveMemoryInput,
        handler=save_to_memory,
    )


# ── Stage 1: Research agent ───────────────────────────────────────────────────

async def run_researcher(topic: str, memory: VectorMemory) -> str:
    console.print(Rule("[bold cyan]Stage 1: Research Agent"))

    registry = ToolRegistry()
    registry.register(web_search_tool)
    registry.register(make_memory_tool(memory))
    registry.register(calculator_tool)

    researcher = BaseAgent(
        system=(
            "You are a thorough research assistant. For the given topic:\n"
            "1. Search the web multiple times with different queries to gather diverse facts\n"
            "2. Save each important finding to memory using the save_to_memory tool\n"
            "3. After saving at least 4 findings, summarise what you found\n\n"
            "Be systematic: search, save, search again, save again."
        ),
        tools=registry,
        max_iterations=12,
    )

    result = await researcher.run(f"Research this topic thoroughly: {topic}")
    console.print(Panel(result.output, title="[cyan]Research Summary", border_style="cyan"))
    console.print(f"[dim]  iterations={result.iterations}, tool_calls={result.tool_calls}[/]")
    return result.output


# ── Stage 2: Report writer ────────────────────────────────────────────────────

async def run_report_writer(research_notes: str) -> str:
    console.print(Rule("[bold green]Stage 2: Report Writer"))

    writer = BaseAgent(
        system=(
            "You are a professional technical writer. "
            "Transform research notes into a well-structured report with:\n"
            "- Executive Summary (2-3 sentences)\n"
            "- Key Findings (bullet points)\n"
            "- Implications (1 paragraph)\n"
            "- Conclusion (1-2 sentences)\n\n"
            "Use markdown formatting."
        ),
    )

    result = await writer.run(
        f"Write a research report based on these notes:\n\n{research_notes}"
    )
    console.print(Markdown(result.output))
    return result.output


# ── Stage 3: Q&A with RAG ─────────────────────────────────────────────────────

async def run_qa_session(memory: VectorMemory) -> None:
    console.print(Rule("[bold yellow]Stage 3: Q&A Using Long-term Memory (RAG)"))

    questions = [
        "What are the main capabilities of AI agents?",
        "What challenges exist in deploying autonomous systems?",
    ]

    for question in questions:
        console.print(f"\n[bold yellow]Q:[/] {question}")

        # Retrieve relevant context from memory
        context_docs = memory.search(question, k=3)
        context = "\n".join(f"- {d['document']}" for d in context_docs)

        if not context.strip():
            context = "No relevant context found in memory."

        # Answer grounded in retrieved memory
        qa_agent = BaseAgent(
            system=(
                "Answer questions using only the provided context. "
                "If the context doesn't contain enough information, say so clearly.\n\n"
                f"Context from research memory:\n{context}"
            )
        )
        result = await qa_agent.run(question)
        console.print(Panel(result.output, title="[yellow]Answer (RAG)", border_style="yellow"))


# ── Main ──────────────────────────────────────────────────────────────────────

async def main() -> None:
    console.rule("[bold white]Example 06 — Research Assistant (Full Workflow)")
    console.print(f"\n[bold]Topic:[/] {RESEARCH_TOPIC}\n")

    # Shared long-term memory across all stages
    memory = VectorMemory(collection="research_assistant")

    # Stage 1: Research and collect findings into memory
    research_notes = await run_researcher(RESEARCH_TOPIC, memory)

    console.print(f"\n[dim]Documents saved to memory: {memory.count()}[/]")

    # Stage 2: Turn notes into a polished report
    await run_report_writer(research_notes)

    # Stage 3: Answer follow-up questions using stored knowledge
    await run_qa_session(memory)

    # Clean up (optional — remove if you want memory to persist)
    memory.clear()
    console.print("\n[dim]Memory cleared.[/]")


if __name__ == "__main__":
    asyncio.run(main())
