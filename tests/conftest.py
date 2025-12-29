import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from langchain_core.messages import AIMessage
from schemas.structures import (
    PlannerSchema, 
    SubskillSchema, 
    AggregatorSchema
)


from graph.dependencies import AgentDependencies
from tests.fakes import FakeLLMFactory, FakeExecutorService, FakeLoggerService

def create_mock_ai_message(content="Mock Content"):
    """Creates a standardized mock AIMessage."""
    return AIMessage(
        content=content,
        response_metadata={"finish_reason": "stop", "system_fingerprint": "mock_fp"}
    )

def create_planner_output(num_skills=2):
    """Creates a mock PlannerSchema output."""
    skills = [
        SubskillSchema(skill_name=f"skill_{i}", justification=f"Justification {i}")
        for i in range(num_skills)
    ]
    return {
        "parsed": PlannerSchema(selected_subskills=skills),
        "raw": create_mock_ai_message()
    }

def create_aggregator_output(score=0.9, verdict="Pass", summary="Test Summary"):
    """Creates a mock AggregatorSchema output."""
    return {
        "parsed": AggregatorSchema(
            summary=summary,
            key_insights=["Insight 1"],
            verdict=verdict,
            score=score
        ),
        "raw": create_mock_ai_message()
    }

# --- FIXTURES ---

@pytest.fixture
def fake_dependencies():
    """
    Setup Fakes for AgentDependencies.
    """
    llm_factory = FakeLLMFactory()
    executor_service = FakeExecutorService()
    logger_service = FakeLoggerService()
    
    deps = AgentDependencies(
        llm_factory=llm_factory,
        executor_service=executor_service,
        logger_service=logger_service
    )
    
    return {
        "deps_object": deps,
        "llm_factory": llm_factory,
        "executor_service": executor_service,
        "logger_service": logger_service,
        # Keep legacy keys if needed for gradual migration, or remove them.
        # planner/aggregator mocks are now inside llm_factory
    }