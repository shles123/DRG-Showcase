import pytest
from unittest.mock import MagicMock, patch

@pytest.fixture(autouse=True)
def mock_telemetry():
    """
    Automatically mocks logging and metrics for all unit tests.
    This removes the need to patch log_interaction and extract_token_metrics in every test.
    """
    with patch("graph.nodes.executor.log_interaction"), \
         patch("graph.nodes.executor.extract_token_metrics"), \
         patch("graph.nodes.aggregator.log_interaction"), \
         patch("graph.nodes.aggregator.extract_token_metrics"):
        yield

@pytest.fixture
def mock_llm_result():
    """
    Creates a standardized mock for LLM results.
    """
    def _create(parsed_obj=None, raw_content="Mock content"):
        mock_res = MagicMock()
        mock_res.parsed = parsed_obj
        mock_res.raw = MagicMock(content=raw_content)
        mock_res.model_dump.return_value = parsed_obj.model_dump() if parsed_obj else {}
        return mock_res
    return _create
