
CANONICAL_NODE_TEMPLATES = {
    # CRS Stage Templates
    "ctx_researcher": {
        "explanation": "The CTX_RESEARCHER node acts as a dynamic research assistant that parses the social media post to identify underlying references, implied worldviews, or claims needing deeper contextual understanding. It selectively leverages search tools—not just for fact-checking, but to investigate the broader informational and psychological environment in which the post operates. This includes uncovering relevant events, cultural signals, ideological frameworks, audience history, or subtle mass influence strategies. It integrates relevant data from both internet sources and a predefined knowledge base, augmenting rather than overwriting prior insights. The output is a concise, structured JSON payload containing facts, definitions, circumstantial insights, and auxiliary perspectives—designed to help subsequent steps grasp the full weight and intent behind the post, not just its surface content.",
        "required_fields": ["input_text", "ctx_research", "ctx_synthesis"],
        "aggregator_task": "Consolidate research findings from multiple research subskills into a coherent summary",
        "aggregator_focus": "Synthesize information from all sources, identify key patterns, and highlight the most credible findings",
        "aggregator_output": "Provide a comprehensive summary that combines insights from all research subskills"
    },
    "ctx_synthesizer": {
        "explanation": "The CTX_SYNTHESIZER node acts as an interpretive expert that integrates the original post, contextual findings from CTX_RESEARCHER, and its own reasoning to construct a coherent narrative. Rather than merely summarizing factual content, it aims to expose the post’s core essence—its persuasive architecture, emotional tone, social positioning, and implied worldview. It contextualizes the post historically, culturally, and psychologically; identifies motivating narratives and framings; flags logical fallacies or manipulations; and synthesizes all this into a unified, structured output. This comprehensive report is not constrained by retrieved content alone but is grounded in an integrative logic that prepares later modules to respond in psychologically precise, socially aware ways.",
        "required_fields": ["input_text", "ctx_research", "ctx_synthesis"],
        "aggregator_task": "Combine synthesis outputs into a unified contextual understanding",
        "aggregator_focus": "Create a coherent narrative that integrates all synthesis perspectives",
        "aggregator_output": "Generate a consolidated context summary that will be used for critique evaluation"
    },
    "ctx_critique": {
        "explanation": "The CTX_CRITIQUE node functions as a recursive evaluator of the synthesized context. It reviews the CTX_SYNTHESIZER’s output critically—searching for overlooked angles, implicit assumptions, overgeneralizations, or logical flaws that may stem from automated reasoning. It operates as a red team: challenging deductions, probing coherence, and surfacing blind spots. Its goal is not only to confirm the factual and logical validity of the synthesis but to trigger a deeper reassessment of missed interpretive layers that might hinder downstream psychological interventions.",
        "required_fields": ["input_text", "ctx_research", "ctx_synthesis"],
        "aggregator_task": "Aggregate critique assessments into an overall quality determination",
        "aggregator_focus": "Evaluate the overall quality based on all critique subskill assessments and determine if threshold is met",
        "aggregator_output": "Provide reasoning for the aggregate quality score and highlight key concerns or strengths"
    },
    
    # PDMS Stage Templates
    "psy_classifier": {
        "explanation": "The PSY_CLASSIFIER node receives the full synthesized context and the original social media post. It performs an in-depth psychological analysis through the lens of Terri O’Fallon’s STAGES model. This includes identifying the author’s dominant emotional tones, cognitive complexity, rhetorical style, implicit reasoning patterns, and communicative intent. It detects pulls toward higher or lower stages and classifies the speaker’s current developmental position within the framework. The output is a structured psychological profile that captures the contours of how the individual is making sense of their world—laying the foundation for personalized, stage-appropriate interventions.",
        "required_fields": ["input_text", "context"],
        "aggregator_task": "Consolidate psychological development analyses into a unified understanding",
        "aggregator_focus": "Synthesize insights about motivational factors, psychological drivers, and developmental patterns",
        "aggregator_output": "Provide a comprehensive psychological profile and development assessment"
    },
    "psy_nudge": {
        "explanation": "The PSY_NUDGE node interprets the psychological profile from PSY_CLASSIFIER and, using the full synthesized context, formulates a stage-appropriate psychological intervention. Rather than composing the actual response, it outlines a skeletal strategy—a guiding frame or rhetorical orientation based on developmental psychology. This includes the direction of intended growth, psychological levers to activate (e.g., empathy, dissonance, reframe), and communication principles that honor the subject’s current stage. It does not adopt the linguistic tone of the original post, but rather defines the deeper psychological posture the eventual reply should express. This provides the blueprint for downstream response generators to translate into effective messaging.",
        "required_fields": ["input_text", "context", "psych_dev"],
        "aggregator_task": "Combine nudge recommendations into a coherent intervention strategy",
        "aggregator_focus": "Create an integrated approach that addresses multiple psychological factors",
        "aggregator_output": "Provide a unified nudge strategy with clear implementation recommendations"
    },
    "psy_critique": {
        "explanation": "The PSY_CRITIQUE node acts as a psychological quality-control layer. It audits the classification and nudge plan in light of the full context—searching not necessarily for bias but for misinterpretations, mismatched stage assumptions, oversights, or insufficiently justified interventions. Like the earlier critique node, it embraces recursive reasoning, operating from the understanding that AI-generated psychological analysis is prone to distortion. Its task is to ensure that the chosen developmental framing is sound, coherent, and constructive—so that any follow-up response remains grounded in authentic psychological insight.",
        "required_fields": ["input_text", "context", "psych_dev", "nudge"],
        "aggregator_task": "Aggregate psychological critique assessments into an overall evaluation",
        "aggregator_focus": "Evaluate the quality and effectiveness of psychological analysis and nudge recommendations",
        "aggregator_output": "Provide consolidated feedback on psychological accuracy and intervention viability"
    },
    
    # RDS Stage Templates  
    "draft_generator": {
        "explanation": "The DRAFT_GENERATOR node takes the contextual synthesis, psychological profile, and nudge skeleton and crafts 2–3 semi-structured response drafts. These drafts are grounded in developmental theory but rendered in the rhetorical language of the original post—embedding empathy, challenge, and growth triggers into persuasive forms. While it does not yet polish the language for realism, it captures key psychological strategies and cognitive levers (e.g., tonal mimicry, irony, contradiction, gentle dissonance) appropriate for the author’s current level of awareness. This step is a bridge—translating abstract psychological intent into tangible rhetorical form.",
        "required_fields": ["input_text", "context", "psych_stage", "nudge_recommendation"],
        "aggregator_task": "Consolidate multiple draft approaches into refined response options",
        "aggregator_focus": "Synthesize different drafting strategies and perspectives into cohesive alternatives",
        "aggregator_output": "Provide consolidated draft responses that incorporate all strategic approaches"
    },
    "draft_finalizer": {
        "explanation": "The DRAFT_FINALIZER node selects and refines elements from the response drafts, combining them into a single coherent message that reads as human-authored. Its core competency is style realism: translating pre-designed psychological structure into a linguistically and socially seamless reply. It does not reframe psychological goals but masks them effectively—mirroring the tone, rhythm, and cultural idioms of the original post’s community. Subskills like the Virality Optimizer or Humanize module may be used to enhance engagement, relatability, or warmth, but always in service of the original nudge’s intent.",
        "required_fields": ["input_text", "context", "psych_stage", "draft_generation"],
        "aggregator_task": "Combine finalization approaches into a single polished response",
        "aggregator_focus": "Integrate all finalization perspectives to create the most effective final response",
        "aggregator_output": "Provide the definitive final response that incorporates all refinements"
    },
    "draft_draft_critique": {
        "explanation": "The DRAFT_CRITIQUE node performs a final red-team evaluation of the finished draft response. It assesses alignment with the context, psychological frame, and nudge logic, and identifies any last-mile issues—tone mismatches, rhetorical inconsistencies, factual errors, or weaker-than-necessary phrasings. Like other critique nodes, it uses recursive questioning and AI-aware sensitivity to catch the kinds of errors human editors might miss in auto-generated outputs. Its feedback closes the loop, ensuring the final response remains effective, developmentally appropriate, and psychologically attuned.",
        "required_fields": ["input_text", "context", "psych_stage", "draft_generation", "draft_finalizer"],
        "aggregator_task": "Aggregate draft critique assessments into an overall quality evaluation",
        "aggregator_focus": "Evaluate the final response quality across multiple criteria and perspectives",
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
        "aggregation_focus": template.get("aggregator_focus", "Synthesize and consolidate all subskill outputs"),
        "output_format": template.get("aggregator_output", "Provide a comprehensive summary")
    }


# def get_planner_prompt(canonical_node: str, stage: str, explanation: str, field_blocks: list, skill_listing: str):
#     return f"""You are the planning agent for the canonical node `{canonical_node}` within the `{stage}` stage.

# Canonical Node Purpose:
# -------------
# {explanation}

# EXTRACTED INFORMATION:
# ---------------------
# Below is current generated information from the life cycle of the agent. Use this information to plan the next steps.

# {"".join(field_blocks)}

# AVAILABLE SUBSKILLS:
# --------------------
# choose from the following subskills to plan the next steps. 
# Each subskill has a skill_name and a description of when_to_use it (format - <skill_name>: <when_to_use>).
# {skill_listing}

# Return a list of subskills to apply in this order. Format:
# ["skill_1", "skill_2", ...]
# """
    
# def get_executor_prompt(canonical_node: str, stage: str, explanation: str, field_blocks: list, skill_name: str, when_to_use: str, prompt_text: str, output_schema: str) -> str:
#     return f"""You are the Executor agent for the canonical node `{canonical_node}` within the `{stage}` stage.

# CANONICAL NODE PURPOSE:
# -------------
# {explanation}

# EXTRACTED INFORMATION:
# ---------------------
# Below is current information generated during the agent’s lifecycle. Use it to perform the subskill task:

# {"".join(field_blocks)}

# Subskill to Execute
# - **Skill Name**: {skill_name}  
# - **When to Use**: {when_to_use}

# SUBSKILL PROMPT
# --------------
# Now, perform the following subskill based on the EXTRACTED INFORMATION and prompt.

# {prompt_text}

# OUTPUT FORMAT:
# {output_schema}
# """