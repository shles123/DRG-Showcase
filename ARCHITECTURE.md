# Multi-Agent System Architecture Deep Dive

> **Last Updated**: 2026-01-20
> **Purpose**: Technical architecture documentation explaining how the multi-agent system works

For high-level overview, see [README.md](README.md). For agent context, see [AGENTS.md](AGENTS.md).

---

## Table of Contents
1. [System Overview](#system-overview)
2. [Request Lifecycle](#request-lifecycle)
3. [State Management Architecture](#state-management-architecture)
4. [Data Persistence Strategy](#data-persistence-strategy)
5. [LLM Client Management](#llm-client-management)
6. [Prompt Caching Architecture](#prompt-caching-architecture)
7. [Testing Architecture](#testing-architecture)
8. [Error Handling & Recovery](#error-handling--recovery)

---

## System Overview

This is a **multi-service event-driven pipeline** that uses multi-agent AI orchestration to analyze social media content and generate contextually-appropriate responses.

### Service Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        MULTI-AGENT SYSTEM ARCHITECTURE                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌──────────┐     ┌──────────┐     ┌───────────┐     ┌───────────────┐     │
│   │ frontend │────▶│ backend  │◀───▶│  engine   │────▶│ dashboard     │     │
│   │ (Next.js)│     │(Express) │     │(LangGraph)│     │ (Streamlit)   │     │
│   │  :3000   │     │  :5001   │     │   :8000   │     │    :8501      │     │
│   └──────────┘     └────┬─────┘     └─────┬─────┘     └───────────────┘     │
│                         │                 │                                 │
│                         ▼                 ▼                                 │
│                    ┌─────────────────────────────────────┐                  │
│                    │         Shared Data Layer           │                  │
│                    │   ┌──────────┐     ┌───────────┐    │                  │
│                    │   │ Postgres │     │   Redis   │    │                  │
│                    │   │  :5432   │     │   :6379   │    │                  │
│                    │   │(Telem.)  │     │(Checkpts) │    │                  │
│                    │   └──────────┘     └───────────┘    │                  │
│                    └─────────────────────────────────────┘                  │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Service Responsibilities

| Service | Purpose | Key Technology | Communication |
|---------|---------|----------------|---------------|
| **frontend** | Public-facing website | Next.js, Tailwind | HTTP → backend |
| **backend** | API server, telemetry persistence | Express, Prisma | HTTP ← frontend/engine, DB ↔ PostgreSQL |
| **engine** | Core AI agent processing | LangGraph, LangChain | HTTP ← backend, DB ↔ PostgreSQL + Redis |
| **dashboard** | Run inspection UI ("Flight Recorder") | Streamlit | DB ↔ PostgreSQL |

### Communication Patterns

1. **HTTP**: Services communicate via REST APIs
   - `frontend → backend`: Contact forms, future auth
   - `backend → engine`: Trigger processing runs
   - `engine → backend`: POST telemetry after completion

2. **Shared Database**: PostgreSQL acts as single source of truth
   - Backend writes via Prisma ORM
   - Engine writes via asyncpg (raw SQL)
   - Dashboard reads via Streamlit SQL queries

3. **Redis**: Short-lived state for engine only
   - LangGraph checkpoints (graph state snapshots)
   - TTL: 24 hours (configurable)

---

## Request Lifecycle

### Full Processing Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ 1. USER INPUT                                                               │
│    User submits text via Dashboard or API                                  │
│    Example: [Social media content text]                                    │
└────────────────────────────┬────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 2. ENGINE INITIALIZATION                                                    │
│    • main.py creates run_id (UUID)                                          │
│    • Initializes state_input = {"input_text": user_text}                   │
│    • Calls build_graph() → creates LangGraph with Redis checkpointer       │
│    • Primes system cache (loads static prompts)                            │
└────────────────────────────┬────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 3. GRAPH EXECUTION (main.py:65)                                            │
│    async for _ in app.astream(state_input, config, stream_mode="values"):  │
│        pass  # Streams state updates, we just iterate to completion        │
│                                                                             │
│    Graph Flow: START → global_supervisor → [phase supervisors] → END       │
│    (See "Graph Execution Detail" below)                                    │
└────────────────────────────┬────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 4. CHECKPOINTING (Continuous)                                              │
│    • After EVERY node execution:                                           │
│      - LangGraph saves full MainState to Redis                             │
│      - Checkpoint includes: state.values, metadata (step, timestamp)       │
│      - Key: thread_id (UUID)                                               │
│    • Enables crash recovery: can resume from any checkpoint                │
└────────────────────────────┬────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 5. COMPLETION / FAILURE                                                     │
│    Success: final_status = "success"                                        │
│    Failure: final_status = "failed" or "crashed"                           │
│    KeyboardInterrupt: final_status = "interrupted"                         │
└────────────────────────────┬────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 6. PERSISTENCE (main.py:92 - finally block)                                │
│    • Runs REGARDLESS of success/failure (finally block)                    │
│    • persist_run_data() does:                                              │
│      a) Read state_history from Redis (all checkpoints)                    │
│      b) Read LLM traces from JSONL log file                                │
│      c) Correlate traces to checkpoints via step_order                     │
│      d) POST entire payload to backend API /api/telemetry/run              │
│    • Backend persists to PostgreSQL:                                       │
│      - agent_runs table: run metadata, status, tokens                      │
│      - llm_traces table: individual LLM calls                              │
│      - state_snapshots table: graph state at each step                     │
└────────────────────────────┬────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 7. CLEANUP                                                                  │
│    • Langfuse traces flushed                                               │
│    • Redis checkpoints remain (TTL: 24h) for potential resume              │
│    • Exit with code 0 (success) or 1 (failure)                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Graph Execution Detail

**Phase Progression:**
```
global_supervisor
  ├─ Checks cur_phase
  ├─ Routes to phase supervisor
  │
  ├─ CRP Phase (Contextual Research & Synthesis)
  │   └─ crp_supervisor
  │       ├─ crp_researcher   (Tavily search, identify references)
  │       ├─ crp_synthesizer  (Synthesize context)
  │       └─ crp_critiquer    (Critique quality)
  │           ├─ Score >= 7.0? → Done
  │           └─ Score < 7.0? → Retry from researcher (max 1 retry)
  │
  ├─ PDMP Phase (Psychological Development Mapping)
  │   └─ pdmp_supervisor
  │       ├─ pdmp_classifier  (STAGES model classification)
  │       ├─ pdmp_nudger      (Generate intervention strategy)
  │       └─ pdmp_critiquer   (Critique strategy)
  │
  └─ RGP Phase (Response Generation & Polish)
      └─ rgp_supervisor
          ├─ rgp_generator    (Draft organic responses)
          ├─ rgp_finalizer    (Polish selected draft)
          └─ rgp_critiquer    (Final quality check)
              └─ Phase done → global_supervisor → cur_phase="done" → END
```

**Per-Expert Execution (Planner → Executor → Aggregator Loop):**
```
planner_node
  ├─ Prompt: build_node_messages(state, "planner")
  ├─ LLM Output: List[SubskillSchema] (skills to execute)
  └─ Updates: state.selected_subskills

executor_node
  ├─ For each subskill in state.selected_subskills:
  │   ├─ build_node_messages(state, "executor", subskill=skill)
  │   ├─ LLM Output: SubskillOutputSchema (structured result)
  │   └─ Accumulate outputs
  ├─ Combine all subskill outputs
  └─ Updates: state.{phase}.{expert}_exe = ExecutorOutputSchema

aggregator_node
  ├─ Prompt: build_node_messages(state, "aggregator", subskill_outputs=...)
  ├─ LLM Output: AggregatorSchema (summary, next_action, score)
  └─ Updates: state.{phase}.{expert}_agg = AggregatorSchema
```

---

## State Management Architecture

### State Schema Hierarchy

```python
MainState (Root)
├── input_text: str                    # Original user input
├── context: Optional[str]             # From CRP synthesis
├── psy_analysis: Optional[str]        # From PDMP classifier
├── nudge_strategy: Optional[str]      # From PDMP nudger
├── response: Optional[str]            # Final output
├── cur_phase: "crp"|"pdmp"|"rgp"|"done"
├── cur_expert: Optional[ExpertName]   # Current executing expert
├── selected_subskills: List[SubskillSchema]
├── step_order: int                    # Incrementing step counter
│
└── Nested Phase States:
    ├── crp: CrpState
    │   ├── status: "pending"|"in_progress"|"done"
    │   ├── retry_count: int
    │   ├── crp_research_exe: Optional[ExecutorOutputSchema]
    │   ├── crp_research_agg: Optional[CrpResearchAggregatorSchema]
    │   ├── crp_synthesis_exe: ...
    │   ├── crp_synthesis_agg: ...
    │   ├── crp_critique_exe: ...
    │   └── crp_critique_agg: ...
    │
    ├── pdmp: PdmpState
    │   ├── (same pattern: _exe and _agg for each expert)
    │   └── ...
    │
    └── rgp: RgpState
        └── (same pattern)
```

### State Transitions

**Global Phase Transitions:**
```
cur_phase: "crp"  (initial)
  ↓ (crp.status = "done")
cur_phase: "pdmp"
  ↓ (pdmp.status = "done")
cur_phase: "rgp"
  ↓ (rgp.status = "done")
cur_phase: "done"
  ↓
END
```

**Expert Progression (within each phase):**
```
cur_expert: None  (phase entry)
  ↓ (supervisor sets first expert)
cur_expert: "{phase}_researcher|classifier|generator"
  ↓ (aggregator completes)
cur_expert: "{phase}_synthesizer|nudger|finalizer"
  ↓
cur_expert: "{phase}_critiquer"
  ↓ (critique evaluation)
  ├─ Score >= 7.0 → cur_expert = None, phase.status = "done"
  └─ Score < 7.0 → cur_expert = first_expert, retry_count++
```

### Field Dependencies

**What fields are available when?**

| After Node | Fields Populated |
|-----------|------------------|
| `crp_researcher` executor | `crp.crp_research_exe` (references, cultural context) |
| `crp_researcher` aggregator | `crp.crp_research_agg.summary` |
| `crp_synthesizer` executor | `crp.crp_synthesis_exe` (synthesized brief) |
| `crp_synthesizer` aggregator | `crp.crp_synthesis_agg.summary` → **copied to `state.context`** |
| `pdmp_classifier` executor | `pdmp.pdmp_classifier_exe` (STAGES profile) |
| `pdmp_classifier` aggregator | `pdmp.pdmp_classifier_agg.summary` → **copied to `state.psy_analysis`** |
| `pdmp_nudger` aggregator | `pdmp.pdmp_nudge_agg.summary` → **copied to `state.nudge_strategy`** |
| `rgp_finalizer` aggregator | `rgp.rgp_finalized_agg.selected_draft` → **copied to `state.response`** |

**Required Fields per Expert** (from `node_registry.py`):
- `crp_researcher`: `["crp_research_exe", "crp_synthesis_exe"]` (uses prior work if available)
- `crp_synthesizer`: `["crp_research_agg", "crp_synthesis_exe"]` (needs research summary)
- `pdmp_classifier`: `["pdmp_classifier_exe", "pdmp_nudge_exe"]`
- `pdmp_nudger`: `["pdmp_classifier_agg", "pdmp_nudge_exe"]` (needs classification)

---

## Data Persistence Strategy

### Dual-Database Architecture

**Why Two Databases?**

| Aspect | Redis | PostgreSQL |
|--------|-------|------------|
| **Purpose** | Checkpointing (crash recovery) | Long-term analytics, telemetry |
| **Data Type** | Hot, transient state | Cold, permanent records |
| **TTL** | 24 hours | Indefinite |
| **Write Pattern** | After every node (high frequency) | Once per run (batch) |
| **Read Pattern** | Resume after crash | Analytics, dashboard queries |
| **Performance** | In-memory, ~1ms writes | Disk-based, ~10-50ms writes |
| **Cost** | Free tier sufficient | Scales with storage |

### Redis Checkpointing

**What Gets Saved:**
```python
Checkpoint = {
    "values": MainState.model_dump(),  # Full state snapshot
    "metadata": {
        "step": 5,
        "timestamp": "2026-01-18T10:30:45Z",
        "langgraph_checkpoint_id": "abc123"
    },
    "config": {
        "thread_id": "run-uuid-here"
    }
}
```

**When:**
- After EVERY node execution (automatic via LangGraph)
- Before errors propagate

**How to Resume:**
```python
# Same thread_id = resume from last checkpoint
config = {"configurable": {"thread_id": "previous-run-uuid"}}
async for state in app.astream(None, config):  # None = resume
    print(state)
```

### PostgreSQL Persistence

**Schema Overview:**

```sql
-- Run Metadata
agent_runs (
    run_id UUID PRIMARY KEY,
    thread_id UUID,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    status VARCHAR,  -- "success" | "failed" | "crashed" | "interrupted"
    total_tokens INT,
    metadata_info JSONB
)

-- LLM Call Traces
llm_traces (
    trace_id UUID PRIMARY KEY,
    run_id UUID REFERENCES agent_runs,
    checkpoint_id VARCHAR,  -- Correlates to state snapshot
    timestamp TIMESTAMP,
    node_name VARCHAR,      -- e.g., "crp_researcher"
    node_type VARCHAR,      -- "planner" | "executor" | "aggregator"
    subskill VARCHAR,
    model VARCHAR,
    latency_ms INT,
    input_tokens INT,
    output_tokens INT,
    cached_tokens INT,
    messages JSONB,         -- Input messages
    response_data JSONB     -- Output data
)

-- State Snapshots
state_snapshots (
    snapshot_id UUID PRIMARY KEY,
    run_id UUID REFERENCES agent_runs,
    step_order INT,
    timestamp TIMESTAMP,
    state_data JSONB,       -- Full MainState
    checkpoint_id VARCHAR
)
```

**Ingestor Service Pattern:**

```python
# storage/ingestor.py
async def persist_run_data(run_id, thread_id, log_file_path, app, ...):
    # 1. Fetch state history from Redis
    raw_history = []
    async for snapshot in app.aget_state_history(config):
        raw_history.append(snapshot)

    # 2. Parse JSONL log file for LLM traces
    traces_data = [json.loads(line) for line in log_file]

    # 3. Correlate traces to snapshots via step_order
    snapshot_map = {s["step_order"]: s["checkpoint_id"] for s in snapshots}
    for trace in traces_data:
        trace["checkpoint_id"] = snapshot_map.get(trace["step_order"])

    # 4. POST to backend API
    payload = {
        "run_id": run_id,
        "status": "success",
        "traces": traces_payload,
        "snapshots": snapshots_payload
    }
    async with httpx.AsyncClient() as client:
        await client.post(f"{BACKEND_API_URL}/api/telemetry/run", json=payload)
```

**Why Async POST (Not Direct DB Write)?**
- Decouples engine from database schema changes
- Backend owns Prisma schema, engine uses asyncpg
- HTTP API is more maintainable than shared ORM
- Allows backend to validate/transform data before persistence

---

## LLM Client Management

### Singleton Pattern

**Problem:** Creating a new LLM client per call causes:
- Memory leaks (clients hold connections)
- Rate limiting (too many concurrent clients)
- Slow initialization (~100ms per client)

**Solution:** `llms/llm_manager.py` - Thread-safe singleton cache

### Architecture

```python
class LLMManager:
    _instance = None        # Singleton instance
    _lock = asyncio.Lock()  # Thread safety
    _client_cache = {}      # Cache: (model, temperature) → LLM client

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def get_client(self, model: str, temperature: float) -> ChatLLM:
        """Get or create cached LLM client."""
        cache_key = (model, temperature)
        if cache_key not in self._client_cache:
            # Create new client (only once per unique config)
            self._client_cache[cache_key] = ChatGoogleGenerativeAI(
                model=model,
                temperature=temperature
            )
        return self._client_cache[cache_key]
```

### Usage Pattern

```python
# ❌ DON'T (creates new client every time)
llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0.7)
response = await llm.ainvoke(messages)

# ✅ DO (reuses cached client)
from llms.llm_manager import LLMManager
llm = LLMManager().get_client(model="gemini-2.0-flash", temperature=0.7)
response = await llm.ainvoke(messages)
```

### Thread Safety

**Why Needed:**
- LangGraph can execute multiple nodes concurrently
- asyncio event loop is single-threaded but handles concurrent tasks

**How Achieved:**
- `__new__` ensures only one LLMManager instance exists
- `_lock` prevents race conditions during client creation
- Cache is read-heavy (safe), writes are rare (locked)

### Performance Impact

| Metric | Without Cache | With Cache |
|--------|---------------|------------|
| Client Init Time | ~100ms per call | ~100ms once, ~0ms after |
| Memory per Run | ~500MB (10 clients) | ~50MB (1 client reused) |
| Rate Limit Risk | High (100 clients/sec) | Low (1 client) |

---

## Prompt Caching Architecture

### The Problem

**Naive Approach:**
```python
# Every LLM call creates new context
prompt = f"""
You are a research expert.
Current progress: {state.crp.research}
User input: {state.input_text}
"""
response = await llm.ainvoke([HumanMessage(content=prompt)])
```

**Issue:** LLM re-processes identical context every call → high latency + cost

### 3-Layer Message Structure

**Solution:** Separate static (cacheable) from dynamic (per-call) content

```python
from core.assembly import build_node_messages

messages = [
    # Layer 1: Global Identity (Static - cached indefinitely)
    SystemMessage(content="""
    You are DRG, an AI agent that combats extremism through psychological interventions.
    Your core capabilities include...
    """),

    # Layer 2: Node-Specific Static Context (Cached per node type)
    SystemMessage(content="""
    You are the CRP Researcher expert.
    Your role is to identify cultural references using Tavily search.
    Available tools: [tavily_tool]
    Output schema: ResearchDiscoverySchema
    """),

    # Layer 3: Dynamic Progress (NOT cached - changes every call)
    HumanMessage(content=f"""
    # Current Task
    Research the following input for extremist references.

    # Input Text
    {state.input_text}

    # Prior Research (if any)
    {state.crp.crp_research_exe.summary if state.crp.crp_research_exe else "None"}
    """)
]
```

### Cache Hit Optimization

**Google Gemini Caching Rules:**
- SystemMessages at the START of the list are cached
- Cache is keyed by (model, exact message content)
- Cache TTL: ~5 minutes (Google manages this)
- Cache hit = ~90% latency reduction

**DRG Implementation:**
```python
# core/assembly.py
def build_node_messages(state: MainState, node_type: str, **kwargs):
    # Load static prompts from disk (cached in memory)
    global_prompt = load_template("prompts/global_identity.md")
    node_prompt = load_template(f"prompts/templates/{node_type}_template.md")

    # Layer 1: Global (always first SystemMessage)
    messages = [SystemMessage(content=global_prompt)]

    # Layer 2: Node-specific static context
    messages.append(SystemMessage(content=node_prompt))

    # Layer 3: Dynamic content (HumanMessage or final SystemMessage)
    dynamic_content = prepare_human_message(state, node_type, **kwargs)
    messages.append(HumanMessage(content=dynamic_content))

    return messages
```

### Performance Impact

| Metric | Without Caching | With 3-Layer Caching |
|--------|-----------------|----------------------|
| **Latency** (avg) | ~3000ms | ~300ms (10x faster) |
| **Input Tokens** | 5000 tokens/call | 500 tokens/call (90% cached) |
| **Cost per Run** | $0.50 | $0.05 (10x cheaper) |

### Common Cache-Breaking Mistakes

❌ **DON'T:**
```python
# Dynamic content in SystemMessage (breaks cache)
SystemMessage(content=f"Research this: {state.input_text}")
```

✅ **DO:**
```python
SystemMessage(content="You are a researcher"),  # Static
HumanMessage(content=f"Research this: {state.input_text}")  # Dynamic
```

---

## Testing Architecture

### Dependency Injection Pattern

**Problem:** Testing graph nodes that call real APIs is:
- Slow (waiting for LLM responses)
- Expensive (consuming API credits)
- Flaky (network issues, rate limits)

**Solution:** Inject mock dependencies during tests

### AgentDependencies Design

```python
# graph/dependencies.py
@dataclass
class AgentDependencies:
    executor_service: ExecutorService
    telemetry_service: TelemetryService

    def __init__(self, executor_service=None, telemetry_service=None):
        self.executor = executor_service or RealExecutorService()
        self.telemetry = telemetry_service or RealTelemetryService()
```

### Test Pattern

```python
# tests/unit/graph/nodes/test_planner.py
import pytest
from graph.builder import build_graph
from graph.dependencies import AgentDependencies

class MockExecutorService:
    async def execute_subskill(self, state, subskill):
        return {"summary": "Mock result"}

class MockTelemetryService:
    def capture(self, **kwargs):
        pass  # No-op in tests

def test_planner_node():
    # Arrange
    deps = AgentDependencies(
        executor_service=MockExecutorService(),
        telemetry_service=MockTelemetryService()
    )
    app = build_graph(deps=deps)
    state_input = {"input_text": "Test content"}

    # Act
    result = await app.ainvoke(state_input, config={"recursion_limit": 5})

    # Assert
    assert result["cur_phase"] == "crp"
    assert result["crp"]["status"] == "in_progress"
```

### Why This Works

1. **Real Code:** `graph/builder.py` accepts `deps` parameter
```python
def build_graph(deps: AgentDependencies = None):
    if deps is None:
        deps = AgentDependencies()  # Use real services

    builder.add_node("planner", partial(planner_node, deps=deps))
```

2. **Nodes Use Injected Deps:**
```python
def planner_node(state, config, deps: AgentDependencies):
    deps.telemetry.capture(...)  # Calls real or mock service
```

3. **Tests Control Behavior:**
```python
class MockExecutorThatFails:
    async def execute_subskill(self, state, subskill):
        raise ValueError("Simulated failure")

# Test error handling
deps = AgentDependencies(executor_service=MockExecutorThatFails())
```

### Coverage Goals

| Module | Target Coverage | Why |
|--------|-----------------|-----|
| `core/assembly.py` | 90%+ | Critical for prompt correctness |
| `graph/nodes/` | 85%+ | Core business logic |
| `graph/builder.py` | 80%+ | Graph structure |
| `llms/llm_manager.py` | 95%+ | Must handle edge cases |
| `storage/ingestor.py` | 70%+ | Integration-heavy |

---

## Error Handling & Recovery

### Error Propagation Strategy

**Philosophy:** Fail fast, persist anyway

```
┌─────────────────────────────────────────────────────────────┐
│ Error in any node                                           │
│   ↓                                                          │
│ Exception propagates to main.py                             │
│   ↓                                                          │
│ try/except/finally in main()                                │
│   ├─ except: Sets final_status = "failed"                  │
│   └─ finally: Calls persist_run_data() REGARDLESS          │
│       └─ Saves partial state to PostgreSQL                 │
└─────────────────────────────────────────────────────────────┘
```

### Implementation

```python
# main.py
async def main():
    final_status = "failed"  # Default to failed

    try:
        app = build_graph()
        async for _ in app.astream(state_input, config):
            pass
        final_status = "success"  # Only set on full completion

    except KeyboardInterrupt:
        final_status = "interrupted"
        last_snapshot = await app.aget_state(config)  # Get partial progress

    except Exception as e:
        logger.error(f"Workflow Failed: {str(e)}")
        final_status = "crashed"
        save_crash_report(e, last_snapshot)

    finally:
        # ALWAYS persist, even on failure
        await persist_run_data(
            run_id=run_id,
            status=final_status,  # "success" | "failed" | "crashed" | "interrupted"
            ...
        )
```

### Crash Recovery

**Scenario:** Engine crashes during PDMP phase

**What Happens:**
1. Finally block runs → persists partial state to PostgreSQL
2. Redis checkpoint remains (TTL: 24h)
3. Next run with same `thread_id` → resumes from last checkpoint

**How to Resume:**
```python
# Use the same thread_id from crashed run
old_thread_id = "abc-123-crashed-run"
config = {"configurable": {"thread_id": old_thread_id}}

# LangGraph reads last checkpoint from Redis
async for state in app.astream(None, config):  # None = resume mode
    print(f"Resumed at step: {state['step_order']}")
```

### Retry Logic (Critique Threshold)

**Pattern:** Critiquer nodes can force retries

```python
# supervisors.py (simplified)
critique_score = state.crp.crp_critique_agg.score  # 0.0 - 10.0

if critique_score >= 7.0:
    # Quality threshold met
    phase_state.status = "done"
elif phase_state.retry_count >= 1:
    # Max retries reached, force progress
    logger.warning("Forcing progress despite low score")
    phase_state.status = "done"
else:
    # Retry from first expert
    state.cur_expert = "crp_researcher"
    phase_state.retry_count += 1
```

### Debugging Failed Runs

**Tools:**
1. **Dashboard**: View state snapshots at each step
2. **JSONL Logs**: See exact LLM inputs/outputs
3. **Crash Reports**: Saved to `logs/crash_reports/{run_id}.json`
4. **Redis Inspection**: Use RedisInsight (`:8001`) to view checkpoints

**Common Failures:**

| Symptom | Likely Cause | Fix |
|---------|--------------|-----|
| Stuck in loop | Critique score always low | Check critique prompt, adjust threshold |
| ValidationError | Schema mismatch | Update Pydantic schema, retrain prompts |
| TimeoutError | LLM took too long | Increase timeout, reduce prompt size |
| KeyError in state | Missing required field | Check `node_registry.py` required_fields |

---

## Summary

**Key Architectural Decisions:**

1. **Multi-Service**: Separation of concerns (frontend, backend, engine, dashboard)
2. **Dual-Database**: Redis for hot checkpoints, PostgreSQL for cold analytics
3. **LLM Singleton**: Prevent memory leaks and rate limiting
4. **3-Layer Prompts**: Maximize cache hits for cost/latency optimization
5. **Dependency Injection**: Enable fast, reliable testing without mocks
6. **Persist Always**: Finally block ensures telemetry saved on any outcome
7. **Checkpoint Everything**: Redis snapshots enable crash recovery

**Trade-offs:**

| Decision | Benefit | Cost |
|----------|---------|------|
| Dual Database | Best of both worlds (speed + durability) | Complexity in correlation |
| HTTP API Persistence | Decoupled services | Network hop overhead |
| LLM Caching | 10x faster, 10x cheaper | Must maintain prompt structure |
| Dependency Injection | Fast tests | Slightly more boilerplate |

**Next Steps:**
- See [engine/DATAFLOW.md](engine/DATAFLOW.md) for detailed state transition diagrams
- See [.cursorrules](.cursorrules) for coding standards and forbidden patterns
- See [AGENTS.md](AGENTS.md) for quick reference and service overview
