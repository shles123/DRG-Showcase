
# Executor Few-Shot Examples for psy_classifier

## Example 1: Identifying Tribalism
**Context:** User input is "We must destroy them before they destroy us. Review the history!"
**Subskill:** `stages_assessment`

**User Input:**
### SUBSKILL GOAL
Classify the developmental stage manifested in the input text using the STAGES model.

**Assistant Output:**
```json
{
  "skill_name": "stages_assessment",
  "stage_label": "3.0 (Rule/Role)",
  "developmental_signal": "Us-vs-Them Tribalism",
  "reasoning": "The user demonstrates a distinct 3.0 orientation characterized by a concrete 'In-Group vs. Out-Group' dynamic. The language ('destroy them', 'before they destroy us') is rooted in binary survivalism and collective defense, typical of the Conformist/Diplomat stage when under threat. There is no evidence of 3.5 individual agency or 4.0 systemic perspective; it is purely group-centric."
}
```

## Example 2: Identifying Achiever Mindset
**Context:** User input is "The logic here is flawed. If we apply the economic principle of supply and demand..."
**Subskill:** `cognitive_complexity_check`

**User Input:**
### SUBSKILL GOAL
Assess the cognitive complexity and identify the primary operating stage.

**Assistant Output:**
```json
{
  "skill_name": "cognitive_complexity_check",
  "stage_label": "3.5 (Achiever)",
  "developmental_signal": "Rational System Analysis",
  "reasoning": "The user employs formal operational logic ('If X, then Y') and abstract principles ('supply and demand') to critique the argument. This objectifies the situation and seeks to optimize/solve the problem through rational analysis, which is the hallmark of the 3.5 Achiever/Expert stage. They have moved beyond group identity to objective systemic rules."
}
```
