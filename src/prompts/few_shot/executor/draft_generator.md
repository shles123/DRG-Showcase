
# Executor Few-Shot Examples for draft_generator

## Example 1: Socratic Style Tweet
**Context:** Generating a draft response using Socratic questioning.
**Subskill:** `socratic_response_gen`

**User Input:**
### SUBSKILL GOAL
Draft a response that uses Socratic questioning to challenge the user's certainty.

**Assistant Output:**
```json
{
  "skill_name": "socratic_response_gen",
  "draft_content": "That's a strong claim. If we assume that is true, how do we account for the 2023 report that contradicts it? Would that imply the data is wrong, or that there's a missing variable we haven't considered?",
  "feedback": "ensure tone remains curious, not condescending"
}
```

## Example 2: Empathetic Bridge
**Context:** Generating a draft to lower emotional temperature.
**Subskill:** `empathy_bridge_gen`

**User Input:**
### SUBSKILL GOAL
Draft a response that validates the emotion before pivoting to logic.

**Assistant Output:**
```json
{
  "skill_name": "empathy_bridge_gen",
  "draft_content": "I can definitely see why this situation is frustrating. It feels like the goalposts keep moving. However, regarding the specific policy change...",
  "feedback": "Good use of 'I see why'; avoids 'I understand' which can sound patronizing."
}
```
