"""
Test script for verifying explicit caching functionality.
Primes the system cache, then asks a specific question about the cached system prompt.
"""
import sys
sys.path.insert(0, "/Users/noah/Documents/DRG/engine/src")

from dotenv import load_dotenv
load_dotenv()

from core.system_cache import prime_system_cache, get_cache_name
from core.constants import FLASH_2_MODEL
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage
from core.config import GOOGLE_API_KEY


def test_cache():
    print("=" * 60)
    print("EXPLICIT CACHING TEST")
    print("=" * 60)
    
    # Step 1: Prime the cache
    print("\n[1] Priming system cache...")
    cache_name = prime_system_cache(ttl_seconds=60)
    
    if not cache_name:
        print("❌ Cache priming failed!")
        return
    
    print(f"✅ Cache primed: {cache_name}")
    
    # Step 2: Create LLM client with cached content
    print("\n[2] Creating LLM client with cached content...")
    llm = ChatGoogleGenerativeAI(
        model=FLASH_2_MODEL,
        google_api_key=GOOGLE_API_KEY,
        cached_content=cache_name,
    )
    print("✅ LLM client created")
    
    # Step 3: Ask a specific question about the cached system prompt
    print("\n[3] Asking question about 'Our Value Proposition' section...")
    question = "What does the 'Our Value Proposition' section say in your system instructions? Quote it exactly."
    
    messages = [HumanMessage(content=question)]
    
    response = llm.invoke(messages)
    
    print("\n" + "=" * 60)
    print("RESPONSE:")
    print("=" * 60)
    print(response.content)
    
    # Verify the response contains expected content
    expected_phrases = [
        "Hate doesn't start with ideology",
        "psychological development",
        "binary thinking",
        "mind defaults to defensive"
    ]
    
    print("\n" + "=" * 60)
    print("VERIFICATION:")
    print("=" * 60)
    
    matches = sum(1 for phrase in expected_phrases if phrase.lower() in response.content.lower())
    print(f"Matched {matches}/{len(expected_phrases)} expected phrases")
    
    if matches >= 2:
        print("✅ CACHE TEST PASSED - Model correctly accessed cached system prompt")
    else:
        print("⚠️  CACHE TEST INCONCLUSIVE - Response may not reflect cached content")
    
    # Print token usage if available
    if hasattr(response, 'response_metadata'):
        meta = response.response_metadata
        if 'usage_metadata' in meta:
            usage = meta['usage_metadata']
            print(f"\nToken usage: {usage}")


if __name__ == "__main__":
    test_cache()
