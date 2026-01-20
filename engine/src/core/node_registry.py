from typing import Optional, List, Dict, Type
from pydantic import BaseModel
from schemas.executor import (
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
from schemas.aggregator import (
    CrpResearchAggregatorSchema,
    CrpSynthesisAggregatorSchema,
    CrpCritiqueAggregatorSchema,
    PdmpClassifierAggregatorSchema,
    PdmpNudgeAggregatorSchema,
    PdmpCritiqueAggregatorSchema,
    RgpGeneratorAggregatorSchema,
    RgpFinalizerAggregatorSchema,
    RgpCritiqueAggregatorSchema,
)


class NodeConfig(BaseModel):
    """Configuration for a single canonical node"""
    expert_name: str
    phase: str
    required_fields: List[str]
    output_schema: Type[BaseModel]        # Executor output schema
    aggregator_schema: Type[BaseModel]    # Aggregator output schema
    output_field: str                     # State field for executor output
    aggregator_field: str                 # State field for aggregator output
    description: str = ""
    tools: List[str] = []


# NOTE: Central configuration for all canonical nodes
NODE_CONFIGS: Dict[str, NodeConfig] = {

    # --- CRP Stage (Contextual Retrieval Phase) ---
    "crp_researcher": NodeConfig(
        expert_name="crp_researcher",
        phase="crp",
        required_fields=["crp_research_exe", "crp_synthesis_exe"],
        output_schema=ResearchDiscoverySchema,
        aggregator_schema=CrpResearchAggregatorSchema,
        output_field="crp_research_exe",
        aggregator_field="crp_research_agg",
        description="Performs investigative research to gather contextual information",
        tools=["tavily_tool"]
    ),
    "crp_synthesizer": NodeConfig(
        expert_name="crp_synthesizer",
        phase="crp",
        required_fields=["crp_research_agg", "crp_synthesis_exe"],
        output_schema=ContextualBriefSchema,
        aggregator_schema=CrpSynthesisAggregatorSchema,
        output_field="crp_synthesis_exe",
        aggregator_field="crp_synthesis_agg",
        description="Synthesizes research findings into coherent contextual analysis"
    ),
    "crp_critiquer": NodeConfig(
        expert_name="crp_critiquer",
        phase="crp",
        required_fields=["crp_research_agg", "crp_synthesis_agg", "crp_critique_agg"],
        output_schema=ContextCritiqueSchema,
        aggregator_schema=CrpCritiqueAggregatorSchema,
        output_field="crp_critique_exe",
        aggregator_field="crp_critique_agg",
        description="Validates synthesized context for completeness and quality"
    ),

    # --- PDMP Stage (Psychological Development Mapping Phase) ---
    "pdmp_classifier": NodeConfig(
        expert_name="pdmp_classifier",
        phase="pdmp",
        required_fields=["pdmp_classifier_exe", "pdmp_nudge_exe"],
        output_schema=CognitiveProfileSchema,
        aggregator_schema=PdmpClassifierAggregatorSchema,
        output_field="pdmp_classifier_exe",
        aggregator_field="pdmp_classifier_agg",
        description="Performs analytical classification of content characteristics"
    ),
    "pdmp_nudger": NodeConfig(
        expert_name="pdmp_nudger",
        phase="pdmp",
        required_fields=["pdmp_classifier_agg", "pdmp_nudge_exe"],
        output_schema=InterventionStrategySchema,
        aggregator_schema=PdmpNudgeAggregatorSchema,
        output_field="pdmp_nudge_exe",
        aggregator_field="pdmp_nudge_agg",
        description="Formulates appropriate response strategy based on classification"
    ),
    "pdmp_critiquer": NodeConfig(
        expert_name="pdmp_critiquer",
        phase="pdmp",
        required_fields=["pdmp_classifier_agg", "pdmp_nudge_agg", "pdmp_critique_exe"],
        output_schema=CritiquePsychAnalysisSchema,
        aggregator_schema=PdmpCritiqueAggregatorSchema,
        output_field="pdmp_critique_exe",
        aggregator_field="pdmp_critique_agg",
        description="Validates classification and strategy for coherence"
    ),

    # --- RGP Stage (Response Generation Phase) ---
    "rgp_generator": NodeConfig(
        expert_name="rgp_generator",
        phase="rgp",
        required_fields=["rgp_drafts_exe", "rgp_finalized_agg"],
        output_schema=DraftCompositionSchema,
        aggregator_schema=RgpGeneratorAggregatorSchema,
        output_field="rgp_drafts_exe",
        aggregator_field="rgp_drafts_agg",
        description="Generates multiple response drafts using appropriate strategies"
    ),
    "rgp_finalizer": NodeConfig(
        expert_name="rgp_finalizer",
        phase="rgp",
        required_fields=["rgp_drafts_agg", "rgp_finalized_exe"],
        output_schema=FinalPolishSchema,
        aggregator_schema=RgpFinalizerAggregatorSchema,
        output_field="rgp_finalized_exe",
        aggregator_field="rgp_finalized_agg",
        description="Selects and polishes the most effective response draft"
    ),
    "rgp_critiquer": NodeConfig(
        expert_name="rgp_critiquer",
        phase="rgp",
        required_fields=["rgp_drafts_agg", "rgp_finalized_agg", "rgp_critique_agg"],
        output_schema=CritiqueResponseSchema,
        aggregator_schema=RgpCritiqueAggregatorSchema,
        output_field="rgp_critique_exe",
        aggregator_field="rgp_critique_agg",
        description="Performs final quality validation of the response"
    ),
}


def get_node_config(expert: str) -> NodeConfig:
    """Get the configuration metadata for a specific canonical node."""
    if expert not in NODE_CONFIGS:
        raise ValueError(f"Unknown expert: {expert}")
    return NODE_CONFIGS[expert]


def get_required_fields(expert: str) -> List[str]:
    """Get the list of required state fields for a node's Planner context."""
    config = get_node_config(expert)
    return config.required_fields


def get_output_schema(expert: str) -> Type[BaseModel]:
    """Get the Pydantic output schema for a node's Executor validation."""
    config = get_node_config(expert)
    return config.output_schema


def get_aggregator_schema(expert: str) -> Type[BaseModel]:
    """Get the Pydantic aggregator schema for an expert."""
    config = get_node_config(expert)
    return config.aggregator_schema


def get_node_tools(expert: str) -> List[str]:
    """Get the list of tools available to a node."""
    config = get_node_config(expert)
    return config.tools
