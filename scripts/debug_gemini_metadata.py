from langchain_google_genai import ChatGoogleGenerativeAI
from config.env import GOOGLE_API_KEY
import os

# Ensure API Key is set
if not os.environ.get("GOOGLE_API_KEY"):
    os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY

def debug_metadata():
    print("Initializing Gemini...")
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0,
        google_api_key=GOOGLE_API_KEY
    )
    
    # Large enough prompt to trigger potential interest, though we care about the structure
    prompt = "Tell me a very short story about a robot who loves counting tokens. " * 50
    
    print("Invoking LLM...")
    response = llm.invoke(prompt)
    
    print("\n--- RESPONSE METADATA KEYS ---")
    print(response.response_metadata.keys())
    
    print("\n--- USAGE METADATA ---")
    if hasattr(response, "usage_metadata"):
        print(response.usage_metadata)
    else:
        print("No usage_metadata attribute found on AIMessage.")

    print("\n--- RAW RESPONSE METADATA (DUMP) ---")
    print(response.response_metadata)

if __name__ == "__main__":
    debug_metadata()
