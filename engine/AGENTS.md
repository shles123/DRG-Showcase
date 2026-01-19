# AGENTS.md — Engine Service

> Engine-specific context for AI coding agents. See root `/AGENTS.md` for project overview.

## Module Map

```
engine/src/
├── agents/          # Agent configurations (minimal usage)
├── core/            # ⭐ Core logic (assembly, registry, prompts)
├── graph/           # ⭐ LangGraph nodes and state
├── llms/            # LLM client management
├── prompts/         # Markdown templates and examples
├── schemas/         # Pydantic output schemas
├── storage/         # Persistence (ingestor)
├── tools/           # Agent tools (Tavily search)
└── utils/           # Logging, tracing
```

---

## Core Modules

### `core/assembly.py` — Prompt Construction
Builds the 3-layer message stack for LLM calls:

```python
messages = [
    SystemMessage(content=global_identity),      # Layer 1: Static
    SystemMessage(content=static_project_ctx),   # Layer 2: Cacheable
    HumanMessage(content=dynamic_progress),      # Layer 3: Per-call
]
```

Key functions:
- `build_node_messages(state, node_type, **kwargs)` → Full message list
- `prepare_human_message(state, node_type, **kwargs)` → Assembles HumanMessage

### `core/node_registry.py` — Expert Configuration
Central registry for all 9 experts. Each entry defines:
- `expert_name`, `phase`, `output_schema`
- `required_fields` (what state fields to include in prompt)
- `tools` (available tools like `tavily_tool`)

```python
# Usage
from core.node_registry import get_node_config, get_required_fields

config = get_node_config("crp_researcher")
fields = get_required_fields("pdmp_nudger")
```

### `core/prompt_loader.py` — Template Loading
Loads prompts from `prompts/` directory:
- `load_template(path)` → Raw template string
- `load_skill(expert, skill_name)` → Skill metadata dict
- `load_few_shot_examples(node_type, expert, skill_name)` → Examples

---

## Graph Structure

### State Classes (`graph/state.py`)
```python
MainState
├── input_text: str              # User input
├── context: Optional[str]       # Accumulated from CRP
├── psy_analysis: Optional[str]  # From PDMP
├── nudge_strategy: Optional[str]
├── cur_phase: "crp"|"pdmp"|"rgp"|"done"
├── cur_expert: Optional[ExpertName]
├── crp: CrpState               # Nested phase state
├── pdmp: PdmpState
└── rgp: RgpState
```

### Node Flow (`graph/builder.py`)
```
START → global_supervisor 
        ├── crp_supervisor ─┬→ planner → executor → aggregator ─┐
        │                   └────────────────────────────────────┘
        ├── pdmp_supervisor ─┬→ planner → executor → aggregator ─┐
        │                    └────────────────────────────────────┘
        ├── rgp_supervisor ─┬→ planner → executor → aggregator ─┐
        │                   └────────────────────────────────────┘
        └── done → END
```

---

## LLM Management

### `llms/llm_manager.py` — Singleton Pattern
```python
from llms.llm_manager import LLMManager

# Get cached client (creates if not exists)
llm = LLMManager().get_client(
    model="gemini-2.0-flash",
    temperature=0.7
)
```

Supported models (from `core/constants.py`):
- `FLASH_2_MODEL` = "gemini-2.0-flash-thinking-exp"
- `FLASH_3_MODEL` = "gemini-2.5-flash-preview-05-20"
- `PRO_MODEL` = "gemini-2.5-pro-preview-05-06"

---

## Prompts Directory

```
prompts/
├── behaviors/           # Reusable snippets
│   ├── parallel_tool_use.md
│   ├── research_constraints.md
│   └── strict_schema.md
├── experts/             # Expert-specific prompts
│   ├── crp_researcher/
│   │   ├── skills/      # Individual skill prompts
│   │   └── metadata.yaml
│   └── ...
└── templates/           # Node templates
    ├── executor.md
    ├── planner.md
    └── aggregator.md
```

### Adding a New Skill
1. Create `prompts/experts/{expert}/skills/{skill_name}.md`
2. Add metadata to `prompts/experts/{expert}/metadata.yaml`
3. Skill will auto-load via `prompt_loader.py`

---

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_llm_manager.py -v

# With coverage
pytest tests/ --cov=src --cov-report=term-missing
```

### Test Fixtures
Tests use dependency injection via `AgentDependencies`:
```python
deps = AgentDependencies(
    llm_factory=MockLLMFactory(),
    executor_service=MockExecutorService(),
    telemetry_service=MockTelemetryService()
)
app = build_graph(deps=deps)
```

---

## Common Tasks

| Task | Location |
|------|----------|
| Add new expert | `core/node_registry.py` + `prompts/experts/{name}/` |
| Add new tool | `tools/` + register in `node_registry.py` |
| Change LLM model | `core/constants.py` (defaults) or per-call |
| Add prompt variable | `core/assembly.py` + template file |
| Debug LLM calls | Check `logs/` directory for JSONL traces |
