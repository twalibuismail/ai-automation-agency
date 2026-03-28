# AI Automation Agency

Learn to build autonomous AI agents from scratch using Python and Anthropic Claude.

**No LangChain. No magic. Every layer is visible.**

---

## Quick Start

```bash
# 1. Create virtual environment
python -m venv .venv && source .venv/bin/activate

# 2. Install dependencies
pip install -e ".[dev]"

# 3. Add your API key
cp .env.example .env
# Edit .env → set ANTHROPIC_API_KEY=sk-ant-...

# 4. Run your first agent
python examples/01_hello_agent/run.py
```

---

## Learning Path

| Example | Concept | What it builds |
|---|---|---|
| `01_hello_agent` | Single LLM call | `BaseAgent` with no tools |
| `02_tool_use` | Tool calling | `ToolDefinition`, `ToolRegistry`, calculator + datetime |
| `03_react_loop` | ReAct pattern | Multi-step tool chaining with structured logs |
| `04_memory` | Memory | `ConversationHistory` + `VectorMemory` (ChromaDB RAG) |
| `05_multi_agent` | Orchestration | Sequential + parallel `Pipeline` |
| `06_real_workflow` | End-to-end | Research assistant using all layers |

---

## Tech Stack

- **Python 3.11+** with full async/await
- **Anthropic Claude** (`claude-sonnet-4-6`)
- **Pydantic v2** for typed tool schemas
- **ChromaDB** for vector memory (runs in-process)
- **SQLite** for structured persistence
- **structlog** + **rich** for observability

See [CLAUDE.md](CLAUDE.md) for full conventions and architecture details.

---

## Development

```bash
pytest tests/unit/          # Unit tests (no API key needed)
pytest tests/integration/   # Integration tests (needs ANTHROPIC_API_KEY)
ruff check . && mypy src/   # Lint + types
```
