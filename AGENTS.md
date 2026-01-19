# AGENTS.md

> Cross-tool context file for AI coding agents (Gemini, Copilot, Cursor, Claude, etc.)

## Project Overview

**Digital Resilience Group (DRG)** is a nonprofit platform that uses AI and developmental psychology to combat extremism and polarization. The system analyzes social media posts to identify psychological vulnerabilities and generates tailored, stage-appropriate interventions.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              DRG ARCHITECTURE                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌──────────┐     ┌──────────┐     ┌───────────┐     ┌───────────────┐    │
│   │ frontend │────▶│ backend  │◀───▶│  engine   │────▶│ dashboard     │    │
│   │ (Next.js)│     │(Express) │     │(LangGraph)│     │ (Streamlit)   │    │
│   └──────────┘     └────┬─────┘     └─────┬─────┘     └───────────────┘    │
│                         │                 │                                 │
│                         ▼                 ▼                                 │
│                    ┌─────────────────────────────────────┐                 │
│                    │         Shared Data Layer           │                 │
│                    │  ┌──────────┐     ┌───────────┐    │                 │
│                    │  │ Postgres │     │   Redis   │    │                 │
│                    │  │(Telemetry)│     │(Checkpts) │    │                 │
│                    │  └──────────┘     └───────────┘    │                 │
│                    └─────────────────────────────────────┘                 │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Services

### 🔧 engine/ (Python 3.13+ / LangGraph)
**Purpose**: Core AI agent that processes input text through psychological analysis phases.

| File/Directory | Description |
|----------------|-------------|
| `main.py` | Entry point. Builds graph, runs workflow, handles persist on completion/failure |
| `src/graph/builder.py` | Constructs LangGraph with supervisors and Planner-Executor-Aggregator loop |
| `src/graph/state.py` | Pydantic models: `MainState`, `CrpState`, `PdmpState`, `RgpState` |
| `src/core/assembly.py` | **Prompt assembly** - 3-layer message structure for caching |
| `src/core/node_registry.py` | **Central registry** - Maps 9 experts to schemas, tools, required_fields |
| `src/llms/llm_manager.py` | **Thread-safe singleton** - Caches LLM clients by model+temperature |
| `src/storage/ingestor.py` | Persists run data to backend via HTTP POST after completion |
| `src/prompts/` | Markdown templates, few-shot examples, behavior snippets |

#### Three Processing Phases
```
CRP (Contextual Research & Synthesis)
  └── crp_researcher → crp_synthesizer → crp_critiquer

PDMP (Psychological Development Mapping)  
  └── pdmp_classifier → pdmp_nudger → pdmp_critiquer

RGP (Response Generation & Polish)
  └── rgp_generator → rgp_finalizer → rgp_critiquer
```

#### Key Patterns
- **LLMManager Singleton**: Call `LLMManager().get_client(model, temperature)` - never instantiate LLMs directly
- **Prompt Caching**: System messages are layered (Global → Static Context → Node Instructions) for cache hits
- **Dependency Injection**: All nodes receive `AgentDependencies` for testability

---

### 🖥️ backend/ (Node.js / Express / Prisma)
**Purpose**: API server for telemetry persistence and contact forms.

| File/Directory | Description |
|----------------|-------------|
| `src/index.ts` | Express app with `/api/telemetry/run` and `/api/contact` routes |
| `src/modules/telemetry/` | Handles incoming telemetry from engine |
| `src/generated/prisma/` | Auto-generated Prisma client (do not edit) |
| `prisma/schema.prisma` | Database schema definition (introspected from Alembic) |

#### Database Models
- `agent_runs` - Run metadata (status, tokens, timestamps)
- `llm_traces` - Individual LLM call traces
- `state_snapshots` - Graph state at each step

#### Key Notes
- Prisma **introspects** from existing Postgres schema (owned by Alembic)
- Run `npx prisma db pull` to sync schema changes
- Run `npx prisma generate` after schema changes

---

### 🌐 frontend/ (Next.js / TypeScript / Tailwind)
**Purpose**: Public-facing website with contact form.

