import pytest
from dotenv import load_dotenv

load_dotenv()

# Reset LLMManager singleton before each test
@pytest.fixture(autouse=True)
def reset_llm_manager():
    """Reset LLMManager singleton before each test to ensure clean state."""
    from llms.llm_manager import LLMManager
    LLMManager._instance = None
    LLMManager._clients = {}
    yield
    # Cleanup after test
    LLMManager._instance = None
    LLMManager._clients = {}

from langchain_core.messages import AIMessage
from schemas import (
    StrategicPlannerSchema, 
    SubskillSchema, 
    AggregatorSchema
)
from graph.dependencies import AgentDependencies
from .fakes import FakeLLMFactory, FakeExecutorService, FakeLoggerService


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
        "parsed": StrategicPlannerSchema(selected_subskills=skills),
        "raw": create_mock_ai_message()
    }

def create_aggregator_output(score=0.9, verdict="Pass", summary="Test Summary"):
    """Creates a mock AggregatorSchema output."""
    from unittest.mock import MagicMock
    m = MagicMock()
    m.score = score
    m.summary = summary
    m.verdict = verdict
    m.selected_draft = None  # Ensure this attribute exists and doesn't return a MagicMock
    m.model_dump.return_value = {"summary": summary, "score": score, "verdict": verdict}

    return {
        "parsed": m,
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
        executor_service=executor_service,
        telemetry_service=logger_service
    )
    
    return {
        "deps_object": deps,
        "llm_factory": llm_factory,
        "executor_service": executor_service,
        "logger_service": logger_service,
        # Keep legacy keys if needed for gradual migration, or remove them.
        # planner/aggregator mocks are now inside llm_factory
    }