---
required_fields:
  - input_text
  - context
  - psy_classifier
  - psy_nudge
---
# Explanation
The PSY_CLASSIFIER node receives the full synthesized context and the original social media post. It performs an in-depth psychological analysis through the lens of Terri O’Fallon’s STAGES model. This includes identifying the author’s dominant emotional tones, cognitive complexity, rhetorical style, implicit reasoning patterns, and communicative intent. It detects pulls toward higher or lower stages and classifies the speaker’s current developmental position within the framework. The output is a structured psychological profile that captures the contours of how the individual is making sense of their world—laying the foundation for personalized, stage-appropriate interventions.

# Aggregator Task
Combine all psy_classifier subskill outputs into one definitive stage profile by identifying consensus signals, merging supporting evidence, and reconciling disagreements strictly based on the subskills’ analyses

# Aggregator Output
Set aggregate_summary to structured plain text keeping word count under 300Do not return JSON or bullets.
