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
        # "cache_creation": 0 # Gemini Specific
    }
    
    # 1. Identify the usage object (Gemini: usage_metadata | OpenAI: usage)
    # Object extraction
    usage = getattr(raw_message, "usage_metadata", None) or getattr(raw_message, "usage", None)
    
    # Fallback Dict extraction
    if not usage and hasattr(raw_message, "get"):
        usage = raw_message.get("usage_metadata") or raw_message.get("usage")

    if not usage:
        return metrics

    # Helper to handle both object attributes and dictionary keys
    def get_val(obj, *keys):
        for key in keys:
            val = getattr(obj, key, None) if not isinstance(obj, dict) else obj.get(key)
            if val is not None: return val
        return 0

    # --- Standard metrics extraction ---
    metrics["input_tokens"] = get_val(usage, "input_tokens", "prompt_tokens")
    metrics["output_tokens"] = get_val(usage, "output_tokens", "completion_tokens")
    metrics["total_tokens"] = get_val(usage, "total_tokens")

    # --- Implicit Cache Extraction ---
    prompt_details = get_val(usage, "input_token_details", "prompt_tokens_details")
    if isinstance(prompt_details, dict):
        metrics["cache_read"] = prompt_details.get("cache_read", 0)
    else:
        metrics["cache_read"] = 0

    return metrics