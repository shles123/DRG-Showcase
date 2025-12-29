import json
import logging
from datetime import datetime

# Get the tracer once at the module level
llm_tracer = logging.getLogger("llm_tracer")

def log_interaction(
    model_name: str, 
    duration: float, 
    output_data, 
    messages: list, 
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

    log_payload = {
        "latency_sec": round(duration, 4),
        "timestamp": datetime.now().isoformat(),
        "model": model_name,
        **kwargs,
        "interaction": {
            "input": input_log.strip(),
            "output": output_text
        }
    }
    
    llm_tracer.info(json.dumps(log_payload))

class RealLoggerService:
    def log(self, **kwargs):
        log_interaction(**kwargs)