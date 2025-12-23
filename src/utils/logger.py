import logging
import os
from datetime import datetime
from typing import Any, Dict
from pathlib import Path

LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
LOG_DIR = Path(__file__).resolve().parent.parent.parent / "logs"


def setup_llm_tracer():
    """Traces llm calls with corresponding metadata. Stores in jsonl"""
    
    tracer = logging.getLogger("llm_tracer")
    tracer.setLevel(logging.INFO)
    tracer.propagate = False
    
    if tracer.hasHandlers():
        return tracer
    
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    trace_file = LOG_DIR / f"trace_{timestamp}.jsonl"

    file_handler = logging.FileHandler(trace_file)
    file_handler.setFormatter(logging.Formatter('%(message)s'))
    tracer.addHandler(file_handler)
    
    return tracer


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
