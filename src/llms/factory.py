from typing import Optional
from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from core.config import (
    GOOGLE_API_KEY, 
    OPENAI_API_KEY
)
from core.constants import (
    FLASH_MODEL,
    PRO_MODEL,
    FALLBACK_MODEL,
    DEFAULT_MAX_RETRIES,
    DEFAULT_TEMPERATURE,
    FLASH_THINKING_LEVEL,
    PRO_THINKING_LEVEL
)

def create_llm(
    model: Optional[str] = None, 
    max_retries: int = DEFAULT_MAX_RETRIES,
    temperature: float = DEFAULT_TEMPERATURE,
    thinking_level: Optional[str] = None
):

    # Google Models
    if model in [FLASH_MODEL, PRO_MODEL]:
        
        # Determine default level if not provided
        if thinking_level is None:
            if model == FLASH_MODEL:
                thinking_level = FLASH_THINKING_LEVEL
            elif model == PRO_MODEL:
                thinking_level = PRO_THINKING_LEVEL
        
        return ChatGoogleGenerativeAI(
            model=model,
            max_retries=max_retries,
            google_api_key=GOOGLE_API_KEY,
            thinking_level=thinking_level
        )
    else:
        return ChatOpenAI(
            model=FALLBACK_MODEL,
            temperature=temperature,
            api_key=OPENAI_API_KEY,
        )

class RealLLMFactory:
    def create(self, model: str = FLASH_MODEL, temperature: float = DEFAULT_TEMPERATURE) -> BaseChatModel:
        return create_llm(model=model, temperature=temperature)