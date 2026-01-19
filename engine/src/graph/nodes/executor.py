import asyncio
import time

from typing import Any, List
from langfuse import propagate_attributes
from core.assembly import build_node_messages
from utils.logger import get_logger
from llms.llm_manager import LLMManager
from graph.state import MainState
from schemas.executor import ExecutorOutputSchema
from agents.research_orchestrator import ResearchOrchestrator
from langchain_core.runnables import RunnableConfig
from core.node_registry import get_node_tools, get_output_schema, get_node_config
from core.prompt_loader import load_skill
from graph.dependencies import AgentDependencies

logger = get_logger(__name__)

async def process_single_subskill(state: MainState, selected_skill: Any, order: int, telemetry_service: Any) -> dict:
    """
    Helper function to process a single subskill asynchronously.
    """
    logger.info(
        "Processing subskill",
        extra={"skill_name": selected_skill.skill_name, "order": order},
    )
    
    try:
        pydantic_class = get_output_schema(state.cur_expert)
        node_tools = get_node_tools(state.cur_expert)
        
        messages = build_node_messages(
            state, 
            node_type="executor",
            skill_name=selected_skill.skill_name,
            justification=selected_skill.justification
        )
        
        # --- PATH A: RESEARCH (Two-step LLM + Parallel Tavily) ---
        if node_tools:
            skill_metadata = load_skill(state.cur_expert, selected_skill.skill_name)
            skill_prompt = skill_metadata.get("subskill_prompt", "")
            
            orchestrator = ResearchOrchestrator(telemetry_service=telemetry_service)
            
            start = time.perf_counter()
            response = await orchestrator.execute(
                messages=messages,
                output_schema=pydantic_class,
                cur_expert=state.cur_expert,
                step_order=state.step_order,
                subskill=selected_skill.skill_name,
                skill_prompt=skill_prompt
            )
            duration = time.perf_counter() - start
            
            logger.info(f"Research orchestrator complete in {duration:.2f}s")

        # --- PATH B: STANDARD (Structured Output) ---
        else:
            start = time.perf_counter()
            response, metadata = await LLMManager().generate_with_schema_async(
                messages=messages,
                pydantic_class=pydantic_class,
                model=None, 
            )
            duration = time.perf_counter() - start

            telemetry_service.capture(
                model_name=metadata.get("model", "unknown"),
                duration=duration,
                output_data=response.model_dump(),
                messages=messages,
                
                # additional kwargs
                node="executor", 
                cur_expert=state.cur_expert,
                step_order=state.step_order,
                subskill=selected_skill.skill_name,
                metrics=metadata.get("usage_metadata", {}),
                cached=metadata.get("cached", False),
            )

        logger.debug("Skill execution complete", extra={"skill_name": selected_skill.skill_name})
    
        # Convert BaseModel to dict before storing
        if hasattr(response, 'model_dump'):
            serialized_response = response.model_dump()
        else:
            serialized_response = response.dict()

        return serialized_response

    except Exception as e:
        logger.error(
            f"Error executing subskill {selected_skill.skill_name}: {e}", 
            extra={"error": str(e)}
        )
        return {
            "skill_name": selected_skill.skill_name,
            "error": str(e),
            "status": "failed"
        }

class RealExecutorService:
    async def process_subskills(self, state: MainState, subskills: List[Any], telemetry_service: Any) -> List[dict]:
        if not subskills:
            return []

        logger.info("Executing subskills in parallel", extra={"count": len(subskills)})
        
        tasks = [
            process_single_subskill(state, selected_skill, i + 1, telemetry_service)
            for i, selected_skill in enumerate(subskills)
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter out exceptions and log them, return only successful results
        successful_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Subskill {i + 1} failed: {result}")
            else:
                successful_results.append(result)

        return successful_results

async def execute_skills_node(state: MainState, config: RunnableConfig, deps: AgentDependencies) -> MainState:
    logger.info(
        "Executor started task",
        extra={"expert": state.cur_expert, "phase": state.cur_phase},
    )

    # Use propagate_attributes to add metadata to all auto-instrumented Gemini calls
    with propagate_attributes(
        tags=[f"executor:{state.cur_expert}", state.cur_phase],
        metadata={
            "expert": state.cur_expert,
            "phase": state.cur_phase,
            "num_subskills": str(len(state.selected_subskills) if state.selected_subskills else 0),
        }
    ):
        # Use Injected Service (Pure DI)
        state.step_order += 1

        results = await deps.executor_service.process_subskills(state, state.selected_subskills, deps.telemetry)

        logger.info(
            "Completed executing subskills",
            extra={"expert": state.cur_expert, "num_outputs": len(results)},
        )

        output = ExecutorOutputSchema(subskill_outputs=results)
        stage = state.cur_phase
        substate = getattr(state, stage)

        # DECOUPLED: Get the correct output field name from registry
        field_name = get_node_config(state.cur_expert).output_field
        setattr(substate, field_name, output)

    logger.info(
        "Executor finished task",
        extra={"expert": state.cur_expert},
    )
    return state
