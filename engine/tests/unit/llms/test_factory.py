import pytest
from unittest.mock import patch, MagicMock
from llms.factory import create_llm

@patch("llms.factory.ChatGoogleGenerativeAI")
@patch("llms.factory.FLASH_MODEL", "gemini-3-flash-preview")
@patch("llms.factory.PRO_MODEL", "gemini-3-pro-preview")
def test_create_llm_wrappers(mock_google):
    """Test LLM factory logic."""
    
    # 1. Test Flash 3 (Explicit Override)
    create_llm(model="gemini-3-flash-preview", thinking_level="low")
    call_kwargs = mock_google.call_args[1]
    assert call_kwargs["model"] == "gemini-3-flash-preview"
    assert call_kwargs["thinking_level"] == "low"
    
    # 2. Test Flash 3 (Default)
    create_llm(model="gemini-3-flash-preview")
    call_kwargs = mock_google.call_args[1]
    assert call_kwargs["thinking_level"] == "minimal"

    # 3. Test Pro (Default)
    create_llm(model="gemini-3-pro-preview")
    call_kwargs = mock_google.call_args[1]
    assert call_kwargs["thinking_level"] == "high"

@patch("llms.factory.ChatOpenAI")
def test_create_llm_fallback(mock_openai):
    """Test fallback to OpenAI."""
    create_llm(model="unknown-model")
    mock_openai.assert_called()
