"""
Tests for executor node processing subskills.
"""
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from graph.nodes.executor import (
    process_single_subskill,
    execute_skills_node,
    RealExecutorService,
)
from schemas import SubskillSchema, ResearchDiscoverySchema, CognitiveProfileSchema
from schemas.executor import ExecutorOutputSchema
from graph.state import MainState
from graph.dependencies import AgentDependencies


# Use Real Objects for Data
TEST_SUBSKILL = SubskillSchema(skill_name="Test Skill", justification="Justification")


@pytest.fixture
def mock_state():
    """Create a basic mock state for executor tests."""
    state = MagicMock()
    state.cur_expert = "crp_researcher"
    state.cur_phase = "crp"
    state.step_order = 1
    state.selected_subskills = [TEST_SUBSKILL]
    return state


@pytest.fixture
def real_state():
    """Create a real MainState for integration-like tests."""
    state = MainState(input_text="Test input")
    state.cur_expert = "crp_researcher"
    state.cur_phase = "crp"
    state.selected_subskills = [
        SubskillSchema(skill_name="skill_a", justification="reason a"),
        SubskillSchema(skill_name="skill_b", justification="reason b"),
    ]
    return state


@pytest.fixture
def mock_deps():
    """Create mock dependencies."""
    executor_service = MagicMock()
    executor_service.process_subskills = AsyncMock(return_value=[])
    telemetry_service = MagicMock()
    return AgentDependencies(executor_service, telemetry_service)


