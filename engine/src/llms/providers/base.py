"""
Abstract base class for LLM providers.
All provider implementations must inherit from this class.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Type

from pydantic import BaseModel
from langchain_core.language_models import BaseChatModel


class LLMProvider(ABC):
    """
    Abstract interface for LLM providers.
    Enables single-line provider switching while maintaining consistent API.
    """
    
    @abstractmethod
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
            model: Model identifier (provider-specific)

        Returns:
            Tuple of (parsed Pydantic object, metadata dict with usage info)
        """
        pass

    async def generate_with_schema_async(
        self,
        messages: List[Any],
        pydantic_class: Type[BaseModel],
        model: Optional[str] = None,
    ) -> tuple[BaseModel, Dict[str, Any]]:
        """
        Async version of generate_with_schema.

        Default implementation raises NotImplementedError.
        Providers with native async support should override this.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} does not implement generate_with_schema_async"
        )
    
    @abstractmethod
    def get_client(
        self,
        model: Optional[str] = None,
        temperature: float = 1.0,
        **kwargs
    ) -> BaseChatModel:
        """
        Get a LangChain-compatible chat model client.
        
        Args:
            model: Model identifier (uses default if None)
            temperature: Sampling temperature
            **kwargs: Provider-specific configuration
            
        Returns:
            LangChain BaseChatModel instance
        """
        pass
    
    @abstractmethod
    def get_default_model(self) -> str:
        """
        Get the default model identifier for this provider.
        
        Returns:
            Default model name string
        """
        pass
    
    @abstractmethod
    def prime_cache(self, ttl_seconds: int = 1800) -> Optional[str]:
        """
        Prime the provider's cache for the global system prompt.
        
        Args:
            ttl_seconds: Cache time-to-live in seconds
            
        Returns:
            Cache identifier string, or None if caching not supported
        """
        pass
    
    @abstractmethod
    def get_cache_name(self) -> Optional[str]:
        """
        Get the active cache identifier.
        
        Returns:
            Cache name if primed, None otherwise
        """
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name identifier (e.g., 'gemini', 'openai')"""
        pass
    
    @property
    @abstractmethod
    def supported_models(self) -> List[str]:
        """List of models supported by this provider"""
        pass
