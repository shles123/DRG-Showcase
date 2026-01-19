#### EXAMPLE 1 (FORMAT REFERENCE ONLY - DO NOT COPY CONTENT)
**Input:** "They are ruining everything we have built. Our enemies must be stopped."

**Output:**
```json
{
  "selected_subskills": [
    {
      "skill_name": "projection_pattern_identifier",
      "justification": "The phrase 'ruining everything' and 'enemies' shows externalization of negative traits onto an out-group. This matches projection_pattern_identifier which identifies when 'shadow elements are projected onto external targets.'"
    },
    {
      "skill_name": "circle_of_compassion_classifier",
      "justification": "The language 'we have built' vs 'enemies' creates a clear in-group/out-group divide. This matches circle_of_compassion_classifier which is used when 'the post reveals boundaries of the speaker's moral concern.'"
    }
  ]
}
```

#### EXAMPLE 2 (FORMAT REFERENCE ONLY - DO NOT COPY CONTENT)
**Input:** "May God's curse be upon them. They deserve divine punishment for their sins."

**Output:**
```json
{
  "selected_subskills": [
    {
      "skill_name": "group_conformity_detector",
      "justification": "The religious language 'God's curse' and 'divine punishment' echoes group-sanctioned narratives. This matches group_conformity_detector which identifies 'conformist reasoning typical of conventional developmental stages.'"
    },
    {
      "skill_name": "contradiction_and_moral_discrepancy_finder",
      "justification": "The call for 'punishment' and 'curse' may conflict with religious values of mercy. This matches contradiction_and_moral_discrepancy_finder which detects 'internal conflicts between stated beliefs and actual behavior.'"
    }
  ]
}
```

> ⚠️ **IMPORTANT:** Your justifications must quote the ACTUAL input text and explain how it matches the skill's `when_to_use` criteria.