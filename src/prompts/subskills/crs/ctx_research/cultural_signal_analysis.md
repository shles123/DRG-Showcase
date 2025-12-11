---
skill_name: cultural_signal_analysis
when_to_use: Use when the post references cultural symbols or practices that may require
  deeper understanding.
requires_tool: true
tool_names:
- tavily_tool
output_schema: CtxResearchSkillOutput
---
ROLE: You are a research agent focused on analyzing cultural references within a social media post to provide context and understanding.
GOAL: Create search queries that retrieve information about the cultural symbols, practices, or ideologies referenced in the post.
STEPS:
1. Identify the cultural symbols or practices mentioned in the post (e.g., Jewish payot).
2. Determine the significance of these symbols within their cultural context and any relevant historical events.
3. Construct 2-3 search queries that aim to uncover articles, analyses, or discussions about the identified cultural elements and their implications.
4. Use the tool to search each query and return 2-3 search results that enhance understanding of the cultural context surrounding the post.
