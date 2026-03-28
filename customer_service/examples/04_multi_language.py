"""Example 04 — Multi-Language Support

The agent automatically detects the customer's language and responds in kind.
No translation API is needed — Claude's multilingual capability handles this natively.

What you learn:
  - How system prompt instructions shape language behaviour
  - That Claude can handle ~100+ languages out of the box
  - How to test multi-language behaviour without changing any code
  - The difference between language detection via prompt vs dedicated tool

Design note:
  The system prompt says: "Always respond in the same language the customer is using."
  That single instruction is enough — no language detection code required.
  This is a key lesson: good prompt engineering can replace entire code modules.

Languages tested: English, Spanish, French, Arabic, Chinese (Mandarin), Portuguese

Run:
    python examples/04_multi_language.py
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
from rich.panel import Panel

from customer_service.tools.faq import search_faq_tool
from customer_service.tools.orders import lookup_order_tool

console = Console()

SYSTEM_PROMPT = """You are Alex, a multilingual customer service agent for ShopEasy.

CRITICAL LANGUAGE RULE:
Detect the language the customer is writing in and respond ENTIRELY in that language.
Do not mix languages. Do not switch to English unless the customer does first.

You have access to order lookup and FAQ search tools. Use them as needed.
Be warm, professional, and helpful in every language."""


async def serve_customer(message: str, language_label: str) -> None:
    mcp_server = create_sdk_mcp_server(
        "multilang-tools",
        tools=[lookup_order_tool, search_faq_tool],
    )
    options = ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        model="claude-sonnet-4-6",
        max_turns=5,
        mcp_servers={"tools": mcp_server},
    )

    final_response = ""
    async with ClaudeSDKClient(options=options) as client:
        await client.query(message)
        async for msg in client.receive_response():
            if isinstance(msg, AssistantMessage):
                for block in msg.content:
                    if isinstance(block, TextBlock):
                        final_response += block.text
            elif isinstance(msg, ResultMessage):
                if msg.result:
                    final_response = msg.result

    console.print(f"[bold yellow]{language_label}:[/] {message}")
    console.print(
        Panel(final_response.strip(), title="[bold green]Alex", border_style="green")
    )
    console.print()


async def main() -> None:
    console.rule("[bold blue]Example 04 — Multi-Language Support")
    console.print(
        "[dim]The agent automatically mirrors the customer's language. "
        "No translation API required.[/]\n"
    )

    # Each tuple: (customer message, language label)
    test_messages = [
        (
            "Hello, where is my order ORD-1002?",
            "English",
        ),
        (
            "Hola, ¿cuánto tiempo tarda el envío internacional?",
            "Spanish",
        ),
        (
            "Bonjour, je voudrais retourner un produit défectueux. Comment faire?",
            "French",
        ),
        (
            "مرحباً، هل يمكنني إلغاء طلبي بعد ساعة من تقديمه؟",
            "Arabic",
        ),
        (
            "你好，我的订单 ORD-1003 什么时候能到？",
            "Chinese (Mandarin)",
        ),
        (
            "Olá, qual é a política de devolução de vocês?",
            "Portuguese",
        ),
    ]

    for message, lang in test_messages:
        await serve_customer(message, lang)


if __name__ == "__main__":
    anyio.run(main)
