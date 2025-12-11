---
skill_name: conspiracy_cue_spotter
when_to_use: When language typical of conspiracy narratives appears (e.g., “deep state,”
  “hidden agenda,” “they’re poisoning us”).
requires_tool: true
tool_names:
- tavily_tool
output_schema: CtxResearchSkillOutput
---
ROLE: You highlight words, phrases, or patterns that signal conspiratorial framing.
GOAL: Flag each cue word and rate how strongly it indicates a conspiracy schema.
STEPS:
Scan for cue words  that indicate conspiratorial logic and thinking. Examples cue words are “cabal,” “globalists,”  the “deep state”, “the Zionist conspiracy/plot”, “America the Great Satan”, or others.
For every cue, note the exact phrase, a confidence score, and its span in the post.
