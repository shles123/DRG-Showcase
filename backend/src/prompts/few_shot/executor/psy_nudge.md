
# Executor Few-Shot Examples for psy_nudge

## Example 1: Bridging 3.0 to 3.5
**Context:** User is Stage 3.0 (Tribal). Goal is to nudge to 3.5 (Rational/Multi-perspective).
**Subskill:** `complexity_bridge`

**User Input:**
### SUBSKILL GOAL
Generate a nudge strategy to move the user from Tribal Defense (3.0) to Rational Consideration (3.5).

**Assistant Output:**
```json
{
  "skill_name": "complexity_bridge",
  "nudge_strategy": "Validation + Third Perspective",
  "target_psychological_shift": "3.0 -> 3.5",
  "addressed_issue": "Binary 'Good vs Evil' framing",
  "nudge_text": "I hear you, and it makes sense why you'd feel protective given that history (Validation). However, if we look at the trade agreements from 1990, the economic data adds a layer that isn't just about 'us vs them'—it suggests both sides were reacting to market pressure. Does that shift how we see the motive?"
}
```

## Example 2: Stabilizing 2.0 Impulsive
**Context:** User is Stage 2.0 (Impulsive/Angry). Goal is to stabilize at 3.0 (Rules/Fairness).
**Subskill:** `fairness_appeal`

**User Input:**
### SUBSKILL GOAL
De-escalate impulsive aggression by appealing to fairness and rules.

**Assistant Output:**
```json
{
  "skill_name": "fairness_appeal",
  "nudge_strategy": "Appeal to Universal Rules",
  "target_psychological_shift": "2.0 -> 3.0",
  "addressed_issue": "Uncontrolled ad hominem attacks",
  "nudge_text": "Hold on, attacking the person doesn't prove the point. If we want a fair playing field, we have to stick to the facts of the argument. That's the only way to facilitate a real debate."
}
```
