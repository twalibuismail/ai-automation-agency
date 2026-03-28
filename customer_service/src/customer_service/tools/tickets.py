"""Ticket creation tool.

Creates a support ticket and writes it to the local tickets.json file.
In production this would integrate with Zendesk, Freshdesk, or your CRM.

Agent SDK pattern:
    @tool(name, description, schema_dict) → async def handler(args) → dict
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from claude_agent_sdk import tool

_DATA_PATH = Path(__file__).parent.parent.parent.parent / "data" / "tickets.json"


def _load_tickets() -> list[dict]:
    with open(_DATA_PATH) as f:
        data = json.load(f)
        return data.get("tickets", [])


def _save_tickets(tickets: list[dict]) -> None:
    with open(_DATA_PATH, "w") as f:
        json.dump({"tickets": tickets}, f, indent=2)


@tool(
    "create_support_ticket",
    "Create a support ticket for a customer issue that requires follow-up or cannot be "
    "resolved immediately. Use this when the customer's issue needs human review, "
    "involves a refund over $50, or requires action that the agent cannot perform.",
    {
        "customer_email": str,
        "subject": str,
        "description": str,
        "priority": str,   # low | medium | high | urgent
        "order_id": str,   # optional, can be empty string
    },
)
async def create_ticket_tool(args: dict) -> dict:
    """Create a support ticket and return the ticket ID."""
    customer_email = args.get("customer_email", "").strip()
    subject = args.get("subject", "").strip()
    description = args.get("description", "").strip()
    priority = args.get("priority", "medium").strip().lower()
    order_id = args.get("order_id", "").strip() or None

    if not customer_email or not subject:
        return {
            "content": [{
                "type": "text",
                "text": "Error: customer_email and subject are required to create a ticket.",
            }]
        }

    valid_priorities = {"low", "medium", "high", "urgent"}
    if priority not in valid_priorities:
        priority = "medium"

    ticket_id = f"TKT-{str(uuid.uuid4())[:8].upper()}"
    ticket = {
        "ticket_id": ticket_id,
        "customer_email": customer_email,
        "subject": subject,
        "description": description,
        "priority": priority,
        "order_id": order_id,
        "status": "open",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "assigned_to": None,
    }

    tickets = _load_tickets()
    tickets.append(ticket)
    _save_tickets(tickets)

    return {
        "content": [{
            "type": "text",
            "text": (
                f"✅ Support ticket created successfully!\n"
                f"Ticket ID: {ticket_id}\n"
                f"Priority: {priority.upper()}\n"
                f"A support agent will contact {customer_email} within "
                f"{'2 hours' if priority in ('high', 'urgent') else '24 hours'}."
            ),
        }]
    }
