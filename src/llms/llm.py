from langchain_openai import ChatOpenAI
from config import OPENAI_API_KEY

def create_openai_llm():
    return ChatOpenAI(model="gpt-4o-mini", temperature=0)