from typing import Optional, List, Dict, Type
from pydantic import BaseModel
from schemas.structures import (
    ResearchDiscoverySchema,
    ContextualBriefSchema,
    ContextCritiqueSchema,
    CognitiveProfileSchema,
    InterventionStrategySchema,
    CritiquePsychAnalysisSchema,
    DraftCompositionSchema,
    FinalPolishSchema,
    CritiqueResponseSchema,
)


class NodeConfig(BaseModel):
    """Configuration for a single canonical node"""
    expert_name: str
    phase: str
    required_fields: List[str]
    output_schema: Type[BaseModel]
    output_field: str
    description: str = ""
    tools: List[str] = []


# NOTE: Central configuration for all canonical nodes
NODE_CONFIGS: Dict[str, NodeConfig] = {

    # --- CRP Stage (Contextual Research & Synthesis) ---
    "crp_researcher": NodeConfig(
        expert_name="crp_researcher",
        phase="crp",
        required_fields=["input_text", "crp_research", "crp_synthesis"],
        output_schema=ResearchDiscoverySchema,
        output_field="crp_research",
        description="Dynamic research assistant that identifies references and worldviews",
        tools=["tavily_tool"]
    ),
    "crp_synthesizer": NodeConfig(
        expert_name="crp_synthesizer",
        phase="crp",
        required_fields=["input_text", "crp_research", "crp_synthesis"],
        output_schema=ContextualBriefSchema,
        output_field="crp_synthesis",
        description="Synthesizes research findings into coherent context"
    ),
    "crp_critiquer": NodeConfig(
        expert_name="crp_critiquer",
        phase="crp",
        required_fields=["input_text", "crp_research", "crp_synthesis"],
        output_schema=ContextCritiqueSchema,
        output_field="crp_critique",
        description="Critiques synthesized context for quality and completeness"
    ),
    
    # --- PDMP Stage (Psychological Development Mapping) ---
    "pdmp_classifier": NodeConfig(
        expert_name="pdmp_classifier",
        phase="pdmp",
        required_fields=["input_text", "context", "pdmp_classifier", "pdmp_nudge"],
        output_schema=CognitiveProfileSchema,
        output_field="pdmp_classifier",
        description="Classifies psychological developmental stage using STAGES model"
    ),
    "pdmp_nudger": NodeConfig(
        expert_name="pdmp_nudger",
        phase="pdmp",
        required_fields=["input_text", "context", "pdmp_classifier", "pdmp_nudge"],
        output_schema=InterventionStrategySchema,
        output_field="pdmp_nudge",
        description="Generates stage-appropriate psychological nudge strategies"
    ),
    "pdmp_critiquer": NodeConfig(
        expert_name="pdmp_critiquer",
        phase="pdmp",
        required_fields=["input_text", "context", "pdmp_classifier", "pdmp_nudge"],
        output_schema=CritiquePsychAnalysisSchema,
        output_field="pdmp_critique",
        description="Critiques nudge strategies for effectiveness and appropriateness"
    ),
    
    # --- RDS Stage (Response Drafting System) ---
    "rgp_generator": NodeConfig(
        expert_name="rgp_generator",
        phase="rgp",
        required_fields=["input_text", "context", "psy_analysis", "nudge_strategy", "rgp_drafts", "rgp_finalized"],
        output_schema=DraftCompositionSchema,
        output_field="rgp_drafts",
        description="Crafts organic, spontaneous social media response drafts"
    ),
    "rgp_finalizer": NodeConfig(
        expert_name="rgp_finalizer",
        phase="rgp",
        required_fields=["input_text", "context", "pdmp_analysis", "rgp_drafts", "rgp_finalized"],
        output_schema=FinalPolishSchema,
        output_field="rgp_finalized",
        description="Polishes and finalizes selected draft responses"
    ),
    "rgp_critiquer": NodeConfig(
        expert_name="rgp_critiquer",
        phase="rgp", 
        required_fields=["input_text", "context", "psy_analysis", "nudge_strategy", "rgp_drafts", "rgp_finalized"],
        output_schema=CritiqueResponseSchema,
        output_field="rgp_critique",
        description="Critiques finalized drafts for quality and alignment"
    ),
}

def get_node_config(expert: str) -> NodeConfig:
    """
    Get the configuration metadata for a specific canonical node.
    """

    if expert not in NODE_CONFIGS:
        raise ValueError(f"Unknown expert: {expert}")
    return NODE_CONFIGS[expert]


def get_required_fields(expert: str) -> List[str]:
    """
    Get the list of required state fields for a node's Planner context.
    """

    config = get_node_config(expert)
    return config.required_fields


def get_output_schema(expert: str) -> Type[BaseModel]:
    """
    Get the Pydantic output schema for a node's Executor validation.
    """

    config = get_node_config(expert)
    return config.output_schema


def get_node_tools(expert: str) -> List[str]:
    """
    Get the list of tools available to a node.
    """
    config = get_node_config(expert)
    return config.tools





