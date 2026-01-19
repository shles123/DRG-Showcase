#### EXAMPLE 1 (FORMAT REFERENCE ONLY - DO NOT COPY CONTENT)
**Input:** "They are destroying our country and our way of life. We must fight back before it's too late."

**Output:**
```json
{
  "selected_subskills": [
    {
      "skill_name": "cognitive_reframing",
      "justification": "The phrase 'destroying our country' and 'fight back' shows binary us vs. them thinking. This matches cognitive_reframing which 'introduces alternative framings to unhelpful cognitive patterns.'"
    },
    {
      "skill_name": "empathy_activation",
      "justification": "The language 'they are destroying' dehumanizes the out-group. This matches empathy_activation which is used to 'foster compassion through shared human experiences.'"
    }
  ]
}
```

#### EXAMPLE 2 (FORMAT REFERENCE ONLY - DO NOT COPY CONTENT)
**Input:** "May God curse them for what they have done. They deserve divine punishment."

**Output:**
```json
{
  "selected_subskills": [
    {
      "skill_name": "reframe_vengeance_as_strength",
      "justification": "The call for 'divine punishment' and 'curse' indicates desire for revenge. This matches reframe_vengeance_as_strength which 'reframes true strength as transcending vengeance.'"
    },
    {
      "skill_name": "systemic_perspective_shift",
      "justification": "The framing implies simple victim/villain dynamic. This matches systemic_perspective_shift which 'encourages awareness of systemic factors beyond individual blame.'"
    }
  ]
}
```

> ⚠️ **IMPORTANT:** Your justifications must quote the ACTUAL input text and explain how it matches the skill's `when_to_use` criteria.