"""
Centralized LLM Manager with provider abstraction.
Enables single-line provider switching while maintaining a consistent API.
"""
import os
import threading
from typing import Optional, Dict, Any, List, Type
from pydantic import BaseModel
from langchain_core.language_models import BaseChatModel
from llms.providers.base import LLMProvider
from llms.providers.gemini import GeminiProvider
from llms.providers.openai import OpenAIProvider
from core.constants import DEFAULT_PROVIDER, ACTIVE_MODEL
from utils.logger import get_logger

logger = get_logger(__name__)

# Provider registry
PROVIDERS: Dict[str, type] = {
    "gemini": GeminiProvider,
    "openai": OpenAIProvider,
}


class LLMManager:
    """
    Singleton LLM Manager with pluggable provider support.
    
    Usage:
        # Default (Gemini)
        LLMManager().generate_with_schema(messages, MySchema)
        
        # Switch provider
        LLMManager().set_provider("openai")
        LLMManager().generate_with_schema(messages, MySchema)
        
        # Or via environment variable
        LLM_PROVIDER=openai python main.py
    """
    _instance = None
    _lock = threading.Lock()
    _provider: Optional[LLMProvider] = None

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(LLMManager, cls).__new__(cls)
                    cls._instance._initialize_provider()
        return cls._instance
    
    def _initialize_provider(self):
        """Initialize the provider based on environment variable or default."""
        # Environment variable overrides constants.py, which overrides hardcoded default
        provider_name = os.getenv("LLM_PROVIDER", DEFAULT_PROVIDER).lower()
        self._set_provider_internal(provider_name)
    
    def _set_provider_internal(self, provider_name: str):
        """Internal method to set provider without logging."""
        if provider_name not in PROVIDERS:
            available = ", ".join(PROVIDERS.keys())
            raise ValueError(f"Unknown provider '{provider_name}'. Available: {available}")
        
        provider_class = PROVIDERS[provider_name]
        self._provider = provider_class()
    
    def set_provider(self, provider_name: str) -> "LLMManager":
        """
        Switch to a different LLM provider.
        
        Args:
            provider_name: One of 'gemini', 'openai'
            
        Returns:
            Self for method chaining
            
        Example:
            LLMManager().set_provider("openai").generate_with_schema(...)
        """
        with self._lock:
            self._set_provider_internal(provider_name)
            logger.info(f"Switched LLM provider to: {provider_name}")
        return self
    
    @property
    def provider(self) -> LLMProvider:
        """Get the active provider instance."""
        if self._provider is None:
            self._initialize_provider()
        return self._provider
    
    @property
    def provider_name(self) -> str:
        """Get the name of the active provider."""
        return self.provider.name
    
    def get_client(
        self,
        model: Optional[str] = None,
        temperature: float = 1.0,
        **kwargs
    ) -> BaseChatModel:
        """
        Get a LangChain-compatible chat model client.
        
        Args:
            model: Model identifier (uses ACTIVE_MODEL from constants if None)
            temperature: Sampling temperature
            **kwargs: Provider-specific configuration
            
        Returns:
            LangChain BaseChatModel instance
        """
        # Always resolve to ACTIVE_MODEL - no provider defaults
        resolved_model = model or ACTIVE_MODEL
        return self.provider.get_client(model=resolved_model, temperature=temperature, **kwargs)
    
    def generate_with_schema(
        self,
        messages: List[Any],
        pydantic_class: Type[BaseModel],
        model: Optional[str] = None,
    ) -> tuple[BaseModel, Dict[str, Any]]:
        """
        Generate structured output conforming to a Pydantic schema.

        Note: Langfuse tracing is handled automatically by provider instrumentors.
        Use propagate_attributes() in calling code to add metadata to traces.

        Args:
            messages: List of LangChain message objects
            pydantic_class: Pydantic model class for structured output
            model: Model identifier (uses ACTIVE_MODEL from constants if None)

        Returns:
            Tuple of (parsed Pydantic object, metadata dict with usage info)
        """
        # Always resolve to ACTIVE_MODEL - no provider defaults
        resolved_model = model or ACTIVE_MODEL
        return self.provider.generate_with_schema(
            messages=messages,
            pydantic_class=pydantic_class,
            model=resolved_model,
        )

    async def generate_with_schema_async(
        self,
        messages: List[Any],
        pydantic_class: Type[BaseModel],
        model: Optional[str] = None,
    ) -> tuple[BaseModel, Dict[str, Any]]:
        """
        Async version of generate_with_schema.

        Uses native provider async if available, otherwise wraps sync in executor.
        """
        import asyncio

        resolved_model = model or ACTIVE_MODEL

        # Try native async first
        try:
            return await self.provider.generate_with_schema_async(
                messages=messages,
                pydantic_class=pydantic_class,
                model=resolved_model,
            )
        except NotImplementedError:
            # Fallback: run sync version in thread pool
            loop = asyncio.get_running_loop()
            return await loop.run_in_executor(
                None,
                lambda: self.provider.generate_with_schema(
                    messages=messages,
                    pydantic_class=pydantic_class,
                    model=resolved_model,
                )
            )
    
    def get_default_model(self) -> str:
        """Get the default model for the active provider."""
        return ACTIVE_MODEL
    
    def prime_cache(self, ttl_seconds: int = 1800) -> Optional[str]:
        """
        Prime the provider's cache for system prompts.
        
        Args:
            ttl_seconds: Cache time-to-live in seconds
            
        Returns:
            Cache identifier if supported, None otherwise
        """
        return self.provider.prime_cache(ttl_seconds=ttl_seconds)
    
    def get_cache_name(self) -> Optional[str]:
        """Get the active cache identifier."""
        return self.provider.get_cache_name()


# Convenience function for static access
def get_llm_manager() -> LLMManager:
    """Get the singleton LLMManager instance."""
    return LLMManager()
