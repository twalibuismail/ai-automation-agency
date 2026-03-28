# CLAUDE.md — AI Automation Agency

This file provides guidance for AI assistants (Claude and others) working in this repository. Read it before making any changes.

---

## Project Overview

**ai-automation-agency** is a framework for building, orchestrating, and deploying autonomous AI agents. It provides:

- Reusable agent primitives (LLM calls, tool use, memory, planning)
- An orchestration layer for multi-agent workflows
- Connectors to external services (APIs, databases, messaging platforms)
- Deployment infrastructure for running agents as services

---

## Repository Structure

```
ai-automation-agency/
├── CLAUDE.md                  # This file
├── README.md                  # Human-facing project overview
├── .env.example               # Required environment variables (never commit .env)
├── .gitignore
│
├── src/                       # Application source code
│   ├── agents/                # Individual agent definitions
│   │   ├── base.ts            # BaseAgent class all agents extend
│   │   └── ...
│   ├── tools/                 # Tool definitions callable by agents
│   ├── workflows/             # Multi-agent workflow orchestration
│   ├── connectors/            # External service integrations
│   ├── memory/                # Short-term and long-term memory backends
│   └── index.ts               # Main entrypoint
│
├── tests/                     # Test suite (mirrors src/ structure)
│   ├── agents/
│   ├── tools/
│   └── workflows/
│
├── scripts/                   # One-off utility and migration scripts
├── docs/                      # Architecture documentation and ADRs
├── docker/                    # Dockerfiles and compose files
└── .github/
    └── workflows/             # CI/CD pipelines
```

---

## Development Workflow

### Setup

```bash
# Install dependencies
npm install          # or: pnpm install / yarn install

# Copy environment config
cp .env.example .env
# Fill in required API keys and secrets in .env

# Run in development mode
npm run dev
```

### Running Tests

```bash
npm test             # Run full test suite
npm run test:watch   # Watch mode during development
npm run test:unit    # Unit tests only
npm run test:e2e     # End-to-end tests (requires live API keys)
```

### Linting and Formatting

```bash
npm run lint         # Check for lint errors
npm run lint:fix     # Auto-fix lint errors
npm run format       # Format with Prettier
```

### Building

```bash
npm run build        # Compile TypeScript to dist/
npm run typecheck    # Type-check without emitting
```

---

## Branching and Commit Conventions

### Branches

| Pattern | Purpose |
|---|---|
| `main` | Production-ready code; protected, requires PR |
| `develop` | Integration branch for features |
| `feature/<slug>` | New feature development |
| `fix/<slug>` | Bug fixes |
| `chore/<slug>` | Non-code changes (deps, config, docs) |
| `claude/<slug>` | AI-assistant-generated branches |

### Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <short description>

[optional body]

[optional footer]
```

Types: `feat`, `fix`, `docs`, `chore`, `refactor`, `test`, `perf`, `ci`

Examples:
```
feat(agents): add retry logic with exponential backoff
fix(connectors): handle rate limit errors from OpenAI
docs(claude): update CLAUDE.md with workflow conventions
```

---

## Code Conventions

### Language and Runtime

- **Primary language**: TypeScript (strict mode enabled)
- **Runtime**: Node.js 20+
- **Package manager**: npm (lock file committed)

### TypeScript Rules

- `strict: true` is always enabled — no `any` without explicit justification
- Prefer `interface` over `type` for object shapes
- Prefer named exports over default exports
- Use `zod` for runtime validation of external data (API responses, env vars)

### Agent Design Patterns

- All agents **must** extend `BaseAgent` — never instantiate LLM clients directly in business logic
- Tool definitions live in `src/tools/` — one file per tool, exported as a `ToolDefinition` object
- Agent state is immutable per invocation; side effects go through explicit connectors
- Avoid hardcoding model names — reference them from a central `models.ts` config file

### Error Handling

- Wrap all external I/O (API calls, DB queries, file ops) in try/catch
- Use typed error classes (`AgentError`, `ToolError`, `ConnectorError`) rather than raw `Error`
- Never swallow errors silently — log and rethrow or return a typed `Result<T, E>`

### Environment Variables

- All required env vars must be documented in `.env.example` with a comment
- Validate env vars at startup using `zod` — fail fast if required vars are missing
- Never commit `.env` or any file containing real secrets

### Testing

- Unit tests use **Vitest** (or Jest if already configured)
- Mock all external API calls — tests must not require live credentials
- Test files sit next to source files as `*.test.ts` **or** in a mirrored `tests/` directory
- Minimum coverage target: **80%** for `src/agents/` and `src/tools/`

---

## Key Architectural Decisions

### LLM Provider Abstraction

All LLM calls go through a provider-agnostic `LLMClient` interface. Concrete implementations live in `src/connectors/llm/`. This allows swapping providers (Anthropic, OpenAI, etc.) without touching agent logic.

### Tool Calling

Tools are defined as `ToolDefinition` objects with a JSON Schema input spec and a typed async handler. The orchestrator handles the tool call loop automatically — individual agents do not manage `tool_use` / `tool_result` message threading themselves.

### Memory

- **Short-term**: Conversation history stored in-memory per agent invocation
- **Long-term**: Vector store backed memory (configurable backend: Pinecone, pgvector, in-memory)
- Agents access memory through the `MemoryManager` abstraction, never directly

### Workflow Orchestration

Multi-agent workflows are defined as directed acyclic graphs (DAGs) in `src/workflows/`. Each node is an agent invocation; edges define data flow. The orchestrator handles sequencing, parallelism, and error propagation.

---

## What AI Assistants Should and Should Not Do

### Do

- Follow all conventions in this file when generating or modifying code
- Read existing code before modifying — understand context first
- Keep changes minimal and focused on the stated task
- Add tests for any new agent, tool, or connector you create
- Update `.env.example` when adding new required environment variables
- Commit on the designated `claude/<slug>` branch and push when done

### Do Not

- Commit `.env` files or any real API keys or secrets
- Use `any` in TypeScript without a comment explaining why
- Introduce new dependencies without checking if an existing one covers the need
- Push directly to `main` — always use a branch and PR
- Delete or overwrite files without understanding their purpose
- Add speculative features, extra configurability, or "nice to have" abstractions not requested

---

## CI/CD

GitHub Actions workflows run on every pull request to `main` and `develop`:

| Workflow | Trigger | What it does |
|---|---|---|
| `ci.yml` | PR, push to main/develop | Lint, typecheck, unit tests |
| `e2e.yml` | PR to main | End-to-end agent tests (needs secrets) |
| `release.yml` | Push to main | Build, tag, publish Docker image |

All checks must pass before a PR can be merged.

---

## Getting Help

- Architecture questions → check `docs/` for ADRs
- Dependency decisions → check `docs/dependencies.md`
- Environment setup issues → check `.env.example` comments
- To report a bug or request a feature → open a GitHub Issue

---

*Last updated: 2026-03-28*