| File/Directory | Description |
|----------------|-------------|
| `app/page.tsx` | Landing page |
| `app/login/` | Login page (future auth) |
| `components/` | Reusable UI components |

---

### 📊 dashboard/ (Streamlit / Python)
**Purpose**: Internal "Flight Recorder" UI for inspecting agent runs.

| File | Description |
|------|-------------|
| `app.py` | Single-file Streamlit app for run visualization |

Features:
- Run selector with status indicators
- Token usage metrics and cost estimates
- Trace timeline with expandable LLM interactions
- State snapshot viewer

---

### 🗄️ db/ (Alembic / SQLAlchemy)
**Purpose**: Centralized database migrations (source of truth for schema).

| File/Directory | Description |
|----------------|-------------|
| `env.py` | Alembic migration environment config |
| `versions/` | Migration files |
| `alembic.ini` | Alembic configuration |

#### Migration Workflow
```bash
# Create new migration (run from project root)
docker compose exec engine alembic -c /app/../db/alembic.ini revision --autogenerate -m "description"

# Apply migrations
docker compose exec engine alembic -c /app/../db/alembic.ini upgrade head
```

---

## Development

### Running Locally
```bash
# Start all services
docker compose -f docker-compose.dev.yml up --build

# Services available at:
# - Frontend:  http://localhost:3000
# - Backend:   http://localhost:5001
# - Dashboard: http://localhost:8501
# - Redis UI:  http://localhost:8001
# - Postgres:  localhost:5432
```

### Debugging
- **Backend**: Attach VS Code debugger to port `9229`
- **Engine**: Attach Python debugger to port `5678` (uses debugpy)
- See `.vscode/launch.json` for compound debug configuration

### Environment Variables
| Service | File | Key Variables |
|---------|------|---------------|
| engine | `engine/.env` | `GOOGLE_API_KEY`, `OPENAI_API_KEY`, `TAVILY_API_KEY` |
| backend | `backend/.env` | `DATABASE_URL` |

---

## Conventions

### Naming
- **Experts**: Verb-like names (`crp_researcher`, `pdmp_nudger`)
- **State fields**: Noun-like names (`crp_research`, `pdmp_nudge`)
- **Python**: `snake_case` for functions/variables
- **TypeScript**: `camelCase` for functions/variables, `PascalCase` for types

### Error Handling
- Engine uses `try/except/finally` pattern in `main.py`
- Persist data in `finally` block regardless of success/failure
- Log errors with `utils/logger.py`

### Testing
```bash
# Engine tests
docker compose exec engine pytest tests/ -v

# Backend (no tests currently)
```

---

## Important Gotchas

> [!WARNING]
> **Prisma is read-only** - Schema changes must be made via Alembic migrations, then `prisma db pull`

> [!CAUTION]  
> **Never instantiate LLMs directly** - Always use `LLMManager().get_client()` to leverage caching

> [!IMPORTANT]
> **Prompt structure matters for caching** - Keep System Messages stable, put dynamic content in HumanMessage

> [!NOTE]
> **Redis checkpointing** - If engine crashes, it can resume from last checkpoint using thread_id

---

## Service-Specific AGENTS.md

For complex projects, you may also want service-level context files:

```
DRG/
├── AGENTS.md              ◀── You are here (root overview)
├── engine/AGENTS.md       ◀── Engine-specific patterns (recommended)
├── backend/AGENTS.md      ◀── Backend-specific patterns (optional)
└── ...
```

The root `AGENTS.md` provides cross-cutting context. Service-level files can detail internal module relationships, testing patterns, and domain-specific conventions.

---

## Quick Reference

| Task | Command/Location |
|------|------------------|
| Add new expert | `engine/src/core/node_registry.py` + prompt files |
| Add new prompt | `engine/src/prompts/experts/{expert_name}/` |
| Modify LLM behavior | `engine/src/llms/llm_manager.py` |
| Add API endpoint | `backend/src/index.ts` + new controller |
| View run traces | Dashboard at `http://localhost:8501` |
| Debug agent | Attach to port 5678, VSCode "Engine" config |
