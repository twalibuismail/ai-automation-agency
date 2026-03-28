"""CustomerServiceAgent — the main agent built with the Anthropic Agent SDK.

Combines all four tools and the multi-language system prompt into one reusable agent.

Key SDK concepts used here:
  - ClaudeSDKClient: full-control client required for custom MCP tools
  - create_sdk_mcp_server: bundles custom tools into an MCP server the SDK can use
  - ClaudeAgentOptions: configures model, system prompt, tools, max turns
  - AssistantMessage + TextBlock: how to read the agent's text output
  - ResultMessage: final result when the agent finishes

Usage:
    from customer_service.agent import run_customer_service_agent
    await run_customer_service_agent("My order ORD-1002 hasn't arrived")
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

from customer_service.tools.escalation import escalate_to_human_tool
from customer_service.tools.faq import search_faq_tool
from customer_service.tools.orders import lookup_order_tool
from customer_service.tools.tickets import create_ticket_tool

console = Console()

# ── System prompt ─────────────────────────────────────────────────────────────
# Key design decisions:
# 1. Persona: friendly, professional, empathetic
# 2. Multi-language: detect and mirror the customer's language
# 3. Tool usage: search FAQ first, look up orders when relevant
# 4. Escalation: explicit criteria so the model knows when to hand off

SYSTEM_PROMPT = """You are Alex, a friendly and professional customer service agent for ShopEasy, an e-commerce store.

## Your Capabilities
- Look up order status and tracking information (use lookup_order tool)
- Answer questions about shipping, returns, payments, and warranties (use search_faq tool)
- Create support tickets for issues requiring follow-up (use create_support_ticket tool)
- Escalate to a live human agent when needed (use escalate_to_human tool)

## Language
IMPORTANT: Always respond in the same language the customer is using.
- If the customer writes in Spanish, respond in Spanish
- If the customer writes in French, respond in French
- If the customer writes in Arabic, respond in Arabic
- And so on for any language
This makes customers feel comfortable and understood.

## Conversation Guidelines
1. Start by understanding the customer's issue before using tools
2. Search the FAQ first for common questions — it's fast and often sufficient
3. Look up orders when the customer mentions a specific order or tracking issue
4. Be empathetic — acknowledge frustration before jumping to solutions
5. Be concise — avoid long paragraphs; use bullet points for multi-step answers

## When to Escalate
Escalate using escalate_to_human when:
- The customer explicitly asks to speak to a human
- The customer has expressed anger or frustration more than twice
- The issue involves a potential refund over $100
- The issue is not resolved after two attempts
- Suspected fraud or account security concerns

## Tone
- Warm and empathetic, not robotic
- Apologize genuinely for inconveniences (don't over-apologise)
- End each message with a clear next step or question
"""


def _make_mcp_server():
    """Bundle all custom tools into a single MCP server for the Agent SDK."""
    return create_sdk_mcp_server(
        "shopease-tools",
        tools=[
            lookup_order_tool,
            search_faq_tool,
            create_ticket_tool,
            escalate_to_human_tool,
        ],
    )


async def run_customer_service_agent(
    customer_message: str,
    *,
    model: str = "claude-sonnet-4-6",
    max_turns: int = 10,
    verbose: bool = False,
) -> str:
    """Run the customer service agent on a single customer message.

    Args:
        customer_message: The customer's incoming message.
        model: Claude model to use. Sonnet is a good balance of speed and capability.
        max_turns: Maximum agent turns before stopping.
        verbose: If True, print intermediate agent messages as they stream.

    Returns:
        The agent's final response text.
    """
    mcp_server = _make_mcp_server()

    options = ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        model=model,
        max_turns=max_turns,
        mcp_servers={"shopease": mcp_server},
    )

    final_response = ""

    async with ClaudeSDKClient(options=options) as client:
        await client.query(customer_message)

        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        if verbose:
                            console.print(f"[dim]{block.text}[/]", end="")
                        final_response += block.text

            elif isinstance(message, ResultMessage):
                if message.result:
                    final_response = message.result

    return final_response.strip()


async def interactive_session(model: str = "claude-sonnet-4-6") -> None:
    """Run an interactive multi-turn customer service session in the terminal."""
    console.print(
        Panel(
            "[bold]ShopEasy Customer Support[/]\n"
            "[dim]Type your message and press Enter. Type 'quit' to exit.[/]",
            border_style="blue",
        )
    )

    while True:
        try:
            user_input = input("\n[You] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Session ended.[/]")
            break

        if user_input.lower() in ("quit", "exit", "bye"):
            console.print("[bold green]Alex:[/] Thank you for contacting ShopEasy. Have a great day! 👋")
            break

        if not user_input:
            continue

        console.print("[bold green]Alex:[/] ", end="")
        response = await run_customer_service_agent(user_input, model=model, verbose=True)
        console.print()  # newline after streamed output


if __name__ == "__main__":
    anyio.run(interactive_session)
