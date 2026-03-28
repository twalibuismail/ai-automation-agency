"""Example 03 — FAQ Search (Lightweight RAG)

The agent searches a knowledge base to answer common questions.
This is a simplified version of RAG (Retrieval-Augmented Generation):
  1. Customer asks a question
  2. Agent calls search_faq tool with a query
  3. Tool returns relevant FAQ entries from the knowledge base
  4. Agent synthesises the retrieved info into a helpful answer

What you learn:
  - How grounded responses work: agent uses retrieved facts, not just training data
  - Tool chaining: the agent may call the FAQ tool multiple times with different queries
  - How the @tool description shapes when the model decides to use the tool
  - The difference between this lightweight keyword search and real vector search

What's different from real RAG:
  - Real RAG: embed the query → vector similarity search → top-k chunks
  - This example: keyword overlap scoring (no embeddings, no vector DB)
  - The agent's behaviour is the same either way — the tool is swappable

Run:
    python examples/03_faq_knowledge_base.py
"""

import anyio
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ResultMessage,
    TextBlock,
    create_sdk_mcp_server,
)
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from customer_service.tools.faq import search_faq_tool

console = Console()

SYSTEM_PROMPT = """You are Alex, a customer service agent for ShopEasy.

You have access to a knowledge base via the search_faq tool.
ALWAYS search the FAQ first before answering any customer question.
If the FAQ doesn't have a relevant answer, say so clearly and offer to escalate.

Format your answers clearly. If the FAQ gives you step-by-step instructions, use a numbered list."""


async def answer_question(question: str) -> str:
    mcp_server = create_sdk_mcp_server("faq-tools", tools=[search_faq_tool])
    options = ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        model="claude-sonnet-4-6",
        max_turns=5,
        mcp_servers={"faq": mcp_server},
    )

    final_response = ""
    async with ClaudeSDKClient(options=options) as client:
        await client.query(question)
        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        final_response += block.text
            elif isinstance(message, ResultMessage):
                if message.result:
                    final_response = message.result

    return final_response.strip()


async def main() -> None:
    console.rule("[bold blue]Example 03 — FAQ Search (Lightweight RAG)")
    console.print(
        "[dim]Agent searches the knowledge base before answering. "
        "Watch the tool calls in the logs.[/]\n"
    )

    questions = [
        "How long will my order take to arrive?",
        "I want to return something I bought 2 weeks ago — is that still possible?",
        "My product broke. Does it have a warranty?",
        "How do I reset my password?",
        "Do you ship to Germany?",
    ]

    for question in questions:
        console.print(f"[bold yellow]Customer:[/] {question}")
        response = await answer_question(question)
        console.print(Panel(Markdown(response), title="[bold green]Alex", border_style="green"))
        console.print()


if __name__ == "__main__":
    anyio.run(main)
