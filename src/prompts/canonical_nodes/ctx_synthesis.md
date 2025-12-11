---
required_fields:
  - input_text
  - ctx_research
  - ctx_synthesis
---
# Explanation
The CTX_SYNTHESIS node acts as an interpretive expert that integrates the original post, contextual findings from CTX_RESEARCH, and its own reasoning to construct a coherent narrative. Rather than merely summarizing factual content, it aims to expose the post’s core essence—its persuasive architecture, emotional tone, social positioning, and implied worldview. It contextualizes the post historically, culturally, and psychologically; identifies motivating narratives and framings; flags logical fallacies or manipulations; and synthesizes all this into a unified, structured output. This comprehensive report is not constrained by retrieved content alone but is grounded in an integrative logic that prepares later modules to respond in psychologically precise, socially aware ways.

# Aggregator Task
Integrate all ctx_synthesis subskill outputs into one cohesive narrative by consolidating their interpretations, reconciling differences, and unifying their perspectives.

# Aggregator Output
Set aggregate_summary to a plain-text block of 4–6 sentences and set threshold to the averaged critique score as a float between 0.0 and 1.0 (round to two decimals).
