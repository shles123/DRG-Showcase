"""Executor schemas package - phase-specific output schemas for executor nodes."""

from .base import ExecutorOutputSchema
from .crp import (
    SourceInfo,
    ResearchDiscoverySchema,
    ContextualBriefSchema,
    ContextCritiqueSchema,
)
from .pdmp import (
    CognitiveProfileSchema,
    InterventionStrategySchema,
    CritiquePsychAnalysisSchema,
)
from .rgp import (
    DraftCompositionSchema,
    FinalPolishSchema,
    CritiqueResponseSchema,
)

__all__ = [
    # Common
    "ExecutorOutputSchema",
    # CRP
    "SourceInfo",
    "ResearchDiscoverySchema",
    "ContextualBriefSchema",
    "ContextCritiqueSchema",
    # PDMP
    "CognitiveProfileSchema",
    "InterventionStrategySchema",
    "CritiquePsychAnalysisSchema",
    # RGP
    "DraftCompositionSchema",
    "FinalPolishSchema",
    "CritiqueResponseSchema",
]
