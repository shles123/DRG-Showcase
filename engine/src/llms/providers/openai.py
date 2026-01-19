"""
OpenAI provider implementation.
Wraps OpenAI models with support for structured output via response_format.
"""
import json
import time
from typing import Any, Dict, List, Optional, Type
from langfuse import get_client as get_langfuse_client
from pydantic import BaseModel
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_openai import ChatOpenAI

from llms.providers.base import LLMProvider
from core.config import OPENAI_API_KEY
from core.constants import (
    DEFAULT_MAX_RETRIES,
    GPT4O_MODEL,
    GPT4O_MINI_MODEL,
    GPT4_TURBO_MODEL
)
from utils.logger import get_logger

logger = get_logger(__name__)


class OpenAIProvider(LLMProvider):
    """
    OpenAI provider implementation.
    Supports GPT-4o, GPT-4o-mini, and GPT-4-turbo models.
    """
    
    SUPPORTED_MODELS = [GPT4O_MODEL, GPT4O_MINI_MODEL, GPT4_TURBO_MODEL]
    
    def __init__(self):
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required for OpenAIProvider")
        self._clients: Dict[str, BaseChatModel] = {}
    
    @property
    def name(self) -> str:
        return "openai"
    
    @property
    def supported_models(self) -> List[str]:
        return self.SUPPORTED_MODELS
    
    def get_default_model(self) -> str:
        from core.constants import ACTIVE_MODEL
        return ACTIVE_MODEL
    
    def get_client(
        self,
        model: Optional[str] = None,
        temperature: float = 1.0,
        **kwargs
    ) -> BaseChatModel:
        """Get a cached LangChain ChatOpenAI client."""
        if model is None:
            raise ValueError("Model must be provided - use LLMManager to get ACTIVE_MODEL")
        key = f"{model}:{temperature}"
        
        if key not in self._clients:
            self._clients[key] = ChatOpenAI(
                model=model,
                temperature=temperature,
                api_key=OPENAI_API_KEY,
                max_retries=DEFAULT_MAX_RETRIES,
            )
        return self._clients[key]
    
    def generate_with_schema(
        self,
        messages: List[Any],
        pydantic_class: Type[BaseModel],
        model: Optional[str] = None,
        trace_name: Optional[str] = None,
    ) -> tuple[BaseModel, Dict[str, Any]]:
        """
        Generate structured output using OpenAI's with_structured_output.
        """
        
        if model is None:
            raise ValueError("Model must be provided - use LLMManager to get ACTIVE_MODEL")
        
        # Build input messages for tracing
        input_messages_for_trace = []
        for msg in messages:
            if isinstance(msg, SystemMessage):
                input_messages_for_trace.append({"role": "system", "content": msg.content})
            elif isinstance(msg, HumanMessage):
                input_messages_for_trace.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                input_messages_for_trace.append({"role": "assistant", "content": msg.content})
        
        # Create structured output client
        client = self.get_client(model=model, temperature=0.0)
        structured_client = client.with_structured_output(pydantic_class, method="json_schema", strict=True, include_raw=True)
        
        # Make the call with include_raw=True to get metadata
        start = time.perf_counter()
        result = structured_client.invoke(messages)
        duration = time.perf_counter() - start
        
        # Extract usage metadata from the raw response
        # OpenAI returns this in usage_metadata
        usage_metadata = getattr(result['raw'], "usage_metadata", {}) or {}
        
        input_tokens = usage_metadata.get("input_tokens", 0)
        output_tokens = usage_metadata.get("output_tokens", 0)
        total_tokens = usage_metadata.get("total_tokens", 0)
        
        cached_tokens = usage_metadata.get("input_token_details", {}).get("cache_read", 0)
        
        metadata = {
            "usage_metadata": {
                "prompt_token_count": input_tokens,
                "candidates_token_count": output_tokens,
                "total_token_count": total_tokens,
                "cached_content_token_count": cached_tokens,
            },
            "model": model,
            "cached": cached_tokens > 0,
            "cached_tokens": cached_tokens,
            "duration": duration,
        }
        
        # Log to Langfuse with proper nesting under current span context
        try:
            langfuse = get_langfuse_client()
            with langfuse.start_as_current_observation(
                as_type="generation",
                name=trace_name or f"openai:{pydantic_class.__name__}",
                model=model,
                input=input_messages_for_trace,
            ) as generation:
                generation.update(
                    output=result['parsed'].model_dump_json() if hasattr(result['parsed'], 'model_dump_json') else str(result['parsed']),
                    usage_details={
                        "input": input_tokens,
                        "output": output_tokens,
                        "cache_read_input_tokens": cached_tokens,
                    },
                    metadata={
                        "schema": pydantic_class.__name__,
                        "provider": self.name,
                        "temperature": 0.0,
                        "cached_tokens": cached_tokens,
                    }
                )
        except Exception as e:
            logger.debug(f"Failed to log to Langfuse: {e}")
        
        return result['parsed'], metadata
    
    def prime_cache(self, ttl_seconds: int = 1800) -> Optional[str]:
        """
        OpenAI does not support explicit system prompt caching.
        Returns None (no-op).
        """
        logger.debug("OpenAI provider does not support explicit cache priming")
        return None
    
    def get_cache_name(self) -> Optional[str]:
        """OpenAI does not use cache names."""
        return None
