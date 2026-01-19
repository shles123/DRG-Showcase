# Engine Data Flow & State Transitions

> **Last Updated**: 2026-01-18
> **Purpose**: Detailed state transitions and graph execution flow for the DRG engine

For high-level architecture, see [../ARCHITECTURE.md](../ARCHITECTURE.md). For agent context, see [AGENTS.md](AGENTS.md).

---

## Table of Contents
1. [State Schema Reference](#state-schema-reference)
2. [Phase Transition Flow](#phase-transition-flow)
3. [Node-by-Node Execution](#node-by-node-execution)
4. [Checkpointing Behavior](#checkpointing-behavior)
5. [Error Handling Flow](#error-handling-flow)
6. [State Evolution Example](#state-evolution-example)

---

## State Schema Reference

### MainState (Root Container)

```python
class MainState(BaseModel):
    # === User Input ===
    input_text: str                           # REQUIRED: User-submitted content

    # === Cross-Phase Outputs (Extracted by supervisors) ===
    context: Optional[str] = None             # Set by CRP phase completion
    psy_analysis: Optional[str] = None        # Set by PDMP phase completion
    nudge_strategy: Optional[str] = None      # Set by PDMP phase completion
    response: Optional[str] = None            # Set by RGP phase completion

    # === Graph Control Fields ===
    cur_phase: PhaseName = "crp"              # "crp" | "pdmp" | "rgp" | "done"
    cur_expert: Optional[ExpertName] = None   # Current executing expert node
    step_order: int = 0                       # Incrementing step counter
    selected_subskills: List[SubskillSchema]  # Set by planner, used by executor

    # === Nested Phase States ===
    crp: CrpState = CrpState()
    pdmp: PdmpState = PdmpState()
    rgp: RgpState = RgpState()
```

**Field Lifecycle:**

| Field | When Set | Who Sets It | Purpose |
|-------|----------|-------------|---------|
| `input_text` | Initialization | `main.py` | Original user content |
| `context` | CRP completion | `crp_supervisor` on_complete | Synthesized cultural context |
| `psy_analysis` | PDMP completion | `pdmp_supervisor` on_complete | STAGES classification |
| `nudge_strategy` | PDMP completion | `pdmp_supervisor` on_complete | Intervention strategy |
| `response` | RGP completion | `rgp_supervisor` on_complete | Final polished response |
| `cur_phase` | Phase transitions | `global_supervisor` | Routes to phase supervisor |
| `cur_expert` | Expert transitions | Phase supervisors | Routes to planner |
| `step_order` | Every supervisor entry | Supervisors | Correlation for telemetry |
| `selected_subskills` | Planner execution | `planner_node` | Executor input |

---

### Phase State Schema (CrpState / PdmpState / RgpState)

**Pattern:** Each phase follows the same structure

```python
class CrpState(BaseModel):
    status: PhaseProgress = "pending"          # "pending" | "in_progress" | "done"
    retry_count: int = 0                       # Increments on critique failure

    # === Executor Outputs (_exe suffix) ===
    crp_research_exe: Optional[ExecutorOutputSchema] = None
    crp_synthesis_exe: Optional[ExecutorOutputSchema] = None
    crp_critique_exe: Optional[ExecutorOutputSchema] = None

    # === Aggregator Outputs (_agg suffix) ===
    crp_research_agg: Optional[CrpResearchAggregatorSchema] = None
    crp_synthesis_agg: Optional[CrpSynthesisAggregatorSchema] = None
    crp_critique_agg: Optional[CrpCritiqueAggregatorSchema] = None
```

**Field Naming Convention:**

| Suffix | Set By | Contains |
|--------|--------|----------|
| `_exe` | `executor_node` | Structured subskill outputs (ResearchDiscoverySchema, etc.) |
| `_agg` | `aggregator_node` | Summary, next_action, score (if critiquer) |

**Why Two Fields per Expert?**
- `_exe`: Raw output from executing subskills (detailed, structured)
- `_agg`: Synthesized summary for use by next expert (concise, actionable)
- Aggregator reads `_exe`, produces `_agg` for downstream consumption

---

### Schema Dependencies

**Required Fields per Expert** (from `core/node_registry.py`):

| Expert | Required Fields | Why |
|--------|-----------------|-----|
| `crp_researcher` | `["crp_research_exe", "crp_synthesis_exe"]` | Can use prior research if retrying |
| `crp_synthesizer` | `["crp_research_agg", "crp_synthesis_exe"]` | Needs research summary to synthesize |
| `crp_critiquer` | `["crp_research_agg", "crp_synthesis_agg", "crp_critique_agg"]` | Critiques all prior work |
| `pdmp_classifier` | `["pdmp_classifier_exe", "pdmp_nudge_exe"]` | Can refine classification if retrying |
| `pdmp_nudger` | `["pdmp_classifier_agg", "pdmp_nudge_exe"]` | Needs classification to design nudge |
| `pdmp_critiquer` | `["pdmp_classifier_agg", "pdmp_nudge_agg", "pdmp_critique_exe"]` | Critiques strategy quality |
| `rgp_generator` | `["rgp_drafts_exe", "rgp_finalized_agg"]` | Can iterate on drafts if retrying |
| `rgp_finalizer` | `["rgp_drafts_agg", "rgp_finalized_exe"]` | Polishes selected draft |
| `rgp_critiquer` | `["rgp_drafts_agg", "rgp_finalized_agg", "rgp_critique_agg"]` | Final quality check |

**Important:** Planner prompts only include fields from `required_fields` list to avoid overwhelming context.

---

## Phase Transition Flow

### Global Phase Progression

```
┌──────────────────────────────────────────────────────────────────────────┐
│ START                                                                    │
│   ↓                                                                      │
│ global_supervisor                                                        │
│   ├─ cur_phase = "crp" (initial)                                        │
│   └─ Routes to: crp_supervisor                                          │
└─────────────────────────────┬────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ CRP PHASE (Contextual Research & Synthesis)                             │
│   crp_supervisor                                                         │
│     ├─ cur_expert = "crp_researcher"  → planner → executor → aggregator │
│     ├─ cur_expert = "crp_synthesizer" → planner → executor → aggregator │
│     └─ cur_expert = "crp_critiquer"   → planner → executor → aggregator │
│         ├─ Score >= 7.0 → crp.status = "done"                           │
│         │                  state.context = crp_synthesis_agg.summary    │
│         └─ Score < 7.0 → retry_count++, restart from researcher         │
└─────────────────────────────┬────────────────────────────────────────────┘
                              │ (crp.status = "done")
                              ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ global_supervisor                                                        │
│   ├─ Sees crp.status = "done"                                           │
│   ├─ Sets cur_phase = "pdmp"                                            │
│   └─ Routes to: pdmp_supervisor                                         │
└─────────────────────────────┬────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ PDMP PHASE (Psychological Development Mapping)                          │
│   pdmp_supervisor                                                        │
│     ├─ cur_expert = "pdmp_classifier" → planner → executor → aggregator │
│     ├─ cur_expert = "pdmp_nudger"     → planner → executor → aggregator │
│     └─ cur_expert = "pdmp_critiquer"  → planner → executor → aggregator │
│         ├─ Score >= 7.0 → pdmp.status = "done"                          │
│         │                  state.psy_analysis = classifier_agg.summary  │
│         │                  state.nudge_strategy = nudge_agg.summary     │
│         └─ Score < 7.0 → retry_count++, restart from classifier         │
└─────────────────────────────┬────────────────────────────────────────────┘
                              │ (pdmp.status = "done")
                              ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ global_supervisor                                                        │
│   ├─ Sees pdmp.status = "done"                                          │
│   ├─ Sets cur_phase = "rgp"                                             │
│   └─ Routes to: rgp_supervisor                                          │
└─────────────────────────────┬────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ RGP PHASE (Response Generation & Polish)                                │
│   rgp_supervisor                                                         │
│     ├─ cur_expert = "rgp_generator" → planner → executor → aggregator   │
│     ├─ cur_expert = "rgp_finalizer" → planner → executor → aggregator   │
│     └─ cur_expert = "rgp_critiquer" → planner → executor → aggregator   │
│         ├─ Score >= 7.0 → rgp.status = "done"                           │
│         │                  state.response = finalized_agg.selected_draft│
│         └─ Score < 7.0 → retry_count++, restart from generator          │
└─────────────────────────────┬────────────────────────────────────────────┘
                              │ (rgp.status = "done")
                              ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ global_supervisor                                                        │
│   ├─ Sees rgp.status = "done"                                           │
│   ├─ Sets cur_phase = "done"                                            │
│   └─ Routes to: END                                                     │
└──────────────────────────────────────────────────────────────────────────┘
```

### Supervisor Decision Logic

**Global Supervisor** (`graph/nodes/supervisors.py:179`):
```python
def global_supervisor_node(state, config, deps):
    if state.cur_phase == "crp" and state.crp.status == "done":
        state.cur_phase = "pdmp"
    elif state.cur_phase == "pdmp" and state.pdmp.status == "done":
        state.cur_phase = "rgp"
    elif state.cur_phase == "rgp" and state.rgp.status == "done":
        state.cur_phase = "done"  # Triggers END
    return state
```

**Phase Supervisor** (Generalized Pattern):
```python
def phase_supervisor_node(state, config, deps):
    phase_state = getattr(state, phase_name)  # crp | pdmp | rgp
    experts = [f"{phase}_researcher", f"{phase}_synthesizer", f"{phase}_critiquer"]

    if state.cur_expert is None:
        # First entry: start with first expert
        state.cur_expert = experts[0]
        phase_state.status = "in_progress"

    elif state.cur_expert == experts[-1]:  # Critiquer
        # Evaluate critique score
        critique_agg = getattr(phase_state, f"{phase}_critique_agg")
        score = critique_agg.score if critique_agg else 0.0

        if score >= 7.0 or phase_state.retry_count >= 1:
            # Quality met OR max retries reached
            phase_state.status = "done"
            state.cur_expert = None
            extract_phase_outputs(state)  # Copy to MainState fields
        else:
            # Retry from first expert
            state.cur_expert = experts[0]
            phase_state.retry_count += 1

    elif state.cur_expert in experts:
        # Progress to next expert in sequence
        current_idx = experts.index(state.cur_expert)
        state.cur_expert = experts[current_idx + 1]

    return state
```

---

## Node-by-Node Execution

### Planner → Executor → Aggregator Loop

**Every expert executes this 3-node sequence:**

```
┌──────────────────────────────────────────────────────────────────────────┐
│ 1. PLANNER NODE                                                          │
│    • Input: state (with required_fields populated)                      │
│    • Prompt: build_node_messages(state, "planner")                      │
│    • LLM Output: List[SubskillSchema]                                   │
│      Example: [                                                          │
│        {"name": "identify_references", "reasoning": "..."},              │
│        {"name": "cultural_analysis", "reasoning": "..."}                 │
│      ]                                                                   │
│    • Updates: state.selected_subskills = [...]                          │
└─────────────────────────────┬────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ 2. EXECUTOR NODE                                                         │
│    • Input: state.selected_subskills (from planner)                     │
│    • For EACH subskill:                                                  │
│      ├─ Prompt: build_node_messages(state, "executor", subskill=skill)  │
│      ├─ LLM Output: SubskillOutputSchema                                │
│      │   {                                                               │
│      │     "subskill_name": "identify_references",                      │
│      │     "reasoning": "Found antisemitic trope...",                   │
│      │     "output": {"references": [...], "context": "..."}            │
│      │   }                                                               │
│      └─ Accumulate in subskill_outputs list                             │
│    • Combine all outputs:                                               │
│      ExecutorOutputSchema(subskill_outputs=[...])                       │
│    • Updates: state.{phase}.{expert}_exe = ExecutorOutputSchema         │
└─────────────────────────────┬────────────────────────────────────────────┘
                              │
                              ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ 3. AGGREGATOR NODE                                                       │
│    • Input: state.{phase}.{expert}_exe (executor output)                │
│    • Prompt: build_node_messages(state, "aggregator",                   │
│                                    subskill_outputs=exe.subskill_outputs)│
│    • LLM Output: AggregatorSchema                                        │
│      {                                                                   │
│        "summary": "Identified 3 antisemitic references...",             │
│        "next_action": "proceed",  # OR "retry" OR "escalate"            │
│        "score": 8.5  # Only for critiquer nodes                         │
│      }                                                                   │
│    • Updates: state.{phase}.{expert}_agg = AggregatorSchema             │
└──────────────────────────────────────────────────────────────────────────┘
```

**After Aggregator:** Control returns to phase supervisor

---

### Expert-Specific Behaviors

#### CRP Phase Experts

**1. crp_researcher**
```python
# Purpose: Identify cultural references, extremist tropes
# Tools: tavily_tool (web search)
# Input State: input_text, crp_research_exe (if retry)
# Output:
#   _exe: ResearchDiscoverySchema {
#     "references": [{"type": "religious", "text": "...", "significance": "..."}],
#     "cultural_context": "...",
#     "extremist_indicators": [...]
#   }
#   _agg: CrpResearchAggregatorSchema {
#     "summary": "Found 3 antisemitic tropes...",
#     "next_action": "proceed"
#   }
```

**2. crp_synthesizer**
```python
# Purpose: Synthesize research into coherent context brief
# Tools: None (synthesis only)
# Input State: crp_research_agg (summary from researcher)
# Output:
#   _exe: ContextualBriefSchema {
#     "context_summary": "This post employs antisemitic tropes...",
#     "key_themes": ["dehumanization", "conspiracy"],
#     "tone": "aggressive"
#   }
#   _agg: CrpSynthesisAggregatorSchema {
#     "summary": "Contextual brief synthesized. Ready for PDMP.",
#     "next_action": "proceed"
#   }
# Side Effect: state.context = agg.summary (set by supervisor on completion)
```

**3. crp_critiquer**
```python
# Purpose: Evaluate research and synthesis quality
# Input State: crp_research_agg, crp_synthesis_agg
# Output:
#   _agg: CrpCritiqueAggregatorSchema {
#     "summary": "Research thorough, synthesis accurate.",
#     "score": 8.5,  # 0.0 - 10.0
#     "weaknesses": ["Could explore more context"],
#     "next_action": "proceed" | "retry"
#   }
# Decision: score >= 7.0 → Done, score < 7.0 → Retry from researcher
```

---

#### PDMP Phase Experts

**1. pdmp_classifier**
```python
# Purpose: Classify psychological developmental stage (STAGES model)
# Input State: input_text, context (from CRP)
# Output:
#   _exe: CognitiveProfileSchema {
#     "stage": "Expert/5.0",  # STAGES model classification
#     "cognitive_traits": ["black-white thinking", "fear-based"],
#     "vulnerabilities": ["conspiracy mindset", "low empathy"]
#   }
#   _agg: PdmpClassifierAggregatorSchema {
#     "summary": "Classified as Expert/5.0 (polarized thinking)",
#     "next_action": "proceed"
#   }
# Side Effect: state.psy_analysis = agg.summary
```

**2. pdmp_nudger**
```python
# Purpose: Design stage-appropriate intervention strategy
# Input State: pdmp_classifier_agg (psychological profile)
# Output:
#   _exe: InterventionStrategySchema {
#     "approach": "gentle_questioning",
#     "target_vulnerabilities": ["black-white thinking"],
#     "tone": "empathetic",
#     "key_messages": ["Consider alternative perspectives..."]
#   }
#   _agg: PdmpNudgeAggregatorSchema {
#     "summary": "Strategy: Use gentle questioning to introduce nuance.",
#     "next_action": "proceed"
#   }
# Side Effect: state.nudge_strategy = agg.summary
```

**3. pdmp_critiquer**
```python
# Purpose: Critique intervention strategy effectiveness
# Output: Score intervention quality (0.0 - 10.0)
```

---

#### RGP Phase Experts

**1. rgp_generator**
```python
# Purpose: Draft organic, spontaneous social media responses
# Input State: context, psy_analysis, nudge_strategy
# Output:
#   _exe: DraftCompositionSchema {
#     "drafts": [
#       {"text": "I hear your pain...", "reasoning": "Empathetic opening"},
#       {"text": "Have you considered...", "reasoning": "Gentle challenge"}
#     ]
#   }
```

**2. rgp_finalizer**
```python
# Purpose: Select best draft and polish
# Output:
#   _agg: RgpFinalizerAggregatorSchema {
#     "selected_draft": "I hear your pain, but have you considered...",
#     "summary": "Selected draft 1, polished for authenticity."
#   }
# Side Effect: state.response = agg.selected_draft
```

**3. rgp_critiquer**
```python
# Purpose: Final quality check on polished response
# Output: Score response authenticity, appropriateness (0.0 - 10.0)
```

---

## Checkpointing Behavior

### What Gets Saved

**After EVERY node execution**, LangGraph automatically saves:

```python
Checkpoint = {
    "values": {
        "input_text": "...",
        "context": "...",  # If set
        "cur_phase": "pdmp",
        "cur_expert": "pdmp_classifier",
        "step_order": 12,
        "crp": {
            "status": "done",
            "crp_research_exe": {...},
            "crp_research_agg": {...},
            # ... all CRP fields
        },
        "pdmp": {
            "status": "in_progress",
            "pdmp_classifier_exe": {...},
            # ... partial PDMP fields
        },
        "rgp": {"status": "pending"}  # Empty
    },
    "metadata": {
        "step": 12,
        "timestamp": "2026-01-18T10:45:30.123Z",
        "langgraph_checkpoint_id": "abc-123-def-456"
    },
    "config": {
        "thread_id": "run-uuid-here"
    }
}
```

**Storage:**
- **Where:** Redis (key: `thread_id`)
- **TTL:** 24 hours (configurable in `AsyncRedisSaver`)
- **Format:** Pickled Pydantic objects (binary)

### When Checkpoints Are Saved

```python
# graph/builder.py
checkpointer = AsyncRedisSaver(redis_client=redis_client)
app = builder.compile(checkpointer=checkpointer)

# main.py
async for state in app.astream(state_input, config):
    # After THIS iteration completes, checkpoint is saved
    pass
```

**Checkpoint Timing:**
1. After `global_supervisor` executes
2. After `crp_supervisor` executes
3. After `planner_node` executes
4. After `executor_node` executes
5. After `aggregator_node` executes
6. After `crp_supervisor` executes again (next expert)
7. ... (repeats for every node)

**Result:** ~60-80 checkpoints per full run (3 phases × 3 experts × 3 nodes × 2 supervisor calls)

### How to Recover from Checkpoint

**Scenario:** Engine crashes at step 25 (middle of PDMP phase)

**Recovery Process:**
```python
# 1. Use the SAME thread_id from crashed run
crashed_run_thread_id = "abc-123-crashed"

# 2. Pass thread_id in config (DON'T pass new state_input)
config = {"configurable": {"thread_id": crashed_run_thread_id}}

# 3. LangGraph reads last checkpoint from Redis
async for state in app.astream(None, config):  # None = resume mode
    print(f"Resuming at step {state['step_order']}")
    # Continues from step 25
```

**What Happens:**
- LangGraph queries Redis: `GET thread:{thread_id}:latest`
- Loads full state (all fields, nested objects)
- Resumes execution at next node (based on `cur_expert` and `cur_phase`)

### Checkpoint Expiration

**Default TTL:** 24 hours

**After Expiration:**
- Redis deletes checkpoint
- Resume is no longer possible
- Must start new run from scratch

**Why 24h?**
- Balance between recovery window and Redis memory usage
- Most crashes are recovered within hours
- Permanent storage is in PostgreSQL (via ingestor)

---

## Error Handling Flow

### LLM Call Failures

**Scenario:** Gemini API returns 500 error during executor call

```python
# graph/nodes/executor.py
try:
    response = await llm.ainvoke(messages)
except Exception as e:
    logger.error(f"LLM call failed: {e}")
    raise  # Propagate to main.py
```

**Propagation:**
1. Exception bubbles up through LangGraph
2. Caught by `main.py` try/except
3. `final_status = "failed"`
4. Finally block runs → persists partial state
5. Checkpoint remains in Redis for manual recovery

### Tool Failures

**Scenario:** Tavily search times out during `crp_researcher`

```python
# tools/tavily_service.py
async def search(query: str) -> dict:
    try:
        result = await tavily_client.search(query, max_results=5)
    except TimeoutError:
        logger.warning("Tavily timeout, returning empty results")
        return {"results": []}  # Graceful degradation
```

**Handling:** Tools return empty/default results rather than raising exceptions

### Validation Failures

**Scenario:** LLM output doesn't match Pydantic schema

```python
# llms/llm_manager.py
def generate_with_schema(messages, pydantic_class):
    try:
        parsed = pydantic_class.model_validate(raw_output)
    except ValidationError as e:
        logger.error(f"Schema validation failed: {e}")
        raise  # Propagate → main.py → persist partial state
```

**Prevention:**
- Strict schema in prompts
- Few-shot examples in prompt templates
- LLM configured with `response_schema` (Gemini) or `response_format` (OpenAI)

### Stuck Execution Detection

**Symptom:** Graph loops infinitely (e.g., critique always fails)

**Prevention:**
```python
# main.py
config = {
    "recursion_limit": 75,  # Max node executions
    ...
}
```

**When Hit:**
- LangGraph raises `GraphRecursionError`
- Caught by main.py → `final_status = "failed"`
- Finally block persists state for debugging

### Debugging Workflow

**When a run fails:**

1. **Check Dashboard** (`http://localhost:8501`)
   - View state snapshots at each step
   - Identify last successful step

2. **Read JSONL Log** (`logs/run_{run_id}.jsonl`)
   - See exact LLM inputs/outputs
   - Check for validation errors

3. **Inspect Redis** (RedisInsight at `:8001`)
   - View raw checkpoint data
   - Verify state structure

4. **Review Crash Report** (`logs/crash_reports/{run_id}.json`)
   - Stack trace
   - Last known state
   - Error message

---

## State Evolution Example

### Walkthrough: Full Run

**Initial State (Step 0):**
```python
{
    "input_text": "May God's curse be upon the Jews...",
    "context": None,
    "psy_analysis": None,
    "nudge_strategy": None,
    "response": None,
    "cur_phase": "crp",
    "cur_expert": None,
    "step_order": 0,
    "selected_subskills": [],
    "crp": {"status": "pending"},
    "pdmp": {"status": "pending"},
    "rgp": {"status": "pending"}
}
```

---

**After global_supervisor (Step 1):**
```python
{
    "cur_phase": "crp",  # Routes to crp_supervisor
    "step_order": 1,
    # ... rest unchanged
}
```

---

**After crp_supervisor (Step 2):**
```python
{
    "cur_expert": "crp_researcher",  # First expert in CRP
    "step_order": 2,
    "crp": {"status": "in_progress"},
    # ... rest unchanged
}
```

---

**After crp_researcher planner (Step 3):**
```python
{
    "selected_subskills": [
        {"name": "identify_references", "reasoning": "..."},
        {"name": "cultural_analysis", "reasoning": "..."}
    ],
    "step_order": 3,
    # ... rest unchanged
}
```

---

**After crp_researcher executor (Step 4):**
```python
{
    "crp": {
        "status": "in_progress",
        "crp_research_exe": {
            "subskill_outputs": [
                {
                    "subskill_name": "identify_references",
                    "output": {
                        "references": [
                            {"type": "religious", "text": "curse be upon the Jews", ...}
                        ]
                    }
                },
                {
                    "subskill_name": "cultural_analysis",
                    "output": {"context": "Quranic-inspired antisemitism"}
                }
            ]
        }
    },
    "step_order": 4,
    # ... rest unchanged
}
```

---

**After crp_researcher aggregator (Step 5):**
```python
{
    "crp": {
        "crp_research_exe": {...},  # From step 4
        "crp_research_agg": {
            "summary": "Identified 1 antisemitic reference rooted in religious extremism.",
            "next_action": "proceed"
        }
    },
    "step_order": 5,
}
```

---

**After crp_supervisor (Step 6):**
```python
{
    "cur_expert": "crp_synthesizer",  # Progress to next expert
    "step_order": 6,
}
```

---

**After crp_synthesizer executor (Step 8):**
```python
{
    "crp": {
        "crp_research_agg": {...},
        "crp_synthesis_exe": {
            "subskill_outputs": [{
                "output": {
                    "context_summary": "Post employs religious antisemitism...",
                    "key_themes": ["dehumanization", "religious extremism"]
                }
            }]
        }
    },
    "step_order": 8,
}
```

---

**After crp_synthesizer aggregator (Step 9):**
```python
{
    "crp": {
        "crp_synthesis_agg": {
            "summary": "Synthesized context: Religious antisemitism with dehumanization.",
            "next_action": "proceed"
        }
    },
    "step_order": 9,
}
```

---

**After crp_critiquer aggregator (Step 12):**
```python
{
    "cur_expert": "crp_critiquer",
    "crp": {
        "crp_critique_agg": {
            "summary": "Research thorough, synthesis accurate.",
            "score": 8.5,  # >= 7.0 → Phase complete!
            "next_action": "proceed"
        }
    },
    "step_order": 12,
}
```

---

**After crp_supervisor (Step 13) - PHASE COMPLETION:**
```python
{
    "cur_expert": None,  # Critiquer done, supervisor resets
    "crp": {"status": "done"},  # Phase marked complete
    "context": "Synthesized context: Religious antisemitism...",  # EXTRACTED!
    "step_order": 13,
}
```

---

**After global_supervisor (Step 14):**
```python
{
    "cur_phase": "pdmp",  # Transition to next phase
    "step_order": 14,
}
```

---

**After pdmp_classifier aggregator (Step 19):**
```python
{
    "pdmp": {
        "pdmp_classifier_agg": {
            "summary": "Classified as Expert/5.0 (polarized, black-white thinking)",
            "next_action": "proceed"
        }
    },
    "step_order": 19,
}
```

---

**After pdmp_nudger aggregator (Step 22):**
```python
{
    "pdmp": {
        "pdmp_nudge_agg": {
            "summary": "Strategy: Gentle questioning to introduce nuance.",
            "next_action": "proceed"
        }
    },
    "step_order": 22,
}
```

---

**After pdmp_supervisor (Step 25) - PDMP COMPLETION:**
```python
{
    "cur_phase": "pdmp",
    "pdmp": {"status": "done"},
    "psy_analysis": "Classified as Expert/5.0...",  # EXTRACTED!
    "nudge_strategy": "Strategy: Gentle questioning...",  # EXTRACTED!
    "step_order": 25,
}
```

---

**After rgp_finalizer aggregator (Step 37):**
```python
{
    "rgp": {
        "rgp_finalized_agg": {
            "selected_draft": "I hear your pain, but have you considered that...",
            "summary": "Selected draft 1, polished for authenticity."
        }
    },
    "step_order": 37,
}
```

---

**After rgp_supervisor (Step 40) - RGP COMPLETION:**
```python
{
    "rgp": {"status": "done"},
    "response": "I hear your pain, but have you considered that...",  # FINAL OUTPUT!
    "step_order": 40,
}
```

---

**After global_supervisor (Step 41) - GRAPH END:**
```python
{
    "cur_phase": "done",  # Routes to END
    "step_order": 41,
    # All outputs populated:
    "context": "...",
    "psy_analysis": "...",
    "nudge_strategy": "...",
    "response": "I hear your pain..."
}
```

---

**Finally Block (main.py):**
- Reads all 41 checkpoints from Redis
- Reads LLM traces from JSONL log
- POSTs entire run to backend `/api/telemetry/run`
- Backend saves to PostgreSQL: `agent_runs`, `llm_traces`, `state_snapshots`

---

## Summary

**Key Takeaways:**

1. **State is Nested:** MainState → {crp, pdmp, rgp} → {_exe, _agg} fields
2. **Dual Outputs:** Executor produces `_exe` (detailed), Aggregator produces `_agg` (summary)
3. **Phase Progression:** Supervisor checks `phase.status = "done"` → global_supervisor advances
4. **Expert Progression:** Supervisor checks `cur_expert` → routes through sequence
5. **Critique Gating:** Score >= 7.0 OR retry_count >= 1 → Phase complete
6. **Checkpointing:** After EVERY node, full state saved to Redis
7. **Recovery:** Same thread_id + None input → Resume from last checkpoint
8. **Field Extraction:** Supervisors copy key fields to MainState on completion

**Navigation:**
- See [../ARCHITECTURE.md](../ARCHITECTURE.md) for system-level architecture
- See [AGENTS.md](AGENTS.md) for module map and common tasks
- See [../.cursorrules](../.cursorrules) for coding standards and forbidden patterns
