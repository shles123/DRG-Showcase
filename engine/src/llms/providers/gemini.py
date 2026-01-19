"""
Gemini provider implementation.
Wraps Google's Gemini models with support for structured output, caching, and thinking modes.
"""
from typing import Any, Dict, List, Optional, Type

from pydantic import BaseModel
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from google import genai
from google.genai import types

from langfuse import get_client as get_langfuse_client

from llms.providers.base import LLMProvider
from core.config import GOOGLE_API_KEY
from core.constants import (
    FLASH_2_MODEL, FLASH_3_MODEL, PRO_MODEL, ACTIVE_MODEL,
    DEFAULT_MAX_RETRIES, THINKING_BUDGET,
    FLASH_THINKING_LEVEL, PRO_THINKING_LEVEL
)
from core.prompt_loader import get_global_system_context
from utils.logger import get_logger

logger = get_logger(__name__)


class GeminiProvider(LLMProvider):
    """
    Google Gemini provider implementation.
    Supports 2.5 Flash, 3 Flash, and 3 Pro models with thinking configurations.
    """
    
    SUPPORTED_MODELS = [FLASH_2_MODEL, FLASH_3_MODEL, PRO_MODEL]
    
    def __init__(self):
        if not GOOGLE_API_KEY:
            raise ValueError("GOOGLE_API_KEY is required for GeminiProvider")
        self._genai_client = genai.Client(api_key=GOOGLE_API_KEY)
        self._cache_name: Optional[str] = None
        self._clients: Dict[str, BaseChatModel] = {}
    
    @property
    def name(self) -> str:
        return "gemini"
    
    @property
    def supported_models(self) -> List[str]:
        return self.SUPPORTED_MODELS
    
    def get_default_model(self) -> str:
        return ACTIVE_MODEL
    
    def get_client(
        self,
        model: Optional[str] = None,
        temperature: float = 1.0,
        **kwargs
    ) -> BaseChatModel:
        """Get a cached LangChain ChatGoogleGenerativeAI client."""
        if model is None:
            raise ValueError("Model must be provided - use LLMManager to get ACTIVE_MODEL")
        key = f"{model}:{temperature}"
        
        if key not in self._clients:
            self._clients[key] = self._create_client(model, temperature, **kwargs)
        return self._clients[key]
    
    def _create_client(
        self,
        model: str,
        temperature: float,
        **kwargs
    ) -> BaseChatModel:
        """Create a new LangChain Gemini client with appropriate config."""
        thinking_budget = kwargs.get("thinking_budget")
        thinking_level = kwargs.get("thinking_level")
        cached_content = kwargs.get("cached_content")
        
        common_kwargs = {
            "google_api_key": GOOGLE_API_KEY,
            "max_retries": DEFAULT_MAX_RETRIES,
        }
        
        if cached_content:
            common_kwargs["cached_content"] = cached_content

        # Gemini 2.5 uses thinking_budget
        if model == FLASH_2_MODEL:
            return ChatGoogleGenerativeAI(
                model=model,
                thinking_budget=thinking_budget if thinking_budget else THINKING_BUDGET,
                **common_kwargs
            )
        # Gemini 3 Flash uses thinking_level
        elif model == FLASH_3_MODEL:
            return ChatGoogleGenerativeAI(
                model=model,
                thinking_level=thinking_level if thinking_level else FLASH_THINKING_LEVEL,
                **common_kwargs
            )
        # Gemini 3 Pro uses thinking_level
        elif model == PRO_MODEL:
            return ChatGoogleGenerativeAI(
                model=model,
                thinking_level=thinking_level if thinking_level else PRO_THINKING_LEVEL,
                **common_kwargs
            )
        else:
            # Fallback for unknown models
            return ChatGoogleGenerativeAI(
                model=model,
                **common_kwargs
            )
    
    def generate_with_schema(
        self,
        messages: List[Any],
        pydantic_class: Type[BaseModel],
        model: Optional[str] = None,
    ) -> tuple[BaseModel, Dict[str, Any]]:
        """
        Generate structured output using Gemini's response_schema.
        Uses explicit cached_content when available, falls back to system_instruction.

        Note: Langfuse tracing is handled manually with proper cache_read_input_tokens tracking.
        Use propagate_attributes() in calling code to add metadata to traces.
        """
        if model is None:
            raise ValueError("Model must be provided - use LLMManager to get ACTIVE_MODEL")
        cached_content = self._cache_name
        
        # 1. Separate System Messages and User/Model Contents
        system_instructions = []
        contents = []

        for msg in messages:
            if isinstance(msg, SystemMessage):
                if not cached_content:
                    system_instructions.append(msg.content)
                else:
                    # When using cache, we cannot use system_instruction field.
                    # Treat additional system messages as User messages to ensure they are seen.
                    contents.append(types.Content(role="user", parts=[types.Part(text=msg.content)]))
            elif isinstance(msg, HumanMessage):
                contents.append(types.Content(role="user", parts=[types.Part(text=msg.content)]))
            elif isinstance(msg, AIMessage):
                contents.append(types.Content(role="model", parts=[types.Part(text=msg.content)]))

        # 2. Prepare Schema (Pydantic -> Gemini)
        schema = pydantic_class.model_json_schema()
        target_schema = self._convert_pydantic_schema_to_gemini(schema)
        
        # 3. Build Config
        # Configure thinking parameters based on model
        thinking_config = None
        if model == FLASH_2_MODEL:
            thinking_config = types.ThinkingConfig(thinking_budget=THINKING_BUDGET)
            
        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=target_schema,
            thinking_config=thinking_config,
            temperature=0.0
        )
        
        if cached_content:
            config.cached_content = cached_content
            logger.debug(f"Using explicit cached_content: {cached_content}")
        else:
            full_system_instruction = "\n\n".join(system_instructions)
            config.system_instruction = full_system_instruction
            logger.debug("No explicit cache, using system_instruction")
        
        # 4. Make the call
        response = self._genai_client.models.generate_content(
            model=model,
            contents=contents,
            config=config,
        )
        
        # 5. Parse Response & Verify Cache
        cached_tokens = (response.usage_metadata.cached_content_token_count or 0) if response.usage_metadata else 0
        if cached_tokens > 0:
            logger.debug(f"✅ Cache Hit! Saved {cached_tokens} tokens.")
            
        # Build metadata dict
        usage_dict = {}
        prompt_tokens = 0
        completion_tokens = 0
        total_tokens = 0
        if response.usage_metadata:
            prompt_tokens = getattr(response.usage_metadata, 'prompt_token_count', 0) or 0
            completion_tokens = getattr(response.usage_metadata, 'candidates_token_count', 0) or 0
            total_tokens = getattr(response.usage_metadata, 'total_token_count', 0) or 0
            usage_dict = {
                "prompt_token_count": prompt_tokens,
                "candidates_token_count": completion_tokens,
                "total_token_count": total_tokens,
                "cached_content_token_count": cached_tokens,
            }

        metadata = {
            "usage_metadata": usage_dict,
            "model": model,
            "cached": cached_tokens > 0,
            "cached_tokens": cached_tokens
        }

        # Build input messages for Langfuse tracing
        input_messages_for_trace = []
        for msg in messages:
            if isinstance(msg, SystemMessage):
                input_messages_for_trace.append({"role": "system", "content": msg.content})
            elif isinstance(msg, HumanMessage):
                input_messages_for_trace.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                input_messages_for_trace.append({"role": "assistant", "content": msg.content})

        # Log to Langfuse with proper nesting under current span context
        try:
            langfuse = get_langfuse_client()
            with langfuse.start_as_current_observation(
                as_type="generation",
                name=f"gemini:{pydantic_class.__name__}",
                model=model,
                input=input_messages_for_trace,
            ) as generation:
                generation.update(
                    output=response.text,
                    usage_details={
                        "input": prompt_tokens - cached_tokens,  # Non-cached input tokens
                        "output": completion_tokens,
                        "cache_read_input_tokens": cached_tokens,
                    },
                    metadata={
                        "schema": pydantic_class.__name__,
                        "provider": self.name,
                        "using_explicit_cache": cached_content is not None,
                        "temperature": 0.0,
                        "thinking_config": {
                            "thinking_budget": THINKING_BUDGET if model == FLASH_2_MODEL else None,
                        } if model == FLASH_2_MODEL else None,
                        "cached_tokens": cached_tokens,
                    }
                )
        except Exception as e:
            logger.debug(f"Failed to log to Langfuse: {e}")

        try:
            return pydantic_class.model_validate_json(response.text), metadata
        except Exception as e:
            logger.error(f"Failed to parse structured output: {e}\nResponse text: {response.text}")
            raise ValueError(f"Failed to parse structured output: {e}")

    async def generate_with_schema_async(
        self,
        messages: List[Any],
        pydantic_class: Type[BaseModel],
        model: Optional[str] = None,
    ) -> tuple[BaseModel, Dict[str, Any]]:
        """
        Async version of generate_with_schema using GenAI SDK's async API.

        Note: Langfuse tracing is handled manually with proper cache_read_input_tokens tracking.
        Use propagate_attributes() in calling code to add metadata to traces.
        """
        if model is None:
            raise ValueError("Model must be provided - use LLMManager to get ACTIVE_MODEL")
        cached_content = self._cache_name

        # 1. Separate System Messages and User/Model Contents
        system_instructions = []
        contents = []

        for msg in messages:
            if isinstance(msg, SystemMessage):
                if not cached_content:
                    system_instructions.append(msg.content)
            elif isinstance(msg, HumanMessage):
                contents.append(types.Content(role="user", parts=[types.Part(text=msg.content)]))
            elif isinstance(msg, AIMessage):
                contents.append(types.Content(role="model", parts=[types.Part(text=msg.content)]))

        # 2. Prepare Schema (Pydantic -> Gemini)
        schema = pydantic_class.model_json_schema()
        target_schema = self._convert_pydantic_schema_to_gemini(schema)
        
        # 3. Build Config
        thinking_config = None
        if model == FLASH_2_MODEL:
            thinking_config = types.ThinkingConfig(thinking_budget=THINKING_BUDGET)
            
        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=target_schema,
            thinking_config=thinking_config,
            temperature=0.0
        )
        
        if cached_content:
            config.cached_content = cached_content
            logger.debug(f"Using explicit cached_content: {cached_content}")
        else:
            full_system_instruction = "\n\n".join(system_instructions)
            config.system_instruction = full_system_instruction
            logger.debug("No explicit cache, using system_instruction")
        
        # 4. Make the async call with timeout
        import asyncio
        try:
            response = await asyncio.wait_for(
                self._genai_client.aio.models.generate_content(
                    model=model,
                    contents=contents,
                    config=config,
                ),
                timeout=20.0
            )
        except asyncio.TimeoutError:
            logger.error("Async generate_content timed out after 20 seconds")
            raise TimeoutError("Gemini API async call timed out after 20 seconds")
        
        # 5. Parse Response & Verify Cache
        cached_tokens = (response.usage_metadata.cached_content_token_count or 0) if response.usage_metadata else 0
        if cached_tokens > 0:
            logger.debug(f"✅ Cache Hit! Saved {cached_tokens} tokens.")
            
        # Build metadata dict
        usage_dict = {}
        prompt_tokens = 0
        completion_tokens = 0
        total_tokens = 0
        if response.usage_metadata:
            prompt_tokens = getattr(response.usage_metadata, 'prompt_token_count', 0) or 0
            completion_tokens = getattr(response.usage_metadata, 'candidates_token_count', 0) or 0
            total_tokens = getattr(response.usage_metadata, 'total_token_count', 0) or 0
            usage_dict = {
                "prompt_token_count": prompt_tokens,
                "candidates_token_count": completion_tokens,
                "total_token_count": total_tokens,
                "cached_content_token_count": cached_tokens,
            }
        
        metadata = {
            "usage_metadata": usage_dict,
            "model": model,
            "cached": cached_tokens > 0,
            "cached_tokens": cached_tokens
        }

        # Build input messages for Langfuse tracing
        input_messages_for_trace = []
        for msg in messages:
            if isinstance(msg, SystemMessage):
                input_messages_for_trace.append({"role": "system", "content": msg.content})
            elif isinstance(msg, HumanMessage):
                input_messages_for_trace.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                input_messages_for_trace.append({"role": "assistant", "content": msg.content})

        # Log to Langfuse with proper nesting under current span context
        try:
            langfuse = get_langfuse_client()
            with langfuse.start_as_current_observation(
                as_type="generation",
                name=f"gemini:{pydantic_class.__name__}",
                model=model,
                input=input_messages_for_trace,
            ) as generation:
                generation.update(
                    output=response.text,
                    usage_details={
                        "input": prompt_tokens - cached_tokens,  # Non-cached input tokens
                        "output": completion_tokens,
                        "cache_read_input_tokens": cached_tokens,
                    },
                    metadata={
                        "schema": pydantic_class.__name__,
                        "provider": self.name,
                        "using_explicit_cache": cached_content is not None,
                        "temperature": 0.0,
                        "thinking_config": {
                            "thinking_budget": THINKING_BUDGET if model == FLASH_2_MODEL else None,
                        } if model == FLASH_2_MODEL else None,
                        "cached_tokens": cached_tokens,
                    }
                )
        except Exception as e:
            logger.debug(f"Failed to log to Langfuse: {e}")

        try:
            return pydantic_class.model_validate_json(response.text), metadata
        except Exception as e:
            logger.error(f"Failed to parse structured output: {e}\nResponse text: {response.text}")
            raise ValueError(f"Failed to parse structured output: {e}")

    def _convert_pydantic_schema_to_gemini(self, schema: dict) -> dict:
        """Convert Pydantic JSON schema to Gemini-compatible format."""
        def convert_type(t):
            type_map = {
                "string": "STRING",
                "integer": "INTEGER", 
                "number": "NUMBER",
                "boolean": "BOOLEAN",
                "array": "ARRAY",
                "object": "OBJECT",
            }
            return type_map.get(t, "STRING")
        
        def process_properties(props, defs):
            result = {}
            for name, prop in props.items():
                if "$ref" in prop:
                    ref_name = prop["$ref"].split("/")[-1]
                    ref_schema = defs.get(ref_name, {})
                    result[name] = process_schema(ref_schema, defs)
                else:
                    result[name] = process_schema(prop, defs)
            return result
        
        def process_schema(s, defs):
            processed = {}
            if "type" in s:
                processed["type"] = convert_type(s["type"])
            if "description" in s:
                processed["description"] = s["description"]
            if "properties" in s:
                processed["properties"] = process_properties(s["properties"], defs)
            if "required" in s:
                processed["required"] = s["required"]
            if "items" in s:
                items = s["items"]
                if "$ref" in items:
                    ref_name = items["$ref"].split("/")[-1]
                    ref_schema = defs.get(ref_name, {})
                    processed["items"] = process_schema(ref_schema, defs)
                else:
                    processed["items"] = process_schema(items, defs)
            return processed
        
        defs = schema.get("$defs", {})
        return process_schema(schema, defs)
    
    def prime_cache(self, ttl_seconds: int = 1800) -> Optional[str]:
        """Create an explicit cache for the global system prompt."""
        if self._cache_name:
            logger.info("System cache already primed.")
            return self._cache_name
        
        try:
            system_prompt = get_global_system_context()
            
            cache = self._genai_client.caches.create(
                model=ACTIVE_MODEL,
                config=types.CreateCachedContentConfig(
                    system_instruction=system_prompt,
                    ttl=f"{ttl_seconds}s",
                )
            )
            
            self._cache_name = cache.name
            logger.info(f"✅ System cache primed: {self._cache_name}")
            return self._cache_name
            
        except Exception as e:
            logger.error(f"❌ Cache priming failed: {e}")
            return None
    
    def get_cache_name(self) -> Optional[str]:
        """Return the active cache name."""
        return self._cache_name
