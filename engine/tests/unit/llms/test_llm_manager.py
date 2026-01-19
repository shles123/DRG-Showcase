import pytest
from unittest.mock import patch, MagicMock
from llms.llm_manager import LLMManager
from core.constants import (
    FLASH_2_MODEL, FLASH_3_MODEL, PRO_MODEL, 
    DEFAULT_TEMPERATURE, THINKING_BUDGET
)

@pytest.fixture(autouse=True)
def reset_singleton():
    """Reset singleton state before each test."""
    LLMManager._instance = None
    LLMManager._clients = {}
    yield
    LLMManager._instance = None
    LLMManager._clients = {}

def test_singleton_pattern():
    """Verify LLMManager behaves as a Singleton."""
    m1 = LLMManager()
    m2 = LLMManager()
    assert m1 is m2

def test_get_client_caching():
    """Verify clients are cached by model parameters via LLMManager."""
    manager = LLMManager()
    manager.set_provider("gemini")
    
    # Spy on the provider's _create_client method
    # Note: we wrap the original method to ensure it returns a valid object if needed, 
    # but here we just want to count calls and check return identity.
    # Actually, simplistic mock is safer if we don't depend on real API keys.
    
    with patch.object(manager.provider, '_create_client', side_effect=lambda *args, **kwargs: MagicMock()) as mock_create:
        
        # First Call
        c1 = manager.get_client(model="test-model", temperature=0.5)
        
        # Second Call (Same params)
        c2 = manager.get_client(model="test-model", temperature=0.5)
        
        # Third Call (Diff params)
        c3 = manager.get_client(model="test-model", temperature=0.7)
        
        assert c1 is c2
        assert c1 is not c3
        assert mock_create.call_count == 2 # Called for (0.5) and (0.7)

@patch("llms.providers.gemini.ChatGoogleGenerativeAI")
def test_create_google_models(mock_google_class):
    """Test creation logic for Google models (Flash 2, 3, Pro)."""
    manager = LLMManager()
    manager.set_provider("gemini")
    
    # 1. Flash 2 (Uses thinking_budget)
    manager.get_client(model=FLASH_2_MODEL)
    _, kwargs = mock_google_class.call_args_list[0]
    assert kwargs["model"] == FLASH_2_MODEL
    assert "thinking_budget" in kwargs
    
    # 2. Flash 3 (Uses thinking_level)
    manager.get_client(model=FLASH_3_MODEL)
    _, kwargs = mock_google_class.call_args_list[1]
    assert kwargs["model"] == FLASH_3_MODEL
    assert "thinking_level" in kwargs
    
    # 3. Pro (Uses thinking_level)
    manager.get_client(model=PRO_MODEL)
    _, kwargs = mock_google_class.call_args_list[2]
    assert kwargs["model"] == PRO_MODEL
    assert "thinking_level" in kwargs

