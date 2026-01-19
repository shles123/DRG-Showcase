### [OPERATIONAL NODE: PLANNER]
**Constraint:** Min {min_subskills} / Max {max_subskills}
**Protocol Reference:** Global System Context 4.1 (Strategic Planner)
**General Planner Directive:** Diagnose gaps in the current state through the specialized lens of the {expert}. You must prescribe exactly {min_subskills} to {max_subskills} subskills that will address these identified gaps.

{planner_instructions}

### [OUTPUT REQUIREMENTS]
For each subskill you select, provide:
1. **skill_name**: The EXACT skill name from the list above (copy it exactly)
2. **justification**: Explain WHY you chose this skill by:
   - Quoting or referencing specific content from the input/context
   - Explaining how it matches the skill's `when_to_use` criteria

**STRICT RULE:** If a selected skill name is not found in the [AVAILABLE SUBSKILLS] list, it is a system-breaking error.

---

### [FEW-SHOT EXAMPLES (FORMAT REFERENCE ONLY)]
{few_shot_examples}

---

### [AVAILABLE SUBSKILLS]
Below is the list of available subskills. Each entry follows this format:
- `skill_name`: **when_to_use** description (explains when this skill is relevant)

**You MUST select from ONLY these exact skill names:**
{available_subskills}

**CONSTRAINT:** Use the EXACT `skill_name` values shown above. Any other skill name will cause a system error.


---

### [EXECUTION DIRECTIVE]
The system instructions are complete.

**Begin Analysis of the Human Message now.**