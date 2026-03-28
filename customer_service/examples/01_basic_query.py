"""Example 01 — Basic Agent Query (Agent SDK intro)

The simplest possible use of the Agent SDK: the query() function.
No custom tools. No complex setup. Just a prompt and a response.

What you learn:
  - How query() works: it's an async generator of message events
  - The difference between AssistantMessage (streaming) and ResultMessage (final)
  - How ClaudeAgentOptions configures the agent (system_prompt, model, max_turns)
  - Why you use anyio.run() instead of asyncio.run() with the Agent SDK

Compare to the from-scratch approach in examples/01_hello_agent/:
  - query() hides the HTTP client, retry logic, and message threading
  - You get the same result with ~5 lines instead of ~30

Run:
    python examples/01_basic_query.py
"""

import anyio
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    TextBlock,
    query,
)
from rich.console import Console
from rich.panel import Panel

console = Console()

SYSTEM_PROMPT = """You are Alex, a friendly customer service agent for ShopEasy e-commerce store.
You help customers with questions about their orders, shipping, returns, and products.
Keep your answers brief and helpful."""


async def main() -> None:
    console.rule("[bold blue]Example 01 — Basic Agent SDK Query")
    console.print(
        "[dim]Using query() — the simplest Agent SDK interface. No custom tools yet.[/]\n"
    )

    questions = [
        "Hi, I'm having trouble with an order. Can you help?",
        "What's your return policy?",
        "How long does shipping usually take?",
    ]

    for question in questions:
        console.print(f"[bold yellow]Customer:[/] {question}")

        # ── The Agent SDK query() call ────────────────────────────────────────
        # query() returns an async generator. Each iteration yields a message event.
        # We loop through events and check their type:
        #   - AssistantMessage: streaming text from Claude (may be partial)
        #   - ResultMessage: the final, complete result when the agent is done
        # ─────────────────────────────────────────────────────────────────────
        final_response = ""

        async for message in query(
            prompt=question,
            options=ClaudeAgentOptions(
                system_prompt=SYSTEM_PROMPT,
                model="claude-sonnet-4-6",
                max_turns=3,
            ),
        ):
            if isinstance(message, ResultMessage):
                final_response = message.result or final_response

            elif isinstance(message, AssistantMessage):
                # AssistantMessage.content is a list of blocks (TextBlock, ToolUseBlock, etc.)
                for block in message.content:
                    if isinstance(block, TextBlock):
                        final_response += block.text

        console.print(
            Panel(final_response.strip(), title="[bold green]Alex", border_style="green")
        )
        console.print()


if __name__ == "__main__":
    anyio.run(main)
