from typing import Optional, List, Dict, Type
from pydantic import BaseModel
from schemas.structures import (
    ResearchSchema,
    SynthesisSchema,
    ContextCritiqueSchema,
    PsyClassifierSchema,
    PsyNudgeSchema,
    PsyCritiqueSchema,
    DraftGeneratorSchema,
    DraftFinalizerSchema,
    DraftCritiqueSchema,
)


class NodeConfig(BaseModel):
    """Configuration for a single canonical node"""
    canonical_name: str
    stage: str
    required_fields: List[str]
    output_schema: Optional[Type[BaseModel]] = None 
    output_field: str
    description: str = ""
    tools: List[str] = []


# NOTE: Central configuration for all canonical nodes
NODE_CONFIGS: Dict[str, NodeConfig] = {

    # --- CRS Stage (Contextual Research & Synthesis) ---
    "ctx_research": NodeConfig(
        canonical_name="ctx_research",
        stage="crs",
        required_fields=["input_text", "ctx_research", "ctx_synthesis"],
        output_schema=ResearchSchema,
        output_field="ctx_research",
        description="Dynamic research assistant that identifies references and worldviews",
        tools=["tavily_tool"]
    ),
    "ctx_synthesis": NodeConfig(
        canonical_name="ctx_synthesis",
        stage="crs",
        required_fields=["input_text", "ctx_research", "ctx_synthesis"],
        output_schema=SynthesisSchema,
        output_field="ctx_synthesis",
        description="Synthesizes research findings into coherent context"
    ),
    "ctx_critique": NodeConfig(
        canonical_name="ctx_critique",
        stage="crs",
        required_fields=["input_text", "ctx_research", "ctx_synthesis"],
        output_schema=ContextCritiqueSchema,
        output_field="ctx_critique",
        description="Critiques synthesized context for quality and completeness"
    ),
    
    # --- PDMS Stage (Psychological Development Mapping) ---
    "psy_classifier": NodeConfig(
        canonical_name="psy_classifier",
        stage="pdms",
        required_fields=["input_text", "context", "psy_classifier", "psy_nudge"],
        output_schema=PsyClassifierSchema,
        output_field="psy_classifier",
        description="Classifies psychological developmental stage using STAGES model"
    ),
    "psy_nudge": NodeConfig(
        canonical_name="psy_nudge",
        stage="pdms",
        required_fields=["input_text", "context", "psy_classifier", "psy_nudge"],
        output_schema=PsyNudgeSchema,
        output_field="psy_nudge",
        description="Generates stage-appropriate psychological nudge strategies"
    ),
    "psy_critique": NodeConfig(
        canonical_name="psy_critique",
        stage="pdms",
        required_fields=["input_text", "context", "psy_classifier", "psy_nudge"],
        output_schema=PsyCritiqueSchema,
        output_field="psy_critique",
        description="Critiques nudge strategies for effectiveness and appropriateness"
    ),
    
    # --- RDS Stage (Response Drafting System) ---
    "draft_generator": NodeConfig(
        canonical_name="draft_generator",
        stage="rds",
        required_fields=["input_text", "context", "psy_analysis", "nudge_strategy", "draft_responses", "draft_finalized"],
        output_schema=DraftGeneratorSchema,
        output_field="draft_responses",
        description="Crafts organic, spontaneous social media response drafts"
    ),
    "draft_finalizer": NodeConfig(
        canonical_name="draft_finalizer",
        stage="rds",
        required_fields=["input_text", "context", "psy_analysis", "nudge_strategy", "draft_responses", "draft_finalized"],
        output_schema=DraftFinalizerSchema,
        output_field="draft_finalized",
        description="Polishes and finalizes selected draft responses"
    ),
    "draft_critique": NodeConfig(
        canonical_name="draft_critique",
        stage="rds", 
        required_fields=["input_text", "context", "psy_analysis", "nudge_strategy", "draft_finalized"],
        output_schema=DraftCritiqueSchema,
        output_field="draft_critique",
        description="Critiques finalized drafts for quality and alignment"
    ),
}

def get_node_config(canonical_name: str) -> NodeConfig:
    """
    Get the configuration metadata for a specific canonical node.
    """

    if canonical_name not in NODE_CONFIGS:
        raise ValueError(f"Unknown canonical node: {canonical_name}")
    return NODE_CONFIGS[canonical_name]


def get_required_fields(canonical_name: str) -> List[str]:
    """
    Get the list of required state fields for a node's Planner context.
    """

    config = get_node_config(canonical_name)
    return config.required_fields


def get_output_schema(canonical_name: str) -> Optional[Type[BaseModel]]:
    """
    Get the Pydantic output schema for a node's Executor validation.
    """

    config = get_node_config(canonical_name)
    return config.output_schema


def get_node_tools(canonical_name: str) -> List[str]:
    """
    Get the list of tools available to a canonical node.
    """
    config = get_node_config(canonical_name)
    return config.tools





