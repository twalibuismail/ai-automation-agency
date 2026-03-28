"""Example 05 — Escalation to Human Agent

Demonstrates how the agent detects frustration and escalates appropriately.
The escalation_to_human tool signals a handoff to a live agent.

What you learn:
  - How to give the model clear escalation criteria in the system prompt
  - How the agent decides WHEN to call a tool vs handle it themselves
  - How AgentSDK hooks let you observe/react to tool calls (PostToolUse)
  - What an escalation handoff message looks like from the customer's perspective
  - How to log tool calls for monitoring and auditing

Agent SDK Hook used: PostToolUse
  - Fires after every tool call completes
  - Receives the tool name, input, and output
  - Great for: logging, alerting, metrics, audit trails

Run:
    python examples/05_escalation.py
"""

import anyio
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    HookMatcher,
    ResultMessage,
    TextBlock,
    create_sdk_mcp_server,
)
from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule

from customer_service.tools.escalation import escalate_to_human_tool
from customer_service.tools.faq import search_faq_tool
from customer_service.tools.orders import lookup_order_tool
from customer_service.tools.tickets import create_ticket_tool

console = Console()

SYSTEM_PROMPT = """You are Alex, a customer service agent for ShopEasy.

## Tools Available
- lookup_order: check order status
- search_faq: search the knowledge base
- create_support_ticket: log an issue for follow-up
- escalate_to_human: hand off to a live agent

## Escalation Rules (IMPORTANT)
You MUST call escalate_to_human when:
1. The customer says they want to speak to a human or a real person
2. The customer expresses anger or frustration (words like "furious", "unacceptable", "useless", "terrible")
3. The same problem has not been resolved after 2 attempts
4. The issue involves a potential refund over $100

When escalating, always:
- Acknowledge the customer's frustration empathetically
- Tell them you're connecting them with a human agent
- Set clear expectations on wait time"""


# ── Audit hook ────────────────────────────────────────────────────────────────
# This hook fires after every tool call.
# We use it to print a real-time audit log of what the agent is doing.

async def audit_tool_call(input_data: dict, tool_use_id: str, context: dict) -> dict:
    tool_name = input_data.get("tool_name", "unknown")
    tool_input = input_data.get("tool_input", {})
    console.print(
        f"  [dim]🔧 Tool called: [cyan]{tool_name}[/] | "
        f"input keys: {list(tool_input.keys())}[/]"
    )
    return {}


async def simulate_frustrated_customer(scenario: str, customer_message: str) -> None:
    console.print(Rule(f"[bold]{scenario}"))
    console.print(f"[bold yellow]Customer:[/] {customer_message}\n")

    mcp_server = create_sdk_mcp_server(
        "cs-tools",
        tools=[lookup_order_tool, search_faq_tool, create_ticket_tool, escalate_to_human_tool],
    )

    options = ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        model="claude-sonnet-4-6",
        max_turns=8,
        mcp_servers={"tools": mcp_server},
        hooks={
            # PostToolUse fires after every tool call — great for logging/monitoring
            "PostToolUse": [
                HookMatcher(matcher=".*", hooks=[audit_tool_call])
            ],
        },
    )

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
    console.print()


async def main() -> None:
    console.rule("[bold blue]Example 05 — Escalation & Hooks")
    console.print(
        "[dim]Watch the tool audit log to see when and why the agent escalates.[/]\n"
    )

    scenarios = [
        (
            "Explicit request for human",
            "I've been waiting 3 weeks for my order ORD-1002 and I just want to speak to "
            "a real person, not a bot.",
        ),
        (
            "Frustration detected",
            "This is absolutely unacceptable! My order ORD-1003 still hasn't arrived and "
            "I'm furious. Your service is terrible.",
        ),
        (
            "Resolved without escalation (normal case)",
            "Hi, could you check what payment methods you accept?",
        ),
    ]

    for scenario, message in scenarios:
        await simulate_frustrated_customer(scenario, message)


if __name__ == "__main__":
    anyio.run(main)
