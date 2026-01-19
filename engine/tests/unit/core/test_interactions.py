import pytest
import json
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone
from core.interactions import log_interaction, RealTelemetryService


class TestLogInteraction:
    """Tests for the log_interaction function."""

    @patch("core.interactions.llm_tracer")
    def test_log_interaction_basic(self, mock_tracer):
        """Test basic interaction logging with minimal inputs."""
        mock_output = MagicMock()
        mock_output.content = "Test response"

        mock_message = MagicMock()
        mock_message.type = "human"
        mock_message.content = "Test input"

        log_interaction(
            model_name="test-model",
            duration=1.5,
            output_data=mock_output,
            messages=[mock_message],
            step_order=1
        )

        mock_tracer.info.assert_called_once()
        logged_data = json.loads(mock_tracer.info.call_args[0][0])

        assert logged_data["model"] == "test-model"
        assert logged_data["latency_sec"] == 1.5
        assert logged_data["step_order"] == 1
        assert logged_data["interaction"]["output"] == "Test response"
        assert "HUMAN:" in logged_data["interaction"]["input"]

    @patch("core.interactions.llm_tracer")
    def test_log_interaction_gemini_metrics(self, mock_tracer):
        """Test metric normalization for Gemini SDK format."""
        mock_output = MagicMock()
        mock_output.content = "Response"

        # Gemini SDK format
        gemini_metrics = {
            "prompt_token_count": 100,
            "candidates_token_count": 50,
            "total_token_count": 150,
            "cached_content_token_count": 25
        }

        log_interaction(
            model_name="gemini-pro",
            duration=1.0,
            output_data=mock_output,
            messages=[],
            metrics=gemini_metrics
        )

        logged_data = json.loads(mock_tracer.info.call_args[0][0])
        metrics = logged_data["metrics"]

        assert metrics["prompt_tokens"] == 100
        assert metrics["completion_tokens"] == 50
        assert metrics["total_tokens"] == 150
        assert metrics["cached_tokens"] == 25
        assert metrics["cache_hit"] is True

    @patch("core.interactions.llm_tracer")
    def test_log_interaction_openai_metrics(self, mock_tracer):
        """Test metric normalization for extract_token_metrics format (OpenAI-style)."""
        mock_output = MagicMock()
        mock_output.content = "Response"

        # OpenAI/extract_token_metrics format
        openai_metrics = {
            "input_tokens": 200,
            "output_tokens": 75,
            "total_tokens": 275,
            "cache_read": 0
        }

        log_interaction(
            model_name="gpt-4o",
            duration=2.0,
            output_data=mock_output,
            messages=[],
            metrics=openai_metrics
        )

        logged_data = json.loads(mock_tracer.info.call_args[0][0])
        metrics = logged_data["metrics"]

        assert metrics["prompt_tokens"] == 200
        assert metrics["completion_tokens"] == 75
        assert metrics["total_tokens"] == 275
        assert metrics["cached_tokens"] == 0
        assert metrics["cache_hit"] is False

    @patch("core.interactions.llm_tracer")
    def test_log_interaction_empty_metrics(self, mock_tracer):
        """Test handling of empty/missing metrics."""
        mock_output = MagicMock()
        mock_output.content = "Response"

        log_interaction(
            model_name="test-model",
            duration=1.0,
            output_data=mock_output,
            messages=[]
        )

        logged_data = json.loads(mock_tracer.info.call_args[0][0])
        metrics = logged_data["metrics"]

        assert metrics["prompt_tokens"] == 0
        assert metrics["completion_tokens"] == 0
        assert metrics["total_tokens"] == 0
        assert metrics["cached_tokens"] == 0
        assert metrics["cache_hit"] is False

    @patch("core.interactions.llm_tracer")
    def test_log_interaction_cached_flag(self, mock_tracer):
        """Test that cached=True sets cache_hit even without cached_tokens."""
        mock_output = MagicMock()
        mock_output.content = "Response"

        log_interaction(
            model_name="test-model",
            duration=0.5,
            output_data=mock_output,
            messages=[],
            cached=True
        )

        logged_data = json.loads(mock_tracer.info.call_args[0][0])
        assert logged_data["metrics"]["cache_hit"] is True

    @patch("core.interactions.llm_tracer")
    def test_log_interaction_output_without_content_attr(self, mock_tracer):
        """Test handling output_data without .content attribute."""
        # Plain string output
        log_interaction(
            model_name="test-model",
            duration=1.0,
            output_data="Raw string response",
            messages=[]
        )

        logged_data = json.loads(mock_tracer.info.call_args[0][0])
        assert logged_data["interaction"]["output"] == "Raw string response"

    @patch("core.interactions.llm_tracer")
    def test_log_interaction_message_without_type(self, mock_tracer):
        """Test handling messages without .type attribute."""
        mock_output = MagicMock()
        mock_output.content = "Response"

        # Message without type attribute
        raw_message = "Just a string message"

        log_interaction(
            model_name="test-model",
            duration=1.0,
            output_data=mock_output,
            messages=[raw_message]
        )

        logged_data = json.loads(mock_tracer.info.call_args[0][0])
        assert "UNKNOWN:" in logged_data["interaction"]["input"]

    @patch("core.interactions.llm_tracer")
    def test_log_interaction_multiple_messages(self, mock_tracer):
        """Test formatting of multiple messages."""
        mock_output = MagicMock()
        mock_output.content = "Response"

        msg1 = MagicMock(type="system", content="System prompt")
        msg2 = MagicMock(type="human", content="User question")

        log_interaction(
            model_name="test-model",
            duration=1.0,
            output_data=mock_output,
            messages=[msg1, msg2]
        )

        logged_data = json.loads(mock_tracer.info.call_args[0][0])
        input_log = logged_data["interaction"]["input"]

        assert "SYSTEM:" in input_log
        assert "System prompt" in input_log
        assert "HUMAN:" in input_log
        assert "User question" in input_log

    @patch("core.interactions.llm_tracer")
    def test_log_interaction_extra_kwargs(self, mock_tracer):
        """Test that extra kwargs are included in log payload."""
        mock_output = MagicMock()
        mock_output.content = "Response"

        log_interaction(
            model_name="test-model",
            duration=1.0,
            output_data=mock_output,
            messages=[],
            custom_field="custom_value",
            node_type="planner"
        )

        logged_data = json.loads(mock_tracer.info.call_args[0][0])
        assert logged_data["custom_field"] == "custom_value"
        assert logged_data["node_type"] == "planner"

    @patch("core.interactions.llm_tracer")
    def test_log_interaction_timestamp_format(self, mock_tracer):
        """Test that timestamp is in ISO format with UTC timezone."""
        mock_output = MagicMock()
        mock_output.content = "Response"

        log_interaction(
            model_name="test-model",
            duration=1.0,
            output_data=mock_output,
            messages=[]
        )

        logged_data = json.loads(mock_tracer.info.call_args[0][0])
        timestamp = logged_data["timestamp"]

        # Should be parseable as ISO format
        parsed = datetime.fromisoformat(timestamp.replace("+00:00", "+00:00"))
        assert parsed.tzinfo is not None


class TestRealTelemetryService:
    """Tests for the RealTelemetryService class."""

    @patch("core.interactions.log_interaction")
    def test_capture_delegates_to_log_interaction(self, mock_log):
        """Test that capture() delegates to log_interaction."""
        service = RealTelemetryService()

        service.capture(
            model_name="test-model",
            duration=1.0,
            output_data="test",
            messages=[]
        )

        mock_log.assert_called_once_with(
            model_name="test-model",
            duration=1.0,
            output_data="test",
            messages=[]
        )