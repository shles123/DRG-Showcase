from typing import Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from core.config import (
    GOOGLE_API_KEY, 
    OPENAI_API_KEY
)

def create_llm(model: Optional[str] = None, temperature: float = 0, thinking_budget: Optional[int] = 0):
    """LLM Factory"""
    if model == 'gemini-2.5-flash':
        return ChatGoogleGenerativeAI(
                model="gemini-2.5-flash",
                # temperature=temperature,   gemini deveoper guide recommends default 1,0
                max_retries=0,
                google_api_key=GOOGLE_API_KEY,
                thinking_budget=thinking_budget
            )
    elif model == 'gemini-3-pro':
        return ChatGoogleGenerativeAI(
                model="gemini-3-pro-preview",
                temperature=temperature,
                max_retries=0,
                google_api_key=GOOGLE_API_KEY,
                thinking_budget=thinking_budget
            )
    else:
        return ChatOpenAI(
            model=model or "gpt-4o",
            temperature=temperature,
            api_key=OPENAI_API_KEY,
            thinking_budget=thinking_budget
        )