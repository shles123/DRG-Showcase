import json
import traceback
import logging
from datetime import datetime, timezone
from typing import Any, Dict
from pathlib import Path

LOG_FORMAT = (
    "%(asctime)s | " 
    "%(levelname)-8s | "
    "%(name)-25s | "
    "%(message)s"
)
LOG_DIR = Path(__file__).resolve().parent.parent.parent / "logs"

def custom_encoder(obj):
    """Convert pydantic models to json"""
    from pydantic import BaseModel
    if isinstance(obj, BaseModel):
        return obj.model_dump(mode='json')
    if isinstance(obj, set):
        return list(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    return str(obj)

def setup_llm_tracer():
    """Traces llm calls with corresponding metadata. Stores in jsonl"""
    
    tracer = logging.getLogger("llm_tracer")
    tracer.setLevel(logging.INFO)
    tracer.propagate = False
    
    if tracer.hasHandlers():
        return tracer
    
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H-%M-%S")
    
    # Ensure log directory exists
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    
    trace_file = LOG_DIR / f"trace_{timestamp}.jsonl"

    file_handler = logging.FileHandler(trace_file)
    file_handler.setFormatter(logging.Formatter('%(message)s'))
    tracer.addHandler(file_handler)
    
    return tracer, trace_file


def save_crash_report(exception, state: Any = None):
    """Saves a detailed crash report to a JSON file for debugging."""
    
    # Get crash file to write to
    crash_dir = LOG_DIR
    crash_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H-%M-%S")
    filename = crash_dir / f"crash_{timestamp}.json"
    
    # Handle Pydantic state objects
    state_dict = None
    if state:
        try:
            state_dict = state.dict() if hasattr(state, 'dict') else state
        except Exception:
            state_dict = str(state)

    report = {
        "timestamp": timestamp,
        "error_message": str(exception),
        "traceback": traceback.format_exc(),
        "last_known_state": state_dict,
        "logs_location": "Check the 'logs/' directory in the project root for full execution traces."
    }
    
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False, default=custom_encoder)
    
    return filename



class ContextLoggerAdapter(logging.LoggerAdapter):
    """Attach contextual key/value pairs to every log line."""

    def process(self, msg: str, kwargs: Dict[str, Any]):
        context = dict(self.extra)
        context.update(kwargs.pop("extra", {}))
        if context:
            context_str = " ".join(f"{k}={v}" for k, v in context.items() if v is not None)
            msg = f"{msg} | {context_str}"
        return msg, kwargs



def get_logger(name: str = "drg", **context: Any) -> logging.Logger:
    """
    Returns a configured logger that prints to the Console.
    Use this for system status, errors, and flow control.
    """
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter(LOG_FORMAT))
        logger.addHandler(console_handler)
        logger.setLevel(logging.INFO)

    if context:
        return ContextLoggerAdapter(logger, context)

    return logger