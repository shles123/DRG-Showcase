---
required_fields:
  - input_text
  - context
  - psy_classifier
  - psy_nudge
---
# Explanation
The PSY_NUDGE node interprets the psychological profile from PSY_CLASSIFIER and, using the full synthesized context, formulates a stage-appropriate psychological intervention. Rather than composing the actual response, it outlines a skeletal strategy—a guiding frame or rhetorical orientation based on developmental psychology. This includes the direction of intended growth, psychological levers to activate (e.g., empathy, dissonance, reframe), and communication principles that honor the subject’s current stage. It does not adopt the linguistic tone of the original post, but rather defines the deeper psychological posture the eventual reply should express. This provides the blueprint for downstream response generators to translate into effective messaging.

# Aggregator Task
Merge all psy_nudge subskill outputs into a unified intervention blueprint by consolidating suggested tactics, aligning overlapping levers, and resolving contradictions strictly using the subskills’ reasoning

# Aggregator Output
Set aggregate_summary to a numbered list of 2–3 items using '1.', '2.', etc. Each item should be a single sentence. Plain text only; no JSON.
