from typing import Optional
from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from core.config import (
    GOOGLE_API_KEY, 
    OPENAI_API_KEY
)
from core.constants import (
    FLASH_2_MODEL,
    FLASH_3_MODEL,
    PRO_MODEL,
    FALLBACK_MODEL,
    DEFAULT_MAX_RETRIES,
    DEFAULT_TEMPERATURE,
    THINKING_BUDGET,
    FLASH_THINKING_LEVEL,
    PRO_THINKING_LEVEL
)

# All supported Google models
GOOGLE_MODELS = [FLASH_2_MODEL, FLASH_3_MODEL, PRO_MODEL]

def create_llm(
    model: Optional[str] = None, 
    max_retries: int = DEFAULT_MAX_RETRIES,
    temperature: float = DEFAULT_TEMPERATURE,
    thinking_level: Optional[str] = None,
    thinking_budget: Optional[int] = None
):

    # Google Models
    if model in GOOGLE_MODELS:
        
        # Gemini 2.5 models use thinking_budget
        if model == FLASH_2_MODEL:
            return ChatGoogleGenerativeAI(
                model=model,
                max_retries=max_retries,
                google_api_key=GOOGLE_API_KEY,
                thinking_budget=thinking_budget if thinking_budget is not None else THINKING_BUDGET
            )
        
        # Gemini 3 models use thinking_level
        if thinking_level is None:
            if model == FLASH_3_MODEL:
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
    def create(self, model: str = FLASH_2_MODEL, temperature: float = DEFAULT_TEMPERATURE) -> BaseChatModel:
        return create_llm(model=model, temperature=temperature)