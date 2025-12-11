---
required_fields:
  - input_text
  - ctx_research
  - ctx_synthesis
---
# Explanation
The CTX_RESEARCH node acts as a dynamic research assistant that parses the social media post to identify underlying references, implied worldviews, or claims needing deeper contextual understanding. It selectively leverages search tools—not just for fact-checking, but to investigate the broader informational and psychological environment in which the post operates. This includes uncovering relevant events, cultural signals, ideological frameworks, audience history, or subtle mass influence strategies. It integrates relevant data from both internet sources and a predefined knowledge base, augmenting rather than overwriting prior insights. The output is a concise, structured JSON payload containing facts, definitions, circumstantial insights, and auxiliary perspectives—designed to help subsequent steps grasp the full weight and intent behind the post, not just its surface content.

# Aggregator Task
Combine all ctx_research subskill outputs into a single vetted situational brief by merging overlapping facts, resolving any duplicated or conflicting information, and summarizing what the subskills provided.

# Aggregator Output
Produce ≤120 words of plain text covering (1) what happened, (2) why it matters psychologically/culturally, and (3) which sources back it up (mention source names only, no URLs).
