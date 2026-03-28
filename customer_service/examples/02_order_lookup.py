"""Example 02 — Custom Tool: Order Lookup

Introduces custom tools via the Agent SDK.
When you need your own business logic (not just file/web/shell access),
you use @tool + create_sdk_mcp_server + ClaudeSDKClient.

What you learn:
  - The @tool decorator: name, description, schema dict
  - create_sdk_mcp_server: bundles tools into an MCP server
  - ClaudeSDKClient: required when using custom tools (query() won't work here)
  - The async with client pattern for resource management
  - How to distinguish ToolUseBlock from TextBlock in AssistantMessage

Key difference from query():
  query() → only works with built-in tools (Read, Write, Bash, WebSearch, ...)
  ClaudeSDKClient + create_sdk_mcp_server → required for YOUR custom tools

Run:
    python examples/02_order_lookup.py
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
from rich.rule import Rule

from customer_service.tools.orders import lookup_order_tool

console = Console()

SYSTEM_PROMPT = """You are Alex, a customer service agent for ShopEasy.
When a customer mentions an order ID (format: ORD-XXXX), use the lookup_order tool
to get the latest status and share it clearly with the customer.
Be empathetic and offer next steps based on the order status."""


async def run_with_order_tool(customer_message: str) -> None:
    console.print(f"[bold yellow]Customer:[/] {customer_message}")

    # ── Step 1: Create an MCP server with our custom tool ─────────────────────
    # The Agent SDK communicates with tools via MCP (Model Context Protocol).
    # create_sdk_mcp_server() wraps our @tool functions into an MCP server
    # that the SDK can communicate with automatically.
    # ─────────────────────────────────────────────────────────────────────────
    mcp_server = create_sdk_mcp_server(
        "order-tools",          # server name (arbitrary)
        tools=[lookup_order_tool],
    )

    options = ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        model="claude-sonnet-4-6",
        max_turns=5,
        mcp_servers={"orders": mcp_server},
    )

    # ── Step 2: Use ClaudeSDKClient (required for custom tools) ───────────────
    # ClaudeSDKClient is an async context manager — it handles:
    #   - Starting the MCP server subprocess
    #   - Managing the connection lifecycle
    #   - Cleaning up on exit
    # ─────────────────────────────────────────────────────────────────────────
    final_response = ""

    async with ClaudeSDKClient(options=options) as client:
        await client.query(customer_message)

        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        final_response += block.text
            elif isinstance(message, ResultMessage):
                if message.result:
                    final_response = message.result

    console.print(
        Panel(final_response.strip(), title="[bold green]Alex", border_style="green")
    )


async def main() -> None:
    console.rule("[bold blue]Example 02 — Custom Tool: Order Lookup")
    console.print("[dim]Using ClaudeSDKClient + create_sdk_mcp_server for custom tools[/]\n")

    test_cases = [
        "Hi, can you check the status of order ORD-1002?",
        "My order ORD-1005 was marked as defective. What's happening with the return?",
        "I want to track order ORD-9999",   # non-existent order
    ]

    for message in test_cases:
        await run_with_order_tool(message)
        console.print()


if __name__ == "__main__":
    anyio.run(main)
