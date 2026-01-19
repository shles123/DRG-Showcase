from typing import Any, List, Dict
import asyncio
from langchain_core.messages import AIMessage
from langchain_core.language_models import BaseChatModel

class FakeChatModel(BaseChatModel):
    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        return self.response_generator(messages)

    @property
    def _llm_type(self):
        return "fake-chat-model"
    
    def __init__(self, response_generator):
        super().__init__()
        self.response_generator = response_generator

class FakeLLMFactory:
    def __init__(self):
        from unittest.mock import MagicMock
        from schemas import StrategicPlannerSchema, AggregatorSchema
        
        # Mocks for verification
        self.planner_runnable = MagicMock()
        self.aggregator_runnable = MagicMock()
        
        # Main LLM Mock
        self.magic_mock = MagicMock()
        
        def _route_structured_output(schema, **kwargs):
            # Check schema type safely (it might be the class or something else)
            if schema == StrategicPlannerSchema:
                return self.planner_runnable
            elif schema == AggregatorSchema:
                return self.aggregator_runnable
            return MagicMock()
            
        self.magic_mock.with_structured_output.side_effect = _route_structured_output

    def create(self, model: str = "flash", temperature: float = 0.0) -> BaseChatModel:
        return self.magic_mock

class FakeExecutorService:
    def __init__(self, latency: float = 0.0, failure_rate: float = 0.0):
        self.latency = latency
        self.failure_rate = failure_rate
        self.calls = []

    async def process_subskills(self, state: Any, subskills: List[Any], telemetry_service: Any = None) -> List[Dict[str, Any]]:
        self.calls.append(subskills)
        if self.latency > 0:
            await asyncio.sleep(self.latency)
        
        results = []
        for s in subskills:
            # Simple Logic: fail based on rate or specific skill name triggers
            if "fail" in s.skill_name.lower():
                 results.append({
                     "skill_name": s.skill_name,
                     "error": "Simulated Failure",
                     "status": "failed"
                 })
            else:
                 results.append({
                     "skill_name": s.skill_name,
                     "extracted_info": f"Fake info for {s.skill_name}",
                     "threshold": 0.9,
                     "status": "success"
                 })
        return results

class FakeLoggerService:
    def __init__(self):
        self.logs = []

    def log(self, **kwargs):
        self.logs.append(kwargs)

    def capture(self, **kwargs):
        self.logs.append(kwargs)