class TestProcessSingleSubskill:
    """Tests for the process_single_subskill helper function."""

    @pytest.mark.asyncio
    async def test_path_a_research_with_tools(self, mock_state):
        """Test Path A: Research flow with ResearchOrchestrator when tools present."""
        mock_response = ResearchDiscoverySchema(
            skill_name="Test Skill",
            identified_topics=["Topic A", "Topic B"],
            sources=[{"title": "Source 1", "url": "https://example.com"}],
            extracted_info="Extracted information from research"
        )

        with patch("graph.nodes.executor.get_node_tools", return_value=["tavily_tool"]), \
             patch("graph.nodes.executor.get_output_schema", return_value=ResearchDiscoverySchema), \
             patch("graph.nodes.executor.build_node_messages", return_value=[]), \
             patch("graph.nodes.executor.load_skill", return_value={"subskill_prompt": "Research prompt"}):

            with patch("graph.nodes.executor.ResearchOrchestrator") as MockOrchestrator:
                mock_orchestrator = MagicMock()
                MockOrchestrator.return_value = mock_orchestrator
                mock_orchestrator.execute = AsyncMock(return_value=mock_response)

                mock_telemetry = MagicMock()
                result = await process_single_subskill(mock_state, TEST_SUBSKILL, 1, mock_telemetry)

                # Verify orchestrator was used
                MockOrchestrator.assert_called_once_with(telemetry_service=mock_telemetry)
                mock_orchestrator.execute.assert_called_once()

                # Verify result is serialized dict
                assert result["skill_name"] == "Test Skill"
                assert result["extracted_info"] == "Extracted information from research"
                assert result["identified_topics"] == ["Topic A", "Topic B"]

    @pytest.mark.asyncio
    async def test_path_b_structured_output_no_tools(self, mock_state):
        """Test Path B: Standard structured output when no tools configured."""
        mock_state.cur_expert = "pdmp_classifier"

        mock_response = CognitiveProfileSchema(
            skill_name="Test Skill",
            stage_label="3.0",
            developmental_signal="Signal detected",
            reasoning="Detailed reasoning"
        )

        with patch("graph.nodes.executor.get_node_tools", return_value=[]), \
             patch("graph.nodes.executor.get_output_schema", return_value=CognitiveProfileSchema), \
             patch("graph.nodes.executor.build_node_messages", return_value=[]):

            with patch("graph.nodes.executor.LLMManager") as MockManager:
                mock_manager = MagicMock()
                MockManager.return_value = mock_manager
                mock_manager.generate_with_schema_async = AsyncMock(
                    return_value=(mock_response, {"model": "test-model", "usage_metadata": {}})
                )

                mock_telemetry = MagicMock()
                result = await process_single_subskill(mock_state, TEST_SUBSKILL, 1, mock_telemetry)

                mock_manager.generate_with_schema_async.assert_called_once()
                assert result["stage_label"] == "3.0"
                assert result["reasoning"] == "Detailed reasoning"

    @pytest.mark.asyncio
    async def test_path_b_captures_telemetry(self, mock_state):
        """Test that Path B captures telemetry correctly."""
        mock_state.cur_expert = "pdmp_classifier"

        mock_response = CognitiveProfileSchema(
            skill_name="Test Skill",
            stage_label="3.0",
            developmental_signal="Signal",
            reasoning="Reasoning"
        )

        with patch("graph.nodes.executor.get_node_tools", return_value=[]), \
             patch("graph.nodes.executor.get_output_schema", return_value=CognitiveProfileSchema), \
             patch("graph.nodes.executor.build_node_messages", return_value=[]):

            with patch("graph.nodes.executor.LLMManager") as MockManager:
                mock_manager = MagicMock()
                MockManager.return_value = mock_manager
                mock_manager.generate_with_schema_async = AsyncMock(
                    return_value=(mock_response, {"model": "gemini-pro", "usage_metadata": {"total_tokens": 50}, "cached": True})
                )

                mock_telemetry = MagicMock()
                await process_single_subskill(mock_state, TEST_SUBSKILL, 1, mock_telemetry)

                mock_telemetry.capture.assert_called_once()
                call_kwargs = mock_telemetry.capture.call_args[1]
                assert call_kwargs["node"] == "executor"
                assert call_kwargs["model_name"] == "gemini-pro"
                assert call_kwargs["cached"] is True

    @pytest.mark.asyncio
    async def test_error_handling_returns_error_dict(self, mock_state):
        """Test error handling when orchestrator fails."""
        with patch("graph.nodes.executor.get_node_tools", return_value=["tavily_tool"]), \
             patch("graph.nodes.executor.get_output_schema", return_value=ResearchDiscoverySchema), \
             patch("graph.nodes.executor.build_node_messages", return_value=[]), \
             patch("graph.nodes.executor.load_skill", return_value={"subskill_prompt": "prompt"}):

            with patch("graph.nodes.executor.ResearchOrchestrator") as MockOrchestrator:
                mock_orchestrator = MagicMock()
                MockOrchestrator.return_value = mock_orchestrator
                mock_orchestrator.execute = AsyncMock(side_effect=Exception("API Error"))

                mock_telemetry = MagicMock()
                result = await process_single_subskill(mock_state, TEST_SUBSKILL, 1, mock_telemetry)

                assert "error" in result
                assert result["status"] == "failed"
                assert "API Error" in result["error"]
                assert result["skill_name"] == "Test Skill"

    @pytest.mark.asyncio
    async def test_error_handling_path_b_failure(self, mock_state):
        """Test error handling when LLM fails in Path B."""
        mock_state.cur_expert = "pdmp_classifier"

        with patch("graph.nodes.executor.get_node_tools", return_value=[]), \
             patch("graph.nodes.executor.get_output_schema", return_value=CognitiveProfileSchema), \
             patch("graph.nodes.executor.build_node_messages", return_value=[]):

            with patch("graph.nodes.executor.LLMManager") as MockManager:
                mock_manager = MagicMock()
                MockManager.return_value = mock_manager
                mock_manager.generate_with_schema_async = AsyncMock(
                    side_effect=Exception("LLM Timeout")
                )

                mock_telemetry = MagicMock()
                result = await process_single_subskill(mock_state, TEST_SUBSKILL, 1, mock_telemetry)

                assert result["status"] == "failed"
                assert "LLM Timeout" in result["error"]

    @pytest.mark.asyncio
    async def test_handles_response_with_model_dump(self, mock_state):
        """Test handling of response objects with .model_dump() method (Pydantic v2)."""
        mock_state.cur_expert = "pdmp_classifier"

        # Create mock response with model_dump (Pydantic v2 style)
        mock_response = MagicMock()
        mock_response.model_dump.return_value = {"skill_name": "Test", "stage_label": "2.0"}

        with patch("graph.nodes.executor.get_node_tools", return_value=[]), \
             patch("graph.nodes.executor.get_output_schema", return_value=CognitiveProfileSchema), \
             patch("graph.nodes.executor.build_node_messages", return_value=[]):

            with patch("graph.nodes.executor.LLMManager") as MockManager:
                mock_manager = MagicMock()
                MockManager.return_value = mock_manager
                mock_manager.generate_with_schema_async = AsyncMock(
                    return_value=(mock_response, {})
                )

                mock_telemetry = MagicMock()
                result = await process_single_subskill(mock_state, TEST_SUBSKILL, 1, mock_telemetry)

                # model_dump is called (may be called multiple times due to hasattr check)
                assert mock_response.model_dump.called
                assert result["skill_name"] == "Test"


