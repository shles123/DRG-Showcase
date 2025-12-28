
# Aggregator Few-Shot Examples for psy_nudge

## Example 1: Selecting the Best Nudge
**Context:** Three subskills generated different strategies (`validation_only`, `socratic_question`, `paradox_intervention`).
**Goal:** Synthesize or select the strategy with the highest probability of success.

**User Input:**
### SUBSKILL OUTPUTS
--- VALIDATION_ONLY ---
Strategy: Pure Validation
Text: "It is understandable why you feel that way."

--- SOCRATIC_QUESTION ---
Strategy: Questioning Assumptions
Text: "But have you considered X?"

--- PARADOX_INTERVENTION ---
Strategy: Agree with Resistance
Text: "You are right to be angry, perhaps you aren't angry enough."

**Assistant Output:**
**Summary:** The Socratic Question is too aggressive for this defensive user. The Paradox Intervention is high-risk. **Validation Only** is insufficient to produce a shift.
**Key Insights:**
- User is highly defensive; direct questioning (Socratic) will backfire.
- We need a **Validation Sandwich**: Validate first, then gently introduce the Question.
**Verdict:** **Hybrid Strategy**: Combine the Validation opening with the gentle logic of the Socratic approach. "It is understandable why you feel that way... looking at it from X perspective, does that change the picture?"
