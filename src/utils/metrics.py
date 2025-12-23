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
    
    usage = None

    # 1. Try standard attribute (Newer LangChain)
    if hasattr(raw_message, "usage_metadata") and raw_message.usage_metadata:
        usage = raw_message.usage_metadata

    # 2. Fallback: Check inside response_metadata
    # Gemini often hides the dict here under 'usage_metadata' or 'token_usage'
    elif hasattr(raw_message, "response_metadata"):
        meta = raw_message.response_metadata
        usage = meta.get("usage_metadata") or meta.get("token_usage")

    if usage:
        # Normalize Keys (Gemini uses 'input_tokens', OpenAI uses 'prompt_tokens')
        metrics["input_tokens"] = usage.get("input_tokens") or usage.get("prompt_tokens", 0)
        metrics["output_tokens"] = usage.get("output_tokens") or usage.get("completion_tokens", 0)
        metrics["total_tokens"] = usage.get("total_tokens", 0)

        # Extract Gemini Cache Hits (usually nested in input_token_details)
        # Note: 'input_token_details' might be a dict or object depending on version
        input_details = usage.get("input_token_details", {})
        if isinstance(input_details, dict):
             metrics["cache_read"] = input_details.get("cache_read", 0) or input_details.get("cache_read_count", 0)
        
        metrics["cache_creation"] = usage.get("cache_creation_input_tokens", 0)

    return metrics