class TestRealExecutorService:
    """Tests for the RealExecutorService class."""

    @pytest.mark.asyncio
    async def test_process_subskills_empty_list(self):
        """Test processing empty subskills list returns empty."""
        service = RealExecutorService()
        state = MagicMock()
        telemetry = MagicMock()

        result = await service.process_subskills(state, [], telemetry)

        assert result == []

    @pytest.mark.asyncio
    async def test_process_subskills_parallel_execution(self):
        """Test that multiple subskills are processed in parallel."""
        service = RealExecutorService()
        state = MagicMock()
        state.cur_expert = "pdmp_classifier"
        telemetry = MagicMock()

        subskills = [
            SubskillSchema(skill_name="skill_1", justification="j1"),
            SubskillSchema(skill_name="skill_2", justification="j2"),
            SubskillSchema(skill_name="skill_3", justification="j3"),
        ]

        mock_response = CognitiveProfileSchema(
            skill_name="Test",
            stage_label="3.0",
            developmental_signal="Signal",
            reasoning="Reasoning"
        )

        with patch("graph.nodes.executor.get_node_tools", return_value=[]), \
             patch("graph.nodes.executor.get_output_schema", return_value=CognitiveProfileSchema), \
             patch("graph.nodes.executor.build_node_messages", return_value=[]):

            with patch("graph.nodes.executor.LLMManager") as MockManager:
                mock_manager = MagicMock()
                MockManager.return_value = mock_manager
                mock_manager.generate_with_schema_async = AsyncMock(
                    return_value=(mock_response, {})
                )

                results = await service.process_subskills(state, subskills, telemetry)

                # Should have 3 results
                assert len(results) == 3
                # LLM should have been called 3 times
                assert mock_manager.generate_with_schema_async.call_count == 3

    @pytest.mark.asyncio
    async def test_process_subskills_filters_exceptions(self):
        """Test that exceptions are filtered out and only successful results returned."""
        service = RealExecutorService()
        state = MagicMock()
        state.cur_expert = "pdmp_classifier"
        telemetry = MagicMock()

        subskills = [
            SubskillSchema(skill_name="skill_1", justification="j1"),
            SubskillSchema(skill_name="skill_2", justification="j2"),
        ]

        # We'll patch process_single_subskill directly to control behavior
        with patch("graph.nodes.executor.process_single_subskill") as mock_process:
            # First call succeeds, second raises exception
            mock_process.side_effect = [
                {"skill_name": "skill_1", "result": "success"},
                Exception("Subskill 2 failed"),
            ]

            results = await service.process_subskills(state, subskills, telemetry)

            # Only the successful result should be returned
            assert len(results) == 1
            assert results[0]["skill_name"] == "skill_1"


