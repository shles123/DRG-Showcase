---
required_fields:
  - input_text
  - ctx_research
  - ctx_synthesis
---
# Explanation
The CTX_CRITIQUE node functions as a recursive evaluator of the synthesized context. It reviews the CTX_SYNTHESIZER’s output critically—searching for overlooked angles, implicit assumptions, overgeneralizations, or logical flaws that may stem from automated reasoning. It operates as a red team: challenging deductions, probing coherence, and surfacing blind spots. Its goal is not only to confirm the factual and logical validity of the synthesis but to trigger a deeper reassessment of missed interpretive layers that might hinder downstream psychological interventions.

# Aggregator Task
Merge all ctx_critique subskill outputs into a single quality verdict by averaging their thresholds, combining overlapping critiques, and summarizing their shared reasoning; do not add new critiques—only aggregate what was already said.

# Aggregator Output
Output a plain-text verdict that merges all critique subskills into one assessment, including the averaged score as the threshold and a brief justification based solely on issues raised by the subskills
