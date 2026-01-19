import json
import logging
from datetime import datetime, timezone

# Get the tracer once at the module level
llm_tracer = logging.getLogger("llm_tracer")


def log_interaction(
    model_name: str, 
    duration: float, 
    output_data, 
    messages: list, 
    step_order: int = None,
    **kwargs
) -> None:
    """
    Standardized logging of LLM interactions.
    """
    
    # NOTE: Safely extract text (handles LangChain messages or raw strings)
    output_text = output_data.content if hasattr(output_data, 'content') else str(output_data)
    
    input_log = ""
    for m in messages:
        role = m.type.upper() if hasattr(m, 'type') else "UNKNOWN"
        content = m.content if hasattr(m, 'content') else str(m)
        input_log += f"{role}:\n{content}\n\n---\n\n"

    # Extract token metrics from kwargs if present
    raw_metrics = kwargs.pop("metrics", {})
    cached = kwargs.pop("cached", False)
    
    # Normalize metrics - handle both Gemini SDK format and extract_token_metrics format
    # Gemini SDK: prompt_token_count, candidates_token_count, total_token_count, cached_content_token_count
    # extract_token_metrics: input_tokens, output_tokens, total_tokens, cache_read
    prompt_tokens = (
        raw_metrics.get("prompt_token_count") or 
        raw_metrics.get("input_tokens") or 
        0
    )
    completion_tokens = (
        raw_metrics.get("candidates_token_count") or 
        raw_metrics.get("output_tokens") or 
        0
    )
    total_tokens = (
        raw_metrics.get("total_token_count") or 
        raw_metrics.get("total_tokens") or 
        0
    )
    cached_tokens = (
        raw_metrics.get("cached_content_token_count") or 
        raw_metrics.get("cache_read") or 
        0
    )
    
    # Keep backward compatibility - use 'metrics' key for dashboard
    metrics = {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "cached_tokens": cached_tokens,
        "cache_hit": cached or cached_tokens > 0,
    }

    log_payload = {
        "latency_sec": round(duration, 4),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": model_name,
        "step_order": step_order,
        "metrics": metrics,  # Keep 'metrics' key for dashboard compatibility
        **kwargs,
        "interaction": {
            "input": input_log.strip(),
            "output": output_text
        }
    }
    
    llm_tracer.info(json.dumps(log_payload))


class RealTelemetryService:
    def capture(self, **kwargs):
        log_interaction(**kwargs)