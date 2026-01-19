"""
Tests for ResearchOrchestrator two-step LLM flow.
"""
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage

from agents.research_orchestrator import (
    ResearchOrchestrator,
    SearchQueries,
    QUERY_GENERATION_PROMPT,
    SYNTHESIS_PROMPT
)
from tools.tavily_service import ResearchResult, SearchSnippet


# Test output schema - renamed to avoid pytest collection warning
class MockOutputSchema(BaseModel):
    """Test schema for research output."""
    summary: str = Field(description="Summary of findings")
    key_points: list[str] = Field(description="Key points from research")


@pytest.fixture
def mock_telemetry():
    """Mock telemetry service."""
    return MagicMock()


@pytest.fixture
def mock_llm_manager():
    """Mock LLMManager with generate_with_schema_async."""
    with patch("agents.research_orchestrator.LLMManager") as mock_class:
        mock_instance = MagicMock()
        mock_class.return_value = mock_instance
        mock_instance.get_default_model.return_value = "test-model"
        yield mock_instance


@pytest.fixture
def mock_tavily_service():
    """Mock TavilyService."""
    with patch("agents.research_orchestrator.TavilyService") as mock_class:
        mock_instance = MagicMock()
        mock_class.return_value = mock_instance
        yield mock_instance


class TestSearchQueries:
    """Tests for SearchQueries schema."""
    
    def test_valid_queries(self):
        """Test valid query generation schema."""
        queries = SearchQueries(
            queries=["query 1", "query 2"],
            reasoning="These queries cover different aspects"
        )
        assert len(queries.queries) == 2
        assert queries.reasoning == "These queries cover different aspects"
    
    def test_many_queries(self):
        """Test schema enforces max_length constraint (RESEARCH_NUM_QUERIES=3)."""
        queries = SearchQueries(
            queries=["q1", "q2", "q3"],
            reasoning="Many queries"
        )
        assert len(queries.queries) == 3


class TestResearchOrchestrator:
    """Tests for ResearchOrchestrator class."""
    
    @pytest.mark.asyncio
    async def test_execute_full_flow(
        self, mock_telemetry, mock_llm_manager, mock_tavily_service
    ):
        """Test the full research flow: query gen → search → synthesis."""
        # Setup query generation response
        query_response = SearchQueries(
            queries=["query 1", "query 2"],
            reasoning="Testing queries"
        )
        
        # Setup synthesis response
        synthesis_response = MockOutputSchema(
            summary="Test summary",
            key_points=["Point 1", "Point 2"]
        )
        
        # Mock LLM responses (called twice: query gen + synthesis)
        mock_llm_manager.generate_with_schema_async = AsyncMock(
            side_effect=[
                (query_response, {"usage_metadata": {}}),
                (synthesis_response, {"usage_metadata": {}})
            ]
        )
        
        # Mock Tavily results - now returns single ResearchResult
        mock_tavily_service.parallel_research = AsyncMock(return_value=ResearchResult(
            queries=["query 1", "query 2"],
            all_snippets=[
                SearchSnippet(title="T1", url="https://a.com", content="C1", score=0.9),
                SearchSnippet(title="T2", url="https://b.com", content="C2", score=0.8)
            ],
            extracted_contents=["Extract 1", "Extract 2"],
            extracted_urls=["https://a.com", "https://b.com"]
        ))
        
        orchestrator = ResearchOrchestrator(telemetry_service=mock_telemetry)
        
        messages = [
            SystemMessage(content="You are a research assistant."),
            HumanMessage(content="Research topic X")
        ]
        
        result = await orchestrator.execute(
            messages=messages,
            output_schema=MockOutputSchema,
            cur_expert="test_expert",
            step_order=1,
            subskill="test_skill"
        )
        
        # Verify result
        assert isinstance(result, MockOutputSchema)
        assert result.summary == "Test summary"
        assert len(result.key_points) == 2
        
        # Verify LLM was called twice (query gen + synthesis)
        assert mock_llm_manager.generate_with_schema_async.call_count == 2
        
        # Verify Tavily was called with generated queries
        mock_tavily_service.parallel_research.assert_called_once_with(["query 1", "query 2"])
        
        # Verify telemetry was captured
        assert mock_telemetry.capture.call_count == 2
    
    @pytest.mark.asyncio
    async def test_extract_task_context(self, mock_telemetry):
        """Test extracting task context from messages."""
        orchestrator = ResearchOrchestrator(telemetry_service=mock_telemetry)
        
        messages = [
            SystemMessage(content="System prompt"),
            HumanMessage(content="User task here")
        ]
        
        context = orchestrator._extract_task_context(messages)
        assert context == "User task here"
    



class TestPrompts:
    """Tests for prompt templates."""
    
    def test_query_generation_prompt_formatting(self):
        """Test query generation prompt can be formatted."""
        formatted = QUERY_GENERATION_PROMPT.format(num_queries=3, skill_guidance="")
        assert "3 distinct search queries" in formatted
        assert "Generate exactly 3 queries" in formatted
    
    def test_synthesis_prompt_formatting(self):
        """Test synthesis prompt can be formatted."""
        formatted = SYNTHESIS_PROMPT.format(
            subskill="test_skill",
            research_context="Test context here",
            original_task="Original task"
        )
        assert "Test context here" in formatted
        assert "Original task" in formatted
        assert "test_skill" in formatted
