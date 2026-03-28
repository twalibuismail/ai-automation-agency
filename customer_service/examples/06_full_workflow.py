"""Example 06 — Full Customer Service Workflow

Everything together: all 4 tools, multi-language, escalation, hooks, and session tracking.
This is what a production-grade customer service agent looks like with the Agent SDK.

Features demonstrated:
  ✓ All 4 custom tools (order lookup, FAQ search, ticket creation, escalation)
  ✓ Multi-language (customer messages in different languages)
  ✓ Escalation with audit trail
  ✓ PostToolUse + PreToolUse hooks for observability
  ✓ Usage tracking (token costs per conversation)
  ✓ Session ID capture for conversation history
  ✓ RateLimitEvent handling

What you learn:
  - AssistantMessage.usage: track token costs per turn
  - SystemMessage with subtype="init": capture the session ID
  - RateLimitEvent: gracefully handle rate limiting
  - How to structure a production agent with full observability

Run:
    python examples/06_full_workflow.py
"""

from __future__ import annotations

import anyio
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    HookMatcher,
    RateLimitEvent,
    ResultMessage,
    SystemMessage,
    TextBlock,
    create_sdk_mcp_server,
)
from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table

from customer_service.tools.escalation import escalate_to_human_tool
from customer_service.tools.faq import search_faq_tool
from customer_service.tools.orders import lookup_order_tool
from customer_service.tools.tickets import create_ticket_tool

console = Console()

SYSTEM_PROMPT = """You are Alex, a multilingual customer service agent for ShopEasy.

LANGUAGE: Always respond in the customer's language.

TOOLS:
- lookup_order: check order status (use when customer mentions an order ID)
- search_faq: search knowledge base (use for general questions)
- create_support_ticket: create ticket for issues needing follow-up
- escalate_to_human: hand off to human (use when customer is frustrated or requests it)

WORKFLOW:
1. Greet the customer warmly
2. Search FAQ or look up order as appropriate
3. Provide a clear, helpful answer
4. If unresolved after 2 tries OR customer is frustrated → escalate
5. Always end with a clear next step"""


# ── Hooks for production observability ───────────────────────────────────────

tool_call_log: list[dict] = []

async def pre_tool_hook(input_data: dict, tool_use_id: str, context: dict) -> dict:
    """Log tool calls before execution."""
    tool_call_log.append({
        "tool": input_data.get("tool_name"),
        "input_keys": list(input_data.get("tool_input", {}).keys()),
        "status": "started",
    })
    console.print(
        f"  [dim]→ Calling [cyan]{input_data.get('tool_name')}[/cyan]...[/]"
    )
    return {}  # return {} to allow tool to proceed (return {"decision": "block"} to abort)


async def post_tool_hook(input_data: dict, tool_use_id: str, context: dict) -> dict:
    """Log tool results after execution."""
    tool_name = input_data.get("tool_name")
    if tool_call_log:
        tool_call_log[-1]["status"] = "completed"
    console.print(f"  [dim]✓ {tool_name} completed[/]")
    return {}


async def run_conversation(
    scenario: str,
    customer_message: str,
) -> dict:
    """Run a single customer service conversation and return stats."""
    console.print(Rule(f"[bold]{scenario}"))
    console.print(f"[bold yellow]Customer:[/] {customer_message}\n")

    mcp_server = create_sdk_mcp_server(
        "full-cs-tools",
        tools=[
            lookup_order_tool,
            search_faq_tool,
            create_ticket_tool,
            escalate_to_human_tool,
        ],
    )

    options = ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        model="claude-sonnet-4-6",
        max_turns=10,
        mcp_servers={"tools": mcp_server},
        hooks={
            "PreToolUse": [HookMatcher(matcher=".*", hooks=[pre_tool_hook])],
            "PostToolUse": [HookMatcher(matcher=".*", hooks=[post_tool_hook])],
        },
    )

    final_response = ""
    session_id = None
    total_input_tokens = 0
    total_output_tokens = 0

    async with ClaudeSDKClient(options=options) as client:
        await client.query(customer_message)

        async for message in client.receive_response():
            # Capture session ID from the init event
            if isinstance(message, SystemMessage) and message.subtype == "init":
                session_id = message.data.get("session_id")

            elif isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        final_response += block.text
                # Track token usage per turn
                if message.usage:
                    total_input_tokens += message.usage.get("input_tokens", 0)
                    total_output_tokens += message.usage.get("output_tokens", 0)

            elif isinstance(message, ResultMessage):
                if message.result:
                    final_response = message.result

            elif isinstance(message, RateLimitEvent):
                console.print(
                    f"[yellow]⚠ Rate limit: {message.rate_limit_info.status}[/]"
                )

    console.print(
        Panel(final_response.strip(), title="[bold green]Alex", border_style="green")
    )

    return {
        "scenario": scenario,
        "session_id": (session_id or "")[:12] + "..." if session_id else "N/A",
        "tools_called": len(tool_call_log),
        "input_tokens": total_input_tokens,
        "output_tokens": total_output_tokens,
    }


async def main() -> None:
    console.rule("[bold blue]Example 06 — Full Customer Service Workflow")
    console.print("[dim]All features: tools, multi-language, escalation, hooks, usage tracking[/]\n")

    scenarios = [
        (
            "Order tracking (English)",
            "Hi, can you tell me the status of my order ORD-1002 and when it'll arrive?",
        ),
        (
            "Return request (Spanish)",
            "Hola, compré un altavoz bluetooth hace 2 semanas y está defectuoso. "
            "¿Cómo puedo devolverlo?",
        ),
        (
            "Frustrated customer → escalation (French)",
            "C'est incroyable! Mon commande ORD-1004 a été annulée sans raison et je "
            "n'ai toujours pas été remboursé. Je veux parler à un responsable maintenant!",
        ),
        (
            "Complex issue → ticket creation",
            "I received order ORD-1001 but I was charged twice. My card statement shows "
            "two charges of $105.97. I need this resolved urgently. "
            "My email is alice@example.com",
        ),
    ]

    stats_list: list[dict] = []
    tool_call_log.clear()

    for scenario, message in scenarios:
        stats = await run_conversation(scenario, message)
        stats_list.append(stats)
        tool_call_log.clear()
        console.print()

    # ── Summary table ─────────────────────────────────────────────────────────
    console.rule("[bold white]Session Summary")
    table = Table(show_lines=True)
    table.add_column("Scenario", style="bold")
    table.add_column("Session ID", style="dim")
    table.add_column("Tools Called", justify="center")
    table.add_column("Input Tokens", justify="right")
    table.add_column("Output Tokens", justify="right")

    for s in stats_list:
        table.add_row(
            s["scenario"],
            s["session_id"],
            str(s["tools_called"]),
            str(s["input_tokens"]),
            str(s["output_tokens"]),
        )

    console.print(table)
    console.print(
        "\n[dim]Tip: Use claude-haiku-4-5 for faster, cheaper responses on simple queries.[/]"
    )


if __name__ == "__main__":
    anyio.run(main)
