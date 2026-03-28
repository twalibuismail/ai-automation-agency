"""FAQ search tool.

Performs keyword-based search over the FAQ knowledge base.
This is a lightweight simulation of RAG (Retrieval-Augmented Generation):
  - In production you'd use a vector store (ChromaDB, pgvector) for semantic search.
  - Here we use simple keyword matching to keep the focus on the Agent SDK.

Agent SDK pattern:
    @tool(name, description, schema_dict) → async def handler(args) → dict
"""

import json
import re
from pathlib import Path

from claude_agent_sdk import tool

_DATA_PATH = Path(__file__).parent.parent.parent.parent / "data" / "faq.json"


def _load_faqs() -> list[dict]:
    with open(_DATA_PATH) as f:
        return json.load(f)["faqs"]


def _keyword_search(query: str, faqs: list[dict], top_k: int = 3) -> list[dict]:
    """Score each FAQ by keyword overlap with the query."""
    query_words = set(re.findall(r"\w+", query.lower()))

    scored: list[tuple[float, dict]] = []
    for faq in faqs:
        faq_words = set(
            re.findall(r"\w+", (faq["question"] + " " + faq["answer"]).lower())
        )
        if not faq_words:
            continue
        overlap = len(query_words & faq_words)
        score = overlap / len(query_words | faq_words)
        scored.append((score, faq))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [faq for _, faq in scored[:top_k] if _ > 0]


@tool(
    "search_faq",
    "Search the knowledge base for answers to common customer questions about shipping, "
    "returns, payments, accounts, orders, and warranties. "
    "Use this before asking the customer for more details.",
    {
        "query": str,
        "category": str,  # optional filter: shipping|returns|payments|account|orders|warranty
    },
)
async def search_faq_tool(args: dict) -> dict:
    """Return the top matching FAQ entries for the customer's question."""
    query = args.get("query", "").strip()
    category = args.get("category", "").strip().lower() or None

    if not query:
        return {"content": [{"type": "text", "text": "Please provide a search query."}]}

    faqs = _load_faqs()

    # Optional category filter
    if category:
        faqs = [f for f in faqs if f["category"] == category]

    results = _keyword_search(query, faqs)

    if not results:
        return {
            "content": [{
                "type": "text",
                "text": f"No FAQ entries found for: '{query}'. This may need human assistance.",
            }]
        }

    formatted = "\n\n".join(
        f"[{r['category'].upper()}] {r['question']}\n→ {r['answer']}"
        for r in results
    )

    return {
        "content": [{
            "type": "text",
            "text": f"Found {len(results)} relevant FAQ(s):\n\n{formatted}",
        }]
    }
