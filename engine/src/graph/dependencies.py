from typing import Any, Protocol, Dict, List, Optional

class ExecutorService(Protocol):
    async def process_subskills(self, state: Any, subskills: List[Any], telemetry_service: Any) -> List[Dict[str, Any]]:
        ...

class TelemetryService(Protocol):
    def capture(self, **kwargs):
        ...

class AgentDependencies:
    def __init__(
        self, 
        executor_service: Optional[ExecutorService] = None,
        telemetry_service: Optional[TelemetryService] = None
    ):
        self.executor_service = executor_service
        self.telemetry = telemetry_service
