# Prompt Engineering Guide

> **Last Updated**: 2026-01-18
> **Purpose**: Guide for creating, modifying, and testing prompts in the DRG engine

For architecture context, see [../../../ARCHITECTURE.md](../../../ARCHITECTURE.md).

---

## Table of Contents
1. [Directory Structure](#directory-structure)
2. [Prompt Loading System](#prompt-loading-system)
3. [Creating a New Expert](#creating-a-new-expert)
4. [Modifying Existing Prompts](#modifying-existing-prompts)
5. [Prompt Caching Considerations](#prompt-caching-considerations)
6. [Few-Shot Best Practices](#few-shot-best-practices)
7. [Testing Prompts](#testing-prompts)
8. [Common Pitfalls](#common-pitfalls)

---

## Directory Structure

```
prompts/
├── templates/                      # Node-level templates (shared across experts)
│   ├── global_system.md           # Layer 1: Global identity (all nodes)
│   ├── planner_template.md        # Planner node template
│   ├── executor_template.md       # Executor node template
│   └── aggregator_template.md     # Aggregator node template
│
├── behaviors/                      # Reusable behavior snippets (DEPRECATED)
│   ├── parallel_tool_use.md
│   ├── research_constraints.md
│   └── strict_schema.md
│
└── experts/                        # Expert-specific prompts
    ├── crp_researcher/
    │   ├── planner_instructions.md      # Expert lens for planner
    │   ├── planner_few_shot.md          # Planner examples
    │   ├── aggregator_instructions.md   # Expert lens for aggregator
    │   ├── aggregator_few_shot.md       # Aggregator examples
    │   ├── skills/                      # Individual subskill definitions
    │   │   ├── identify_references.md
    │   │   ├── cultural_analysis.md
    │   │   └── extremist_indicators.md
    │   └── skills_fewshot/              # Executor examples
    │       └── general_few_shot.md
    │
    ├── crp_synthesizer/
    │   └── ... (same structure)
    │
    ├── pdmp_classifier/
    │   └── ... (same structure)
    │
    └── ... (9 experts total)
```

---

## Prompt Loading System

### How Prompts Are Assembled

**3-Layer Structure** (see [ARCHITECTURE.md](../../../ARCHITECTURE.md#prompt-caching-architecture)):

```python
# In core/assembly.py

messages = [
    # LAYER 1: Global System (Static - Cached)
    SystemMessage(content=load_template("templates/global_system.md")),

    # LAYER 2: Node-Specific Static Context (Cached)
    SystemMessage(content=f"""
    {load_template("templates/planner_template.md")}
    {load_planner_instructions(expert)}  # Expert-specific lens
    {load_few_shot_examples("planner", expert)}
    """),

    # LAYER 3: Dynamic Progress (NOT Cached)
    HumanMessage(content=f"""
    Input: {state.input_text}
    Prior work: {state.crp.crp_research_agg}
    """)
]
```

### Template Variables

**Available in templates** (via Python f-string formatting):

| Variable | Available In | Example Value |
|----------|--------------|---------------|
| `{expert}` | All templates | `"crp_researcher"` |
| `{phase}` | All templates | `"crp"` |
| `{min_subskills}` | planner_template.md | `2` |
| `{max_subskills}` | planner_template.md | `3` |
| `{planner_instructions}` | planner_template.md | Content of `planner_instructions.md` |
| `{few_shot_examples}` | All templates | Content of `*_few_shot.md` |
| `{available_subskills}` | planner_template.md | Auto-generated from `skills/` directory |
| `{subskill_outputs}` | aggregator_template.md | Executor output data |

### Loading Functions (core/prompt_loader.py)

| Function | Purpose | Example |
|----------|---------|---------|
| `load_template(path)` | Load raw template file | `load_template("templates/planner_template.md")` |
| `get_global_system_context()` | Load global system prompt | `get_global_system_context()` |
| `load_planner_instructions(expert)` | Expert-specific planner lens | `load_planner_instructions("crp_researcher")` |
| `load_aggregator_instructions(expert)` | Expert-specific aggregator lens | `load_aggregator_instructions("crp_researcher")` |
| `load_few_shot_examples(node, expert)` | Load examples | `load_few_shot_examples("planner", "crp_researcher")` |
| `load_all_skills_metadata(expert)` | List all skills for expert | `load_all_skills_metadata("pdmp_nudger")` |
| `load_skill(expert, skill_name)` | Load specific skill definition | `load_skill("pdmp_nudger", "empathy_activation")` |

---

## Creating a New Expert

### Step 1: Add to Node Registry

**File:** `src/core/node_registry.py`

```python
"new_expert": NodeConfig(
    expert_name="new_expert",
    phase="crp",  # or "pdmp" or "rgp"
    required_fields=["input_text", "context"],  # State fields needed in prompt
    output_schema=NewExpertSchema,  # Create in src/schemas/executor.py
    aggregator_schema=NewExpertAggregatorSchema,  # Create in src/schemas/aggregator.py
    output_field="new_expert_exe",
    aggregator_field="new_expert_agg",
    description="Brief description of expert's role",
    tools=["tavily_tool"]  # Optional: if expert needs tools
)
```

### Step 2: Update State Schema

**File:** `src/graph/state.py`

```python
class CrpState(BaseModel):
    # ... existing fields ...
    new_expert_exe: Optional[ExecutorOutputSchema] = None
    new_expert_agg: Optional[NewExpertAggregatorSchema] = None
```

### Step 3: Create Prompt Directory

```bash
mkdir -p src/prompts/experts/new_expert/skills
mkdir -p src/prompts/experts/new_expert/skills_fewshot
```

### Step 4: Create Expert Prompts

**File:** `prompts/experts/new_expert/planner_instructions.md`

```markdown
## [EXPERT LENS: NEW_EXPERT]
**Role:** Brief role description
**Goal:** What this expert aims to accomplish

Specific instructions for how this expert should plan subskills.
Reference the user's input, prior work, and what gaps need to be filled.
```

**File:** `prompts/experts/new_expert/planner_few_shot.md`

```markdown
### Example 1: [Descriptive scenario name]

**Input:**
[Example user input]

**Prior Work:**
[Example prior state]

**Output:**
```json
[
  {
    "skill_name": "example_skill",
    "justification": "The input contains X, which matches the 'when_to_use' criteria..."
  }
]
```

### Example 2: ...
```

**File:** `prompts/experts/new_expert/aggregator_instructions.md`

```markdown
## [AGGREGATOR ROLE: NEW_EXPERT]

Your task is to synthesize the executor outputs into a concise summary.

**Requirements:**
1. Extract key insights from all subskill outputs
2. Provide a 2-3 sentence summary
3. Determine next_action: "proceed" | "retry" | "escalate"
```

**File:** `prompts/experts/new_expert/aggregator_few_shot.md`

```markdown
### Example 1:

**Executor Outputs:**
[Example subskill_outputs array]

**Output:**
```json
{
  "summary": "Concise synthesis of findings...",
  "next_action": "proceed"
}
```
```

### Step 5: Create Subskills

**File:** `prompts/experts/new_expert/skills/example_skill.md`

```markdown
---
skill_name: example_skill
when_to_use: Use when the input contains X and you need to accomplish Y.
---
ROLE: You are an expert at [specific task].
GOAL: [What this skill accomplishes]
STEPS:
1. [Step 1]
2. [Step 2]
3. [Step 3]
```

**Important:** The YAML frontmatter (`---` section) is REQUIRED. It's parsed by `load_markdown_with_frontmatter()`.

### Step 6: Create Executor Few-Shot

**File:** `prompts/experts/new_expert/skills_fewshot/general_few_shot.md`

```markdown
### Example 1: [Skill name] execution

**Subskill:** example_skill

**Input:**
[Example input]

**Output:**
```json
{
  "subskill_name": "example_skill",
  "reasoning": "Analysis of the input...",
  "output": {
    "key_findings": ["Finding 1", "Finding 2"]
  }
}
```
```

### Step 7: Update Supervisor Sequence

**File:** `src/graph/nodes/supervisors.py`

```python
# Add to appropriate phase config
CRP_CONFIG = PhaseSupervisorConfig(
    phase_name="crp",
    expert_sequence=["researcher", "synthesizer", "new_expert", "critiquer"],  # Add here
    critique_agg_attr="crp_critique_agg",
    log_description="Content Research Stage",
    on_complete=_crp_on_complete,
)
```

### Step 8: Test the Expert

```bash
# Run full graph with new expert
docker compose exec engine python main.py

# Check logs for new expert execution
cat logs/run_*.jsonl | jq 'select(.expert == "new_expert")'
```

---

## Modifying Existing Prompts

### When to Modify

| Scenario | File to Edit |
|----------|--------------|
| Change expert's planning strategy | `experts/{expert}/planner_instructions.md` |
| Add/remove/modify skills | `experts/{expert}/skills/{skill}.md` |
| Change aggregation logic | `experts/{expert}/aggregator_instructions.md` |
| Improve LLM output quality | `experts/{expert}/*_few_shot.md` |
| Change global identity | `templates/global_system.md` (CAUTION) |
| Modify node flow | `templates/{node}_template.md` (CAUTION) |

### Modification Workflow

```bash
# 1. Edit prompt file
vim src/prompts/experts/crp_researcher/planner_instructions.md

# 2. Test changes locally
docker compose exec engine python main.py

# 3. Check output quality
cat logs/run_*.jsonl | jq 'select(.expert == "crp_researcher") | .output'

# 4. Compare before/after
# Save old output, make changes, compare new output

# 5. Run tests
docker compose exec engine pytest tests/unit/core/test_prompt_loader.py -v

# 6. Commit with descriptive message
git add src/prompts/experts/crp_researcher/planner_instructions.md
git commit -m "Improve crp_researcher planner prompt - focus on cultural context"
```

### Prompt Versioning

**Best Practice:** Keep prompt changes in git with descriptive commits

```bash
# View prompt history
git log --oneline -- src/prompts/experts/crp_researcher/

# Compare versions
git diff HEAD~1 src/prompts/experts/crp_researcher/planner_instructions.md

# Rollback if needed
git checkout HEAD~1 -- src/prompts/experts/crp_researcher/planner_instructions.md
```

---

## Prompt Caching Considerations

### Cache-Friendly Patterns

✅ **DO:**
```markdown
<!-- Static content in SystemMessage -->
You are a research expert specializing in extremist content analysis.
Your role is to identify cultural references and ideological frameworks.
```

✅ **DO:**
```python
# Dynamic content in HumanMessage
HumanMessage(content=f"Research this input: {state.input_text}")
```

❌ **DON'T:**
```markdown
<!-- Dynamic content in SystemMessage (breaks cache) -->
You are analyzing this specific input: {state.input_text}
```

### Measuring Cache Impact

```bash
# Check cache hit rate
cat logs/run_*.jsonl | jq '[.metrics.cached_tokens, .metrics.prompt_tokens] | "\(.[0] / .[1] * 100)% cached"'

# Should be 80-90% for good caching
# Below 50% indicates cache-breaking changes
```

### What Breaks Cache

1. **Changing SystemMessage content**
   - Even whitespace changes invalidate cache
   - Use `git diff` before committing prompt changes

2. **Reordering messages**
   - SystemMessage → HumanMessage → SystemMessage breaks cache
   - Always: [SystemMessage(s), then HumanMessage]

3. **Adding dynamic variables to static sections**
   - Template variables are evaluated at runtime
   - Keep state fields in HumanMessage only

---

## Few-Shot Best Practices

### Structure of Good Examples

**Anatomy of a Few-Shot Example:**

```markdown
### Example 1: [Scenario name - descriptive and specific]

**Context:** [Optional: what makes this example relevant]

**Input:**
[Realistic example input that matches actual use cases]

**Prior Work:** [If applicable]
[Example of prior state fields]

**Reasoning:** [Optional: explain the thinking process]
[Step-by-step analysis]

**Output:**
```json
{
  "skill_name": "exact_skill_name",
  "justification": "Quote from input: '...' matches when_to_use criteria because..."
}
```

**Why this is correct:** [Optional: teaching point]
[Explanation of why this is a good response]
```

### Quality Guidelines

1. **Diversity:** Cover different scenarios (edge cases, typical cases)
2. **Realism:** Use real-world examples from actual runs
3. **Completeness:** Show full JSON structure (don't use `...` or truncate)
4. **Accuracy:** Verify examples produce correct schema output
5. **Relevance:** Examples should match current schema (update when schema changes)

### How Many Examples?

| Node Type | Recommended Count | Why |
|-----------|-------------------|-----|
| Planner | 2-3 | Show different subskill combinations |
| Executor | 3-5 | Cover different skills and edge cases |
| Aggregator | 2-3 | Show different next_action decisions |

**Trade-off:** More examples = better quality but slower (longer prompts, higher cost)

---

## Testing Prompts

### Manual Testing

```bash
# 1. Run specific expert
# Edit main.py to set:
sample_text = "Your test input here"

docker compose exec engine python main.py

# 2. Check output
cat logs/run_*.jsonl | jq 'select(.expert == "crp_researcher")'

# 3. Verify schema compliance
cat logs/run_*.jsonl | jq 'select(.expert == "crp_researcher") | .output | keys'
# Should match output_schema fields
```

### Unit Testing Prompts

**File:** `tests/unit/core/test_prompt_loader.py`

```python
def test_load_skill_metadata():
    """Verify all skills have required frontmatter."""
    skills = load_all_skills_metadata("pdmp_nudger")

    for skill in skills:
        assert "skill_name" in skill, f"Missing skill_name in {skill}"
        assert "when_to_use" in skill, f"Missing when_to_use in {skill}"
        assert skill["skill_name"] is not None

def test_planner_instructions_exist():
    """Verify all experts have planner instructions."""
    experts = ["crp_researcher", "crp_synthesizer", "crp_critiquer", ...]

    for expert in experts:
        instructions = load_planner_instructions(expert)
        assert len(instructions) > 0, f"No planner instructions for {expert}"
```

### Integration Testing

**File:** `tests/integration/test_prompt_loader_integration.py`

```python
async def test_full_prompt_assembly():
    """Test end-to-end prompt assembly."""
    state = MainState(input_text="Test input")
    state.cur_expert = "crp_researcher"

    messages = build_node_messages(state, "planner")

    assert len(messages) == 2  # SystemMessage, HumanMessage
    assert isinstance(messages[0], SystemMessage)
    assert "crp_researcher" in messages[0].content
    assert "Test input" in messages[1].content
```

### A/B Testing Prompts

**Compare two prompt versions:**

```bash
# 1. Save baseline output
docker compose exec engine python main.py
cp logs/run_latest.jsonl baseline_output.jsonl

# 2. Make prompt changes
vim src/prompts/experts/crp_researcher/planner_instructions.md

# 3. Run with new prompt
docker compose exec engine python main.py
cp logs/run_latest.jsonl new_output.jsonl

# 4. Compare
diff <(jq .output baseline_output.jsonl) <(jq .output new_output.jsonl)
```

---

## Common Pitfalls

### 1. Missing YAML Frontmatter in Skills

❌ **Wrong:**
```markdown
ROLE: You are an expert...
GOAL: ...
```

✅ **Correct:**
```markdown
---
skill_name: example_skill
when_to_use: Use when...
---
ROLE: You are an expert...
GOAL: ...
```

**Symptom:** `KeyError: 'skill_name'` in logs

**Fix:** Add frontmatter to all skill files

---

### 2. Skill Name Mismatch

❌ **Wrong:**
```markdown
---
skill_name: identify_references
---
```
**Filename:** `identify_refs.md`

✅ **Correct:**
```markdown
---
skill_name: identify_references
---
```
**Filename:** `identify_references.md`

**Symptom:** "Skill not found" errors

**Fix:** Ensure `skill_name` matches filename (without `.md`)

---

### 3. Dynamic Content in Static Templates

❌ **Wrong:**
```markdown
<!-- templates/planner_template.md -->
Analyze this input: {state.input_text}
```

✅ **Correct:**
```markdown
<!-- templates/planner_template.md -->
Analyze the input provided in the Human message below.
```

**Symptom:** Low cache hit rate, high costs

**Fix:** Move dynamic content to HumanMessage layer

---

### 4. Outdated Few-Shot Examples

❌ **Wrong:**
```json
{
  "skill_name": "old_skill_that_no_longer_exists",
  "output": {"old_field": "value"}
}
```

✅ **Correct:**
```json
{
  "skill_name": "current_skill_name",
  "output": {"current_field": "value"}
}
```

**Symptom:** Validation errors, LLM follows outdated patterns

**Fix:** Update few-shot when schemas change

---

### 5. Too Many Required Fields

❌ **Wrong:**
```python
# node_registry.py
required_fields=["input_text", "context", "crp_research_exe", "crp_synthesis_exe", "crp_critique_exe", "pdmp_classifier_exe", ...]
```

✅ **Correct:**
```python
required_fields=["crp_research_agg", "crp_synthesis_exe"]  # Only what's needed
```

**Symptom:** Prompts > 10k tokens, slow execution, high costs

**Fix:** Include only essential fields for current expert

---

### 6. Inconsistent Terminology

❌ **Wrong:**
```markdown
<!-- In one file -->
Identify antisemitic references...

<!-- In another file -->
Find anti-Jewish content...
```

✅ **Correct:**
```markdown
<!-- Consistent across all files -->
Identify antisemitic references...
```

**Symptom:** Confusing LLM output, inconsistent quality

**Fix:** Standardize terminology across all prompts

---

## Prompt Development Checklist

Before committing prompt changes:

- [ ] Tested with at least 3 different inputs
- [ ] Verified schema compliance (no validation errors)
- [ ] Checked cache hit rate (should be > 80%)
- [ ] Updated few-shot examples if schema changed
- [ ] Ran unit tests: `pytest tests/unit/core/test_prompt_loader.py`
- [ ] Documented changes in commit message
- [ ] Reviewed prompt length (aim for < 5k tokens per message)
- [ ] Verified no dynamic content in SystemMessages
- [ ] Checked for typos and grammar
- [ ] Consistent terminology with other prompts

---

## Advanced Topics

### Prompt Versioning for A/B Tests

```python
# core/prompt_loader.py
def load_planner_instructions(expert: str, version: str = "v1") -> str:
    """Load specific version of planner instructions."""
    file_path = BASE_PROMPTS / "experts" / expert / f"planner_instructions_{version}.md"
    if file_path.exists():
        return file_path.read_text(encoding="utf-8")
    # Fallback to default
    return load_planner_instructions(expert)
```

### Conditional Prompt Loading

```python
# Load different prompts based on detected language/culture
if detected_language == "arabic":
    instructions = load_planner_instructions(expert, version="arabic")
else:
    instructions = load_planner_instructions(expert)
```

### Prompt Analytics

```bash
# Track which skills are most used
cat logs/run_*.jsonl | jq -r 'select(.node == "planner") | .output.subskills[].skill_name' | sort | uniq -c | sort -rn

# Track aggregator decisions
cat logs/run_*.jsonl | jq -r 'select(.node == "aggregator") | .output.next_action' | sort | uniq -c
```

---

## Quick Reference

| Task | File to Edit |
|------|--------------|
| **Add new expert** | `node_registry.py` + create `experts/{expert}/` directory |
| **Add new skill** | `experts/{expert}/skills/{skill_name}.md` |
| **Change planning strategy** | `experts/{expert}/planner_instructions.md` |
| **Improve output quality** | `experts/{expert}/*_few_shot.md` |
| **Change global behavior** | `templates/global_system.md` (RARE) |
| **Update schema** | `src/schemas/executor.py` or `aggregator.py` |

**Testing:**
- Manual: `docker compose exec engine python main.py`
- Unit: `pytest tests/unit/core/test_prompt_loader.py`
- Integration: `pytest tests/integration/test_prompt_loader_integration.py`

**Common Commands:**
```bash
# List all skills for an expert
ls -1 src/prompts/experts/pdmp_nudger/skills/*.md

# View prompt assembly in logs
cat logs/run_*.jsonl | jq 'select(.node == "planner") | .interaction.input'

# Check prompt token counts
cat logs/run_*.jsonl | jq '.metrics.prompt_tokens' | jq -s 'add / length'
```
