def extract_token_metrics(raw_message):
    """
    Normalized token extraction for OpenAI (GPT-4o) and Google (Gemini).
    Handles standard usage and Gemini-specific cache hits.
    """
    metrics = {
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "cache_read": 0,    # Gemini Specific
        "cache_creation": 0 # Gemini Specific
    }
    
    # 'usage_metadata' for Gemini and Newer LangChain
    usage = getattr(raw_message, "usage_metadata", None)
    
    # Fallback for OpenAI
    if not usage:
         usage = raw_message.response_metadata.get("token_usage", {})
         
    if usage:
        metrics["input_tokens"] = usage.get("input_tokens") or usage.get("prompt_tokens", 0)
        metrics["output_tokens"] = usage.get("output_tokens") or usage.get("completion_tokens", 0)
        metrics["total_tokens"] = usage.get("total_tokens", 0)
        
        # Extract Gemini Cache Hits (if available)
        metrics["cache_read"] = usage.get("cache_read_input_tokens", 0) 
        metrics["cache_creation"] = usage.get("cache_creation_input_tokens", 0)

    return metrics