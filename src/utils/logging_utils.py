import logging
from typing import Any, Dict


LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"


class InMemoryHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.logs: list[str] = []

    def emit(self, record: logging.LogRecord):
        log_entry = self.format(record)
        self.logs.append(log_entry)

    def reset(self):
        self.logs.clear()


class ContextLoggerAdapter(logging.LoggerAdapter):
    """Attach contextual key/value pairs to every log line."""

    def process(self, msg: str, kwargs: Dict[str, Any]):
        context = dict(self.extra)
        context.update(kwargs.pop("extra", {}))
        if context:
            context_str = " ".join(f"{k}={v}" for k, v in context.items() if v is not None)
            msg = f"{msg} | {context_str}"
        return msg, kwargs


in_memory_handler = InMemoryHandler()
in_memory_handler.setFormatter(logging.Formatter(LOG_FORMAT))

console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter(LOG_FORMAT))


def _ensure_handlers(logger: logging.Logger) -> None:
    if not any(isinstance(h, logging.StreamHandler) for h in logger.handlers):
        logger.addHandler(console_handler)
    if not any(isinstance(h, InMemoryHandler) for h in logger.handlers):
        logger.addHandler(in_memory_handler)


def get_logger(name: str = "drg", **context: Any) -> logging.Logger:
    """Return a configured logger with optional contextual metadata."""

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    _ensure_handlers(logger)

    if context:
        return ContextLoggerAdapter(logger, context)
    return logger
