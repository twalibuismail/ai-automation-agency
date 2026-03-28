"""Order lookup tool.

Loads orders from the mock JSON database and returns structured order info.
In a real system this would query your orders database or e-commerce API.

Agent SDK pattern:
    @tool(name, description, schema_dict) → async def handler(args) → dict
"""

import json
from pathlib import Path

from claude_agent_sdk import tool

# Path to mock data — resolved relative to this file
_DATA_PATH = Path(__file__).parent.parent.parent.parent / "data" / "orders.json"


def _load_orders() -> dict:
    with open(_DATA_PATH) as f:
        return json.load(f)


@tool(
    "lookup_order",
    "Look up the status and details of a customer order by order ID. "
    "Use this when a customer asks about their order, shipping, tracking, or delivery.",
    {
        "order_id": str,
    },
)
async def lookup_order_tool(args: dict) -> dict:
    """Return order details for the given order ID."""
    order_id = args.get("order_id", "").strip().upper()

    data = _load_orders()
    orders = {o["order_id"]: o for o in data["orders"]}

    if order_id not in orders:
        return {
            "content": [{
                "type": "text",
                "text": (
                    f"No order found with ID '{order_id}'. "
                    "Please double-check the order number (format: ORD-XXXX)."
                ),
            }]
        }

    order = orders[order_id]

    # Format a human-readable summary
    items_text = "\n".join(
        f"  - {item['name']} × {item['qty']} (${item['price']:.2f})"
        for item in order["items"]
    )

    status_map = {
        "processing": "⏳ Processing — your order is being prepared",
        "in_transit": f"🚚 In Transit — tracking: {order.get('tracking', 'N/A')}, estimated delivery: {order.get('estimated_delivery', 'TBD')}",
        "delivered": f"✅ Delivered on {order.get('delivered_at', 'N/A')} — tracking: {order.get('tracking', 'N/A')}",
        "cancelled": f"❌ Cancelled on {order.get('cancelled_at', 'N/A')} — refund: {order.get('refund_status', 'pending')} (${order.get('refund_amount', 0):.2f})",
        "return_requested": f"↩️  Return Requested — reason: {order.get('return_reason', 'N/A')}, return status: {order.get('return_status', 'pending')}",
    }

    summary = f"""Order {order['order_id']}
Customer: {order['customer_name']} ({order['customer_email']})
Placed: {order['placed_at']}
Status: {status_map.get(order['status'], order['status'])}

Items:
{items_text}

Total: ${order['total']:.2f}"""

    return {"content": [{"type": "text", "text": summary}]}
