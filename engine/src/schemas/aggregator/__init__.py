"""Aggregator schemas package - per-expert aggregation output schemas."""

from typing import Type
from pydantic import BaseModel

from .base import BaseAggregatorSchema
from .crp import (
    CrpResearchAggregatorSchema,
    CrpSynthesisAggregatorSchema,
    CrpCritiqueAggregatorSchema,
)
from .pdmp import (
    PdmpClassifierAggregatorSchema,
    PdmpNudgeAggregatorSchema,
    PdmpCritiqueAggregatorSchema,
)
from .rgp import (
    DraftCandidate,
    PolishedDraft,
    RgpGeneratorAggregatorSchema,
    RgpFinalizerAggregatorSchema,
    RgpCritiqueAggregatorSchema,
)


# Registry mapping expert names to their aggregator schemas
AGGREGATOR_SCHEMA_REGISTRY: dict[str, Type[BaseModel]] = {
    "crp_researcher": CrpResearchAggregatorSchema,
    "crp_synthesizer": CrpSynthesisAggregatorSchema,
    "crp_critiquer": CrpCritiqueAggregatorSchema,
    "pdmp_classifier": PdmpClassifierAggregatorSchema,
    "pdmp_nudger": PdmpNudgeAggregatorSchema,
    "pdmp_critiquer": PdmpCritiqueAggregatorSchema,
    "rgp_generator": RgpGeneratorAggregatorSchema,
    "rgp_finalizer": RgpFinalizerAggregatorSchema,
    "rgp_critiquer": RgpCritiqueAggregatorSchema,
}


__all__ = [
    # Base
    "BaseAggregatorSchema",
    # CRP
    "CrpResearchAggregatorSchema",
    "CrpSynthesisAggregatorSchema",
    "CrpCritiqueAggregatorSchema",
    # PDMP
    "PdmpClassifierAggregatorSchema",
    "PdmpNudgeAggregatorSchema",
    "PdmpCritiqueAggregatorSchema",
    # RGP
    "RgpGeneratorAggregatorSchema",
    "RgpFinalizerAggregatorSchema",
    "RgpCritiqueAggregatorSchema",
    # Registry
    "AGGREGATOR_SCHEMA_REGISTRY",
]