class TestExecuteSkillsNode:
    """Tests for the execute_skills_node function."""

    @pytest.mark.asyncio
    async def test_execute_skills_node_success(self, real_state, mock_deps):
        """Test successful execution of skills node."""
        mock_deps.executor_service.process_subskills = AsyncMock(
            return_value=[
                {"skill_name": "skill_a", "result": "data_a"},
                {"skill_name": "skill_b", "result": "data_b"},
            ]
        )

        with patch("graph.nodes.executor.get_node_config") as mock_config:
            mock_config.return_value.output_field = "crp_research_exe"

            mock_runnable_config = MagicMock()
            result = await execute_skills_node(real_state, mock_runnable_config, mock_deps)

            assert result.step_order == 1
            assert result.crp.crp_research_exe is not None
            assert len(result.crp.crp_research_exe.subskill_outputs) == 2

    @pytest.mark.asyncio
    async def test_execute_skills_node_increments_step_order(self, real_state, mock_deps):
        """Test that execute_skills_node increments step_order."""
        initial_step = real_state.step_order
        mock_deps.executor_service.process_subskills = AsyncMock(return_value=[])

        with patch("graph.nodes.executor.get_node_config") as mock_config:
            mock_config.return_value.output_field = "crp_research_exe"

            mock_runnable_config = MagicMock()
            result = await execute_skills_node(real_state, mock_runnable_config, mock_deps)

            assert result.step_order == initial_step + 1

    @pytest.mark.asyncio
    async def test_execute_skills_node_sets_correct_output_field(self):
        """Test that output is stored in correct field based on expert."""
        state = MainState(input_text="Test")
        state.cur_expert = "pdmp_classifier"
        state.cur_phase = "pdmp"
        state.selected_subskills = [
            SubskillSchema(skill_name="classify", justification="reason")
        ]

        mock_deps = MagicMock()
        mock_deps.executor_service.process_subskills = AsyncMock(
            return_value=[{"skill_name": "classify", "stage_label": "3.0"}]
        )
        mock_deps.telemetry = MagicMock()

        with patch("graph.nodes.executor.get_node_config") as mock_config:
            mock_config.return_value.output_field = "pdmp_classifier_exe"

            mock_runnable_config = MagicMock()
            result = await execute_skills_node(state, mock_runnable_config, mock_deps)

            # Should be stored in pdmp state, not crp
            assert result.pdmp.pdmp_classifier_exe is not None
            assert result.crp.crp_research_exe is None

    @pytest.mark.asyncio
    async def test_execute_skills_node_propagates_exception(self, real_state, mock_deps):
        """Test that exceptions from executor service are propagated."""
        mock_deps.executor_service.process_subskills = AsyncMock(
            side_effect=Exception("Executor service error")
        )

        with patch("graph.nodes.executor.get_node_config") as mock_config:
            mock_config.return_value.output_field = "crp_research_exe"

            mock_runnable_config = MagicMock()
            with pytest.raises(Exception, match="Executor service error"):
                await execute_skills_node(real_state, mock_runnable_config, mock_deps)

    @pytest.mark.asyncio
    async def test_execute_skills_node_empty_subskills(self, real_state, mock_deps):
        """Test execution with empty subskills list."""
        real_state.selected_subskills = []
        mock_deps.executor_service.process_subskills = AsyncMock(return_value=[])

        with patch("graph.nodes.executor.get_node_config") as mock_config:
            mock_config.return_value.output_field = "crp_research_exe"

            mock_runnable_config = MagicMock()
            result = await execute_skills_node(real_state, mock_runnable_config, mock_deps)

            assert result.crp.crp_research_exe.subskill_outputs == []


class TestExecutorOutputSchema:
    """Tests for ExecutorOutputSchema usage."""

    def test_executor_output_schema_creation(self):
        """Test creating ExecutorOutputSchema with results."""
        results = [
            {"skill_name": "skill_1", "data": "result_1"},
            {"skill_name": "skill_2", "data": "result_2"},
        ]

        output = ExecutorOutputSchema(subskill_outputs=results)

        assert len(output.subskill_outputs) == 2
        assert output.subskill_outputs[0]["skill_name"] == "skill_1"

    def test_executor_output_schema_empty(self):
        """Test creating ExecutorOutputSchema with empty results."""
        output = ExecutorOutputSchema(subskill_outputs=[])

        assert output.subskill_outputs == []
