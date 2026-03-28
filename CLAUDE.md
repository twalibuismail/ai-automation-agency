# CLAUDE.md — AI Automation Agency

This file provides guidance for AI assistants (Claude and others) working in this repository. Read it before making any changes.

---

## Project Overview

**ai-automation-agency** is a Python project for learning and building autonomous AI agents from scratch using Anthropic Claude. It is deliberately framework-free — no LangChain, no CrewAI, no AutoGen — so every layer of agent behaviour is visible and understandable.

The repo is structured as a **progressive learning path**: each `examples/` directory is a standalone runnable script that builds on the previous one.

---

## Tech Stack

| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.11+ | Best async support, modern type hints |
| LLM | Anthropic Claude (`claude-sonnet-4-6`) | Best tool use and instruction following |
| Validation | Pydantic v2 | Auto-generates JSON schemas for tool definitions |
| Vector store | ChromaDB (embedded) | Runs in-process, no server needed |
| Database | SQLite via `sqlite-utils` | Zero-config persistence |
| HTTP client | httpx | Async-native |
| Retry | tenacity | Explicit, readable backoff |
| Logging | structlog | Structured, machine-readable logs |
| Terminal UI | rich | Pretty agent traces for learning |

---

## Repository Structure

```
ai-automation-agency/
├── CLAUDE.md
├── README.md
├── .env.example              # Copy to .env and fill in ANTHROPIC_API_KEY
├── .gitignore
├── .pre-commit-config.yaml
├── pyproject.toml            # Single source of truth: deps + ruff + mypy + pytest
│
├── src/
│   └── agency/               # Main package — import as `from agency.X import Y`
│       ├── config.py         # Pydantic Settings — validates env vars at startup
│       ├── models.py         # Model name constants
│       ├── agents/
│       │   ├── base.py       # BaseAgent: the ReAct loop
│       │   └── types.py      # AgentResult, AgentError
│       ├── tools/
│       │   ├── definition.py # ToolDefinition dataclass
│       │   ├── registry.py   # ToolRegistry: register + dispatch tools
│       │   └── builtins/     # calculator, web_search, read_file
│       ├── memory/
│       │   ├── short_term.py # ConversationHistory (in-memory)
│       │   └── long_term.py  # VectorMemory (ChromaDB)
│       ├── connectors/
│       │   └── llm.py        # LLMClient wrapping AsyncAnthropic
│       └── workflows/
│           └── pipeline.py   # Pipeline: sequential + parallel agent execution
│
├── examples/
│   ├── 01_hello_agent/       # Single LLM call, no tools
│   ├── 02_tool_use/          # Agent with tools (calculator)
│   ├── 03_react_loop/        # Full ReAct loop with multiple tool calls
│   ├── 04_memory/            # Conversation history + ChromaDB RAG
│   ├── 05_multi_agent/       # Supervisor delegates to worker agents
│   └── 06_real_workflow/     # End-to-end: research assistant
│
├── tests/
│   ├── conftest.py           # Shared fixtures (mock LLM, temp DB)
│   ├── unit/                 # No API key needed
│   └── integration/          # Requires ANTHROPIC_API_KEY
│
└── data/                     # Runtime data — gitignored
    ├── agency.db             # SQLite database
    └── chroma/               # ChromaDB vector index
```

---

## Setup

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 2. Install the package and dev dependencies
pip install -e ".[dev]"

# 3. Copy environment config and add your API key
cp .env.example .env
# Edit .env → set ANTHROPIC_API_KEY=sk-ant-...

# 4. Install pre-commit hooks
pre-commit install

# 5. Verify setup
python -c "from agency.config import settings; print('Model:', settings.model)"
```

---

## Running Examples

Each example is self-contained — just run it directly:

```bash
python examples/01_hello_agent/run.py
python examples/02_tool_use/run.py
python examples/03_react_loop/run.py
python examples/04_memory/run.py
python examples/05_multi_agent/run.py
python examples/06_real_workflow/run.py
```

---

## Development Commands

```bash
# Tests (unit — no API key needed)
pytest tests/unit/

# Tests (integration — needs ANTHROPIC_API_KEY in .env)
pytest tests/integration/

# All tests with coverage
pytest

# Lint
ruff check .

# Format
ruff format .

# Type check
mypy src/

# Lint + format + type check in one go
ruff check . && ruff format . && mypy src/
```

---

## Branching and Commit Conventions

| Branch pattern | Purpose |
|---|---|
| `main` | Production-ready; protected |
| `develop` | Integration branch |
| `feature/<slug>` | New features |
| `fix/<slug>` | Bug fixes |
| `claude/<slug>` | AI-assistant branches |

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat(agents): add retry on rate limit errors
fix(memory): handle empty ChromaDB query results
docs(claude): update CLAUDE.md with setup instructions
```

---

## Code Conventions

### Python Style
- Python 3.11+ syntax — use `X | Y` unions, `match` statements, `asyncio.TaskGroup`
- All public functions and classes must have type annotations
- `strict = true` in mypy — no implicit `Any`
- Line length: 100 characters (configured in `pyproject.toml`)
- `ruff` handles both linting and formatting — do not use black or flake8

### Package Design
- All agents extend `BaseAgent` — never call `AsyncAnthropic` directly in business logic
- Tool definitions live in `src/agency/tools/` — one file per tool
- Model names come from `agency.models` constants — never hardcode strings
- Environment config comes from `agency.config.settings` — never call `os.getenv` directly

### Async
- All I/O-bound operations are `async` — LLM calls, DB queries, HTTP requests
- Use `asyncio.TaskGroup` for parallel agent execution (Python 3.11+)
- Entry points use `asyncio.run(main())`

### Error Handling
- Use typed exception classes: `AgentError`, `ToolError`
- Never swallow exceptions silently
- Wrap all external API calls with `tenacity` retry decorators

### Testing
- Unit tests mock the LLM using `respx` — no real API calls
- Integration tests are in `tests/integration/` and require `ANTHROPIC_API_KEY`
- Use `pytest-asyncio` with `asyncio_mode = "auto"` (already configured)

---

## Key Patterns

### ReAct Loop (core of BaseAgent)

```
user message
     │
     ▼
 LLM call ──► stop_reason == "end_turn"? ──► return final text
     ▲                 │ no
     │                 ▼
     │         execute tool calls
     │                 │
     └─── append tool_results to messages
```

### Tool Definition Pattern

```python
from pydantic import BaseModel, Field
from agency.tools.definition import ToolDefinition

class CalculatorInput(BaseModel):
    expression: str = Field(description="A valid Python math expression, e.g. '2 + 2 * 10'")

async def calculate(inp: CalculatorInput) -> str:
    return str(eval(inp.expression))  # noqa: S307 (safe in controlled context)

calculator_tool = ToolDefinition(
    name="calculator",
    description="Evaluate a mathematical expression and return the result.",
    input_model=CalculatorInput,
    handler=calculate,
)
```

---

## What AI Assistants Should and Should Not Do

### Do
- Follow all conventions in this file
- Read existing code before modifying it
- Add tests for new agents, tools, and connectors
- Update `.env.example` when adding new required environment variables
- Commit on the designated `claude/<slug>` branch and push when done

### Do Not
- Commit `.env` files or real API keys
- Use `Any` in type annotations without a comment explaining why
- Call `AsyncAnthropic` directly outside of `LLMClient`
- Push directly to `main`
- Add dependencies that duplicate existing ones
- Add speculative features not requested by the user

---

*Last updated: 2026-03-28*
