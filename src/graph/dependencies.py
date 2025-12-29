from typing import Any, Protocol, Dict, List, Optional
from langchain_core.language_models import BaseChatModel
from core.constants import FLASH_MODEL, DEFAULT_TEMPERATURE

class LLMFactory(Protocol):
    def create(self, model: str = FLASH_MODEL, temperature: float = DEFAULT_TEMPERATURE) -> BaseChatModel:
        ...

class ExecutorService(Protocol):
    async def process_subskills(self, state: Any, subskills: List[Any]) -> List[Dict[str, Any]]:
        ...

class LoggerService(Protocol):
    def log(self, **kwargs):
        ...

class AgentDependencies:
    def __init__(
        self, 
        llm_factory: Optional[LLMFactory] = None, 
        executor_service: Optional[ExecutorService] = None,
        logger_service: Optional[LoggerService] = None
    ):
        self.llm_factory = llm_factory
        self.executor_service = executor_service
        self.logger_service = logger_service
