#### EXAMPLE 1 (FORMAT REFERENCE ONLY - DO NOT COPY CONTENT)
**Input:** "The government is hiding the truth about the water supply. They are putting chemicals in it to make us docile."

**Output:**
```json
{
  "selected_subskills": [
    {
      "skill_name": "conspiracy_cue_spotter",
      "justification": "The input contains classic conspiracy language: 'government is hiding the truth' and 'putting chemicals in it to make us docile.' This matches the when_to_use criteria for conspiracy_cue_spotter which triggers on phrases like 'hidden agenda' and 'they're poisoning us.'"
    },
    {
      "skill_name": "claim_verification_search",
      "justification": "The claim that 'chemicals in the water make us docile' is a specific factual assertion requiring verification. This matches claim_verification_search which is used 'when the post contains strong claims that require factual validation.'"
    }
  ]
}
```

#### EXAMPLE 2 (FORMAT REFERENCE ONLY - DO NOT COPY CONTENT)
**Input:** "I feel so angry when I see what they are doing to our children. It's a tragedy."

**Output:**
```json
{
  "selected_subskills": [
    {
      "skill_name": "emotional_context_search",
      "justification": "The phrase 'I feel so angry' and 'It's a tragedy' express strong emotional distress tied to a perceived harm. This matches emotional_context_search which is used 'when the post expresses strong emotions tied to specific individuals or events.'"
    },
    {
      "skill_name": "cultural_signal_analysis",
      "justification": "The phrase 'our children' signals group identity and protective instincts that may require cultural context. This matches cultural_signal_analysis which is used 'when the post references cultural symbols or practices.'"
    }
  ]
}
```

> ⚠️ **IMPORTANT:** Your justifications must quote the ACTUAL input text and explain how it matches the skill's `when_to_use` criteria.