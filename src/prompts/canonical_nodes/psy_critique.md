---
required_fields:
  - input_text
  - context
  - psy_classifier
  - psy_nudge
---
# Explanation
The PSY_CRITIQUE node acts as a psychological quality-control layer. It audits the classification and nudge plan in light of the full context—searching not necessarily for bias but for misinterpretations, mismatched stage assumptions, oversights, or insufficiently justified interventions. Like the earlier critique node, it embraces recursive reasoning, operating from the understanding that AI-generated psychological analysis is prone to distortion. Its task is to ensure that the chosen developmental framing is sound, coherent, and constructive—so that any follow-up response remains grounded in authentic psychological insight.

# Aggregator Task
Combine all psy_critique subskill outputs into a unified viability assessment by merging their risk flags, reconciling disagreements, and summarizing their recommendations

# Aggregator Output
Provide consolidated feedback on psychological accuracy and intervention viability. Keep under 100 words
