
# Planner Few-Shot Examples

## Example 1: Context Synthesis Planning
**Context:** Analyzing a post about Syrian Druze burning an Israeli flag.
**Goal:** Select subskills to deconstruct the narrative and context.

**User Input:**
### CURRENT AGENT STATE
... [Post about Syrian Druze burning flag] ...
### AVAILABLE SUBSKILLS
... [List of subskills] ...

**Assistant Output:**
```json
{
  "selected_subskills": [
    {
      "skill_name": "narrative_framing_analysis",
      "justification": "The post presents a clear narrative about Syrian Druze hatred for Israel and foreign interference, which needs to be analyzed for its framing and potential to obscure complex geopolitical realities. This will expose the core narrative the post is trying to push."
    },
    {
      "skill_name": "logical_fallacy_identification",
      "justification": "The post directly mentions 'Mossad psyops' and attributes 'weak minded individuals' aligning with Israel, indicating potential conspiratorial thinking, ad hominem attacks, and other fallacies that need to be identified to deconstruct the manipulative rhetoric."
    },
    {
      "skill_name": "conflict_dynamics_mapping",
      "justification": "The post describes actions within an ongoing conflict (burning the Israeli flag, Israeli support for Druze militias). Understanding the motivations of different actors and the historical context of the Israeli-Druze relationship in the region is crucial for a comprehensive analysis of the conflict dynamics."
    }
  ]
}
```

## Example 2: Psychological Nudge Planning
**Context:** Selecting nudge strategies for a user exhibiting high "Tribalism" and "Fear" scores.
**Goal:** Choose interventions that de-escalate without triggering defensiveness.

**User Input:**
### CURRENT AGENT STATE
... [Psy profile: Stage 3.0 (Tribal), High Fear, High Us-vs-Them] ...

**Assistant Output:**
```json
{
  "selected_subskills": [
    {
      "skill_name": "validation_bridge",
      "justification": "The user is in a defensive tribal stance. Direct confrontation will backfire. We must first validate their underlying fear to lower resistance before introducing complexity."
    },
    {
      "skill_name": "complexity_expansion",
      "justification": "Once validated, we gently introduce a third perspective (e.g., historical nuance) to break the binary 'us-vs-them' frame without attacking their identity."
    }
  ]
}
```
