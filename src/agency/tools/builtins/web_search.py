"""Web search tool — search the web using DuckDuckGo's instant answer API.

Uses DuckDuckGo's free, no-auth-required API. Returns the abstract text
(a short summary) and a URL. This is a lightweight learning tool — for
production use consider the Brave Search API or Serper.

No API key required.
"""

import httpx
from pydantic import BaseModel, Field

from agency.tools.definition import ToolDefinition


class WebSearchInput(BaseModel):
    query: str = Field(description="The search query to look up on the web.")
    max_results: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum number of results to return (1–10).",
    )


async def _web_search(inp: WebSearchInput) -> str:
    url = "https://api.duckduckgo.com/"
    params = {
        "q": inp.query,
        "format": "json",
        "no_html": "1",
        "skip_disambig": "1",
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPError as exc:
        return f"Search failed: {exc}"

    results: list[str] = []

    # Abstract (direct answer)
    if data.get("AbstractText"):
        results.append(f"Summary: {data['AbstractText']}\nSource: {data.get('AbstractURL', '')}")

    # Related topics
    for topic in data.get("RelatedTopics", [])[: inp.max_results]:
        if isinstance(topic, dict) and topic.get("Text"):
            results.append(f"- {topic['Text']}\n  URL: {topic.get('FirstURL', '')}")

    if not results:
        return f"No results found for: {inp.query}"

    return "\n\n".join(results[: inp.max_results])


web_search_tool = ToolDefinition(
    name="web_search",
    description=(
        "Search the web for information about a topic. "
        "Returns a summary and relevant links. "
        "Use this when you need current information or facts you're unsure about."
    ),
    input_model=WebSearchInput,
    handler=_web_search,
)
