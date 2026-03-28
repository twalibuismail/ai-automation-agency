# Customer Service Agent — Anthropic Agent SDK

An e-commerce customer service agent built with the **Anthropic Agent SDK** (`claude-agent-sdk`).

Built on top of the from-scratch foundations in `examples/` — same concepts, much less boilerplate.

---

## Features

| Feature | How it's built |
|---|---|
| Order / tracking lookup | Custom `@tool` + `create_sdk_mcp_server` |
| FAQ / knowledge base (RAG) | Keyword search over `data/faq.json` |
| Escalation to human | Escalation tool + audit hook |
| Multi-language support | System prompt instruction — no translation API needed |

---

## Quick Start

```bash
# From the repo root
pip install -e ".[dev]"
cp .env.example .env
# Edit .env → set ANTHROPIC_API_KEY=sk-ant-...

# Run examples in order
python customer_service/examples/01_basic_query.py
python customer_service/examples/02_order_lookup.py
python customer_service/examples/03_faq_knowledge_base.py
python customer_service/examples/04_multi_language.py
python customer_service/examples/05_escalation.py
python customer_service/examples/06_full_workflow.py

# Or run the interactive REPL
python -c "import anyio; from customer_service.agent import interactive_session; anyio.run(interactive_session)"
```

---

## Learning Path

| Example | Concept | Key SDK API |
|---|---|---|
| `01_basic_query.py` | Simplest Agent SDK call | `query()` + `ResultMessage` |
| `02_order_lookup.py` | Custom tools | `@tool` + `create_sdk_mcp_server` + `ClaudeSDKClient` |
| `03_faq_knowledge_base.py` | Grounded responses (RAG) | Tool chaining, `search_faq` tool |
| `04_multi_language.py` | Language detection | System prompt engineering |
| `05_escalation.py` | Escalation + hooks | `HookMatcher` + `PostToolUse` |
| `06_full_workflow.py` | Full production agent | Usage tracking, `SystemMessage`, `RateLimitEvent` |

---

## Project Structure

```
customer_service/
├── README.md
├── data/
│   ├── faq.json           # FAQ knowledge base (12 entries, 6 categories)
│   ├── orders.json        # Mock order database (5 sample orders)
│   └── tickets.json       # Support tickets (written at runtime)
├── src/
│   └── customer_service/
│       ├── agent.py       # Main agent: system prompt + all tools + ClaudeSDKClient
│       └── tools/
│           ├── orders.py     # @tool: lookup_order
│           ├── faq.py        # @tool: search_faq
│           ├── tickets.py    # @tool: create_support_ticket
│           └── escalation.py # @tool: escalate_to_human
└── examples/
    ├── 01_basic_query.py
    ├── 02_order_lookup.py
    ├── 03_faq_knowledge_base.py
    ├── 04_multi_language.py
    ├── 05_escalation.py
    └── 06_full_workflow.py
```

---

## Key Agent SDK Concepts

### `query()` vs `ClaudeSDKClient`

```python
# query() → simple, built-in tools only (Read, Write, Bash, WebSearch, ...)
async for msg in query(prompt="...", options=ClaudeAgentOptions(...)):
    ...

# ClaudeSDKClient → required when you have CUSTOM tools
mcp = create_sdk_mcp_server("my-tools", tools=[my_tool])
async with ClaudeSDKClient(options=ClaudeAgentOptions(mcp_servers={"s": mcp})) as client:
    await client.query("...")
    async for msg in client.receive_response(): ...
```

### Custom Tools

```python
from claude_agent_sdk import tool

@tool("tool_name", "Description Claude sees", {"param": str})
async def my_tool(args: dict) -> dict:
    return {"content": [{"type": "text", "text": "result"}]}
```

### Hooks for observability

```python
async def my_hook(input_data, tool_use_id, context):
    print(f"Tool called: {input_data['tool_name']}")
    return {}

options = ClaudeAgentOptions(
    hooks={"PostToolUse": [HookMatcher(matcher=".*", hooks=[my_hook])]}
)
```

---

## Model Choice

| Model | Use case | Cost |
|---|---|---|
| `claude-opus-4-6` | Complex, ambiguous issues | Higher |
| `claude-sonnet-4-6` | Default for most queries | Medium (recommended) |
| `claude-haiku-4-5` | Simple FAQ lookups, high volume | Lower |
