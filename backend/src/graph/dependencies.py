from typing import Any, Protocol, Dict, List, Optional
from langchain_core.language_models import BaseChatModel
from core.constants import FLASH_2_MODEL, DEFAULT_TEMPERATURE

class LLMFactory(Protocol):
    def create(self, model: str = FLASH_2_MODEL, temperature: float = DEFAULT_TEMPERATURE) -> BaseChatModel:
        ...

class ExecutorService(Protocol):
    async def process_subskills(self, state: Any, subskills: List[Any], telemetry_service: Any) -> List[Dict[str, Any]]:
        ...

class TelemetryService(Protocol):
    def capture(self, **kwargs):
        ...

class AgentDependencies:
    def __init__(
        self, 
        llm_factory: Optional[LLMFactory] = None, 
        executor_service: Optional[ExecutorService] = None,
        telemetry_service: Optional[TelemetryService] = None
    ):
        self.llm_factory = llm_factory
        self.executor_service = executor_service
        self.telemetry = telemetry_service
