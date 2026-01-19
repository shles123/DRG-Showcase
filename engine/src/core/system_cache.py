"""
System cache management delegating to the active LLM provider.
"""
from typing import Optional
from utils.logger import get_logger

logger = get_logger(__name__)


def prime_system_cache(ttl_seconds: int = 1800) -> Optional[str]:
    """
    Prime the system cache for the global system prompt.
    Delegates to the active LLM provider's cache implementation.
    
    Args:
        ttl_seconds: Cache time-to-live in seconds (default: 30 minutes)
        
    Returns:
        Cache identifier string, or None if caching not supported
    """
    from llms.llm_manager import LLMManager
    return LLMManager().prime_cache(ttl_seconds=ttl_seconds)


def get_cache_name() -> Optional[str]:
    """
    Get the active cache identifier from the current provider.
    
    Returns:
        Cache name if primed, None otherwise
    """
    from llms.llm_manager import LLMManager
    return LLMManager().get_cache_name()
