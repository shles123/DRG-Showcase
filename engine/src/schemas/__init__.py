"""
Schemas package - centralized schema exports with backward compatibility.

New modular structure:
- schemas/base.py - Planner schemas (SubskillSchema, StrategicPlannerSchema)
- schemas/executor/ - Executor output schemas by phase
- schemas/aggregator/ - Aggregator schemas by phase
"""

# --- Base schemas ---
from .base import (
    SubskillSchema,
    StrategicPlannerSchema,
)

# --- Research schemas ---
from .research import SearchQueries

# --- Executor schemas ---
from .executor import (
    ExecutorOutputSchema,
    # CRP
    SourceInfo,
    ResearchDiscoverySchema,
    ContextualBriefSchema,
    ContextCritiqueSchema,
    # PDMP
    CognitiveProfileSchema,
    InterventionStrategySchema,
    CritiquePsychAnalysisSchema,
    # RGP
    DraftCompositionSchema,
    FinalPolishSchema,
    CritiqueResponseSchema,
)

# --- Aggregator schemas ---
from .aggregator import (
    BaseAggregatorSchema,
    # CRP
    CrpResearchAggregatorSchema,
    CrpSynthesisAggregatorSchema,
    CrpCritiqueAggregatorSchema,
    # PDMP
    PdmpClassifierAggregatorSchema,
    PdmpNudgeAggregatorSchema,
    PdmpCritiqueAggregatorSchema,
    # RGP
    RgpGeneratorAggregatorSchema,
    RgpFinalizerAggregatorSchema,
    RgpCritiqueAggregatorSchema,
    # Registry
    AGGREGATOR_SCHEMA_REGISTRY,
)


# --- Executor Output Schema Registry ---
OUTPUT_SCHEMA_REGISTRY = {
    "CrpResearchSchema": ResearchDiscoverySchema,
    "CrpSynthesisSchema": ContextualBriefSchema,
    "CrpContextCritiqueSchema": ContextCritiqueSchema,
    "PdmpClassifierSchema": CognitiveProfileSchema,
    "PdmpNudgeSchema": InterventionStrategySchema,
    "PdmpCritiqueSchema": CritiquePsychAnalysisSchema,
    "RgpDraftGeneratorSchema": DraftCompositionSchema,
    "RgpDraftFinalizerSchema": FinalPolishSchema,
    "RgpDraftCritiqueSchema": CritiqueResponseSchema,
}


# --- Backward compatibility aliases ---
# Keep ExpertOutputSchema as alias for ExecutorOutputSchema during migration
ExpertOutputSchema = ExecutorOutputSchema
AggregatorSchema = BaseAggregatorSchema


__all__ = [
    # Base
    "SubskillSchema",
    "StrategicPlannerSchema",
    # Research
    "SearchQueries",
    # Executor
    "ExecutorOutputSchema",
    "ExpertOutputSchema",  # Backward compat alias
    "SourceInfo",
    "ResearchDiscoverySchema",
    "ContextualBriefSchema",
    "ContextCritiqueSchema",
    "CognitiveProfileSchema",
    "InterventionStrategySchema",
    "CritiquePsychAnalysisSchema",
    "DraftCompositionSchema",
    "FinalPolishSchema",
    "CritiqueResponseSchema",
    # Aggregator
    "BaseAggregatorSchema",
    "AggregatorSchema",  # Backward compat alias
    "CrpResearchAggregatorSchema",
    "CrpSynthesisAggregatorSchema",
    "CrpCritiqueAggregatorSchema",
    "PdmpClassifierAggregatorSchema",
    "PdmpNudgeAggregatorSchema",
    "PdmpCritiqueAggregatorSchema",
    "RgpGeneratorAggregatorSchema",
    "RgpFinalizerAggregatorSchema",
    "RgpCritiqueAggregatorSchema",
    # Registries
    "OUTPUT_SCHEMA_REGISTRY",
    "AGGREGATOR_SCHEMA_REGISTRY",
]