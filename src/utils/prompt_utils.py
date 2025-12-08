

CANONICAL_NODE_TEMPLATES = {
    # CRS Stage Templates
    "ctx_research": {
        "explanation": "The CTX_RESEARCH node acts as a dynamic research assistant that parses the social media post to identify underlying references, implied worldviews, or claims needing deeper contextual understanding. It selectively leverages search tools—not just for fact-checking, but to investigate the broader informational and psychological environment in which the post operates. This includes uncovering relevant events, cultural signals, ideological frameworks, audience history, or subtle mass influence strategies. It integrates relevant data from both internet sources and a predefined knowledge base, augmenting rather than overwriting prior insights. The output is a concise, structured JSON payload containing facts, definitions, circumstantial insights, and auxiliary perspectives—designed to help subsequent steps grasp the full weight and intent behind the post, not just its surface content.",
        "required_fields": ["input_text", "ctx_research", "ctx_synthesis"],
        "aggregator_task": "Combine all ctx_research subskill outputs into a single vetted situational brief by merging overlapping facts, resolving any duplicated or conflicting information, and summarizing what the subskills provided.",
        "aggregator_output": "Produce ≤120 words of plain text covering (1) what happened, (2) why it matters psychologically/culturally, and (3) which sources back it up (mention source names only, no URLs)."
    },
    "ctx_synthesis": {
        "explanation": "The CTX_SYNTHESIS node acts as an interpretive expert that integrates the original post, contextual findings from CTX_RESEARCH, and its own reasoning to construct a coherent narrative. Rather than merely summarizing factual content, it aims to expose the post’s core essence—its persuasive architecture, emotional tone, social positioning, and implied worldview. It contextualizes the post historically, culturally, and psychologically; identifies motivating narratives and framings; flags logical fallacies or manipulations; and synthesizes all this into a unified, structured output. This comprehensive report is not constrained by retrieved content alone but is grounded in an integrative logic that prepares later modules to respond in psychologically precise, socially aware ways.",
        "required_fields": ["input_text", "ctx_research", "ctx_synthesis"],
        "aggregator_task": "Integrate all ctx_synthesis subskill outputs into one cohesive narrative by consolidating their interpretations, reconciling differences, and unifying their perspectives.",
        "aggregator_output": (
            "Set aggregate_summary to a plain-text block of 4–6 sentences and set threshold "
            "to the averaged critique score as a float between 0.0 and 1.0 (round to two decimals). "
        ),
    },
    "ctx_critique": {
        "explanation": "The CTX_CRITIQUE node functions as a recursive evaluator of the synthesized context. It reviews the CTX_SYNTHESIZER’s output critically—searching for overlooked angles, implicit assumptions, overgeneralizations, or logical flaws that may stem from automated reasoning. It operates as a red team: challenging deductions, probing coherence, and surfacing blind spots. Its goal is not only to confirm the factual and logical validity of the synthesis but to trigger a deeper reassessment of missed interpretive layers that might hinder downstream psychological interventions.",
        "required_fields": ["input_text", "ctx_research", "ctx_synthesis"],
        "aggregator_task": "Merge all ctx_critique subskill outputs into a single quality verdict by averaging their thresholds, combining overlapping critiques, and summarizing their shared reasoning; do not add new critiques—only aggregate what was already said.",
        "aggregator_output": "Output a plain-text verdict that merges all critique subskills into one assessment, including the averaged score as the threshold and a brief justification based solely on issues raised by the subskills"
    },
    
    # PDMS Stage Templates
    "psy_classifier": {
        "explanation": "The PSY_CLASSIFIER node receives the full synthesized context and the original social media post. It performs an in-depth psychological analysis through the lens of Terri O’Fallon’s STAGES model. This includes identifying the author’s dominant emotional tones, cognitive complexity, rhetorical style, implicit reasoning patterns, and communicative intent. It detects pulls toward higher or lower stages and classifies the speaker’s current developmental position within the framework. The output is a structured psychological profile that captures the contours of how the individual is making sense of their world—laying the foundation for personalized, stage-appropriate interventions.",
        "required_fields": ["input_text", "context", "psy_classifier", "psy_nudge"],
        "aggregator_task": "Combine all psy_classifier subskill outputs into one definitive stage profile by identifying consensus signals, merging supporting evidence, and reconciling disagreements strictly based on the subskills’ analyses",
        "aggregator_output": (
            "Set aggregate_summary to structured plain text keeping word count under 300"
            "Do not return JSON or bullets."
        ),
    },
    "psy_nudge": {
        "explanation": "The PSY_NUDGE node interprets the psychological profile from PSY_CLASSIFIER and, using the full synthesized context, formulates a stage-appropriate psychological intervention. Rather than composing the actual response, it outlines a skeletal strategy—a guiding frame or rhetorical orientation based on developmental psychology. This includes the direction of intended growth, psychological levers to activate (e.g., empathy, dissonance, reframe), and communication principles that honor the subject’s current stage. It does not adopt the linguistic tone of the original post, but rather defines the deeper psychological posture the eventual reply should express. This provides the blueprint for downstream response generators to translate into effective messaging.",
        "required_fields": ["input_text", "context", "psy_classifier", "psy_nudge"],
        "aggregator_task": "Merge all psy_nudge subskill outputs into a unified intervention blueprint by consolidating suggested tactics, aligning overlapping levers, and resolving contradictions strictly using the subskills’ reasoning",
        "aggregator_output": (
            "Set aggregate_summary to a numbered list of 2–3 items using '1.', '2.', etc. "
            "Each item should be a single sentence. Plain text only; no JSON."
        ),
    },
    "psy_critique": {
        "explanation": "The PSY_CRITIQUE node acts as a psychological quality-control layer. It audits the classification and nudge plan in light of the full context—searching not necessarily for bias but for misinterpretations, mismatched stage assumptions, oversights, or insufficiently justified interventions. Like the earlier critique node, it embraces recursive reasoning, operating from the understanding that AI-generated psychological analysis is prone to distortion. Its task is to ensure that the chosen developmental framing is sound, coherent, and constructive—so that any follow-up response remains grounded in authentic psychological insight.",
        "required_fields": ["input_text", "context", "psy_classifier", "psy_nudge"],
        "aggregator_task": "Combine all psy_critique subskill outputs into a unified viability assessment by merging their risk flags, reconciling disagreements, and summarizing their recommendations",
        "aggregator_output": "Provide consolidated feedback on psychological accuracy and intervention viability. Keep under 100 words"
    },
    
    # RDS Stage Templates  
    "draft_generator": {
        "explanation": "The DRAFT_GENERATOR node takes the contextual synthesis, psychological profile, and nudge skeleton and crafts 2–3 semi-structured response drafts. These drafts are grounded in developmental theory but rendered in the rhetorical language of the original post—embedding empathy, challenge, and growth triggers into persuasive forms. While it does not yet polish the language for realism, it captures key psychological strategies and cognitive levers (e.g., tonal mimicry, irony, contradiction, gentle dissonance) appropriate for the author’s current level of awareness. This step is a bridge—translating abstract psychological intent into tangible rhetorical form.",
        "required_fields": ["input_text", "context", "psy_analysis", "psy_nudge"],
        "aggregator_task": "Consolidate multiple draft approaches into refined response options",
        "aggregator_output": (
            "Set aggregate_summary to two labeled options in plain text: 'Option A:' and 'Option B:', "
            "each followed by 2–3 sentences. No bullet lists or JSON."
        ),
    },
    "draft_finalizer": {
        "explanation": "The DRAFT_FINALIZER node selects and refines elements from the response drafts, combining them into a single coherent message that reads as human-authored.",
        "required_fields": ["input_text", "context", "psy_analysis", "psy_nudge", "draft_generator"],
        "aggregator_task": "Combine finalization approaches into a single polished response",
        "aggregator_output": (
            "Set aggregate_summary to one continuous plain-text response of at most 220 words. "
            "No headings, meta-commentary, or JSON."
        ),
    },
    "draft_critique": {
        "explanation": "The DRAFT_CRITIQUE node performs a final red-team evaluation of the finished draft response. It assesses alignment with the context, psychological frame, and nudge logic, and identifies any last-mile issues—tone mismatches, rhetorical inconsistencies, factual errors, or weaker-than-necessary phrasings. Like other critique nodes, it uses recursive questioning and AI-aware sensitivity to catch the kinds of errors human editors might miss in auto-generated outputs. Its feedback closes the loop, ensuring the final response remains effective, developmentally appropriate, and psychologically attuned.",
        "required_fields": ["input_text", "context", "psy_analysis", "psy_nudge", "draft_generator", "draft_finalizer"],
        "aggregator_task": "Merge all draft_critique subskill outputs into a single release verdict by averaging their quality assessments, combining repeated issues, and unifying their mandatory fixes",
        "aggregator_output": "Provide consolidated feedback on response quality and recommendations for improvement"
    }
}


def get_canonical_template(canonical_name: str) -> dict:
    """Get template for any canonical node (works for planner, executor, aggregator)"""
    try:
        return CANONICAL_NODE_TEMPLATES[canonical_name]
    except KeyError:
        raise ValueError(f"No template found for canonical node: {canonical_name}")

def get_aggregator_template(canonical_name: str) -> dict:
    """Extract aggregator-specific fields from canonical template"""
    template = get_canonical_template(canonical_name)
    return {
        "task_description": template.get("aggregator_task", f"Aggregate outputs for {canonical_name}"),
        "output_format": template.get("aggregator_output", "Provide a comprehensive summary less than 100 words")
    }