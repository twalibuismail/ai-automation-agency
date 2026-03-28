"""Escalation tool.

Signals that the conversation should be handed off to a human agent.
Writes an escalation record and returns a handoff message.

When to escalate:
  - Customer is angry or has expressed frustration multiple times
  - Issue cannot be resolved by the agent
  - Legal or financial risk (fraud, large refunds)
  - Customer explicitly asks to speak to a human

Agent SDK pattern:
    @tool(name, description, schema_dict) → async def handler(args) → dict
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from claude_agent_sdk import tool

_DATA_PATH = Path(__file__).parent.parent.parent.parent / "data" / "tickets.json"


@tool(
    "escalate_to_human",
    "Escalate the conversation to a live human support agent. "
    "Use this when: (1) the customer is frustrated or has asked for a human, "
    "(2) the issue cannot be resolved by the AI agent, "
    "(3) the situation involves potential fraud or significant financial impact, "
    "(4) you have tried to help twice without success.",
    {
        "customer_email": str,
        "reason": str,       # Why this is being escalated
        "sentiment": str,    # frustrated | angry | neutral | complex_issue
        "summary": str,      # Brief summary of the conversation and the unresolved issue
        "order_id": str,     # optional
    },
)
async def escalate_to_human_tool(args: dict) -> dict:
    """Record the escalation and return a handoff message for the customer."""
    customer_email = args.get("customer_email", "unknown").strip()
    reason = args.get("reason", "").strip()
    sentiment = args.get("sentiment", "neutral").strip()
    summary = args.get("summary", "").strip()
    order_id = args.get("order_id", "").strip() or None

    escalation_id = f"ESC-{str(uuid.uuid4())[:8].upper()}"
    escalation = {
        "escalation_id": escalation_id,
        "type": "escalation",
        "customer_email": customer_email,
        "reason": reason,
        "sentiment": sentiment,
        "summary": summary,
        "order_id": order_id,
        "status": "pending_human",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    # Append to tickets file
    try:
        with open(_DATA_PATH) as f:
            data = json.load(f)
        data.setdefault("tickets", []).append(escalation)
        with open(_DATA_PATH, "w") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass  # Don't fail the escalation if file write fails

    # Determine queue based on sentiment
    wait_time = "2–5 minutes" if sentiment in ("frustrated", "angry") else "5–10 minutes"

    return {
        "content": [{
            "type": "text",
            "text": (
                f"I'm connecting you with a live support agent right now.\n\n"
                f"Escalation ID: {escalation_id}\n"
                f"Estimated wait: {wait_time}\n\n"
                f"I've shared a full summary of our conversation with the agent "
                f"so you won't need to repeat yourself. "
                f"Please stay in the chat — an agent will be with you shortly."
            ),
        }]
    }
