import pytest
from unittest.mock import MagicMock
from utils.metrics import extract_token_metrics

def test_extract_token_metrics_gemini():
    """Test extraction from usage_metadata (standard)."""
    msg = MagicMock()
    msg.usage_metadata = {
        "input_tokens": 10, 
        "output_tokens": 20, 
        "total_tokens": 30,
        "input_token_details": {
            "cache_read": 5
        }
    }
    msg.response_metadata = {}
    
    metrics = extract_token_metrics(msg)
    assert metrics["input_tokens"] == 10
    assert metrics["cache_read"] == 5

def test_extract_token_metrics_openai():
    """Test extraction from response_metadata openai (fallback)."""
    msg = MagicMock(spec=["usage_metadata", "response_metadata"])
    msg.usage_metadata = None
    msg.response_metadata = {}
    msg.usage = {
        "prompt_tokens": 100,
        "completion_tokens": 200,
        "total_tokens": 300
    }
    
    metrics = extract_token_metrics(msg)
    assert metrics["input_tokens"] == 100
    assert metrics["output_tokens"] == 200
    assert metrics["cache_read"] == 0
