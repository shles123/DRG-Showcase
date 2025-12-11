---
required_fields:
  - input_text
  - context
  - psy_analysis
  - psy_nudge
  - draft_generator
  - draft_finalizer
---
# Explanation
The DRAFT_CRITIQUE node performs a final red-team evaluation of the finished draft response. It assesses alignment with the context, psychological frame, and nudge logic, and identifies any last-mile issues—tone mismatches, rhetorical inconsistencies, factual errors, or weaker-than-necessary phrasings. Like other critique nodes, it uses recursive questioning and AI-aware sensitivity to catch the kinds of errors human editors might miss in auto-generated outputs. Its feedback closes the loop, ensuring the final response remains effective, developmentally appropriate, and psychologically attuned.

# Aggregator Task
Merge all draft_critique subskill outputs into a single release verdict by averaging their quality assessments, combining repeated issues, and unifying their mandatory fixes

# Aggregator Output
Provide consolidated feedback on response quality and recommendations for improvement
