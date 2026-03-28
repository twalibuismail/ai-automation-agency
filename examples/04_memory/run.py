"""Example 04 — Memory

Demonstrates both short-term (conversation history) and long-term (ChromaDB vector) memory.

What you learn here:
  - Short-term memory: how the agent retains context across multiple turns
  - Long-term memory: how to store documents and retrieve them semantically
  - How RAG works: store knowledge → search at query time → inject into prompt

Run:
    python examples/04_memory/run.py

Note: ChromaDB data is saved to ./data/chroma (configured in .env).
"""

import asyncio

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from agency.agents.base import BaseAgent
from agency.connectors.llm import LLMClient
from agency.memory.long_term import VectorMemory
from agency.memory.short_term import ConversationHistory

console = Console()


# ── Part A: Short-term memory (multi-turn conversation) ──────────────────────

async def demo_short_term_memory() -> None:
    console.rule("[bold blue]Part A — Short-term Memory (multi-turn conversation)")

    # BaseAgent automatically maintains message history within a session.
    # Each call to agent.run() starts fresh — history is per-run by default.
    # Here we'll use ConversationHistory directly to show how it works.

    history = ConversationHistory(system="You are a helpful assistant with a great memory.")
    client = LLMClient()

    # Simulate a multi-turn conversation manually
    turns = [
        "My name is Alex and I love astronomy.",
        "What is my favourite subject?",
        "What did I say my name was?",
    ]

    for user_input in turns:
        console.print(f"\n[bold yellow]User:[/] {user_input}")
        history.add_user(user_input)

        response = await client.chat(
            messages=history.messages,
            system=history.system,
        )

        # Extract text
        reply = ""
        for block in response.content:
            if hasattr(block, "text"):
                reply += block.text

        history.add_assistant(response.content)
        console.print(Panel(reply, title="[bold green]Agent", border_style="green"))

    console.print(f"\n[dim]Total conversation turns: {len(history)}[/]")


# ── Part B: Long-term memory (RAG with ChromaDB) ─────────────────────────────

async def demo_long_term_memory() -> None:
    console.rule("[bold blue]Part B — Long-term Memory (ChromaDB RAG)")

    memory = VectorMemory(collection="example_04")

    # Store some knowledge documents
    documents = [
        ("Python was created by Guido van Rossum and released in 1991.", {"topic": "python"}),
        ("Anthropic was founded in 2021 by Dario Amodei, Daniela Amodei, and others.", {"topic": "anthropic"}),
        ("Claude is an AI assistant made by Anthropic, designed to be helpful, harmless, and honest.", {"topic": "claude"}),
        ("The ReAct pattern combines reasoning and acting in LLM agents.", {"topic": "agents"}),
        ("ChromaDB is an open-source vector database for storing embeddings.", {"topic": "chromadb"}),
    ]

    console.print("\n[bold]Storing documents in vector memory...[/]")
    for text, meta in documents:
        doc_id = memory.add(text, metadata=meta)
        console.print(f"  [dim]+ {doc_id[:8]}... [{meta['topic']}][/]")

    console.print(f"\n[dim]Total documents stored: {memory.count()}[/]")

    # Now demonstrate semantic search
    queries = [
        "Who made Claude?",
        "What is the history of Python?",
        "How do agents reason and act?",
    ]

    for query in queries:
        console.print(f"\n[bold yellow]Query:[/] {query}")
        results = memory.search(query, k=2)

        table = Table(show_lines=True)
        table.add_column("Distance", style="dim", width=10)
        table.add_column("Document")
        for r in results:
            table.add_row(f"{r['distance']:.4f}", r["document"])
        console.print(table)

        # Use the top result to ground the agent's answer
        context = results[0]["document"] if results else "No relevant context found."
        agent = BaseAgent(
            system=(
                f"Answer questions using this context:\n\n{context}\n\n"
                "Be concise. If the context doesn't answer the question, say so."
            )
        )
        result = await agent.run(query)
        console.print(Panel(result.output, title="[green]RAG Answer", border_style="green"))

    # Clean up example data
    memory.clear()


async def main() -> None:
    await demo_short_term_memory()
    await demo_long_term_memory()


if __name__ == "__main__":
    asyncio.run(main())
