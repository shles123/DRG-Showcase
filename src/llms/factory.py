from typing import Optional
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
    DEFAULT_TEMPERATURE
)

def create_llm(
    model: Optional[str] = None, 
    max_retries: int = DEFAULT_MAX_RETRIES,
    temperature: float = DEFAULT_TEMPERATURE,
    thinking_budget: Optional[int] = 0
):

    # Google Models
    if model in [FLASH_MODEL, PRO_MODEL]:
        # Logic to choose between budget (2.5) and level (3.0+)
        is_gemini_3 = "gemini-3" in model
        
        return ChatGoogleGenerativeAI(
            model=model,
            max_retries=max_retries,
            google_api_key=GOOGLE_API_KEY,
            # Use budget for 2.5 Flash, level for 3.0 Pro
            thinking_budget=thinking_budget if not is_gemini_3 else None,
            thinking_level="medium" if is_gemini_3 else None 
        )
    else:
        return ChatOpenAI(
            model=FALLBACK_MODEL,
            temperature=temperature,
            api_key=OPENAI_API_KEY,
        )