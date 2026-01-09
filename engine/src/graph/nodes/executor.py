import asyncio
import time
import json

from typing import Any, List
from core.assembly import build_node_messages
from utils.logger import get_logger
from utils.metrics import extract_token_metrics
from tools.registry import get_tools
from agents.research import ResearchAgent
from tools.submission import create_submission_tool
from llms.factory import create_llm
from graph.state import MainState
from schemas.structures import CanonicalNodeSchema
from core.node_registry import get_node_tools, get_output_schema, get_node_config
from core.constants import (
    FLASH_2_MODEL, 
    DEFAULT_TEMPERATURE, 
    EXECUTOR_MAX_TOOL_CALLS
)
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
        pydantic_class = get_output_schema(state.cur_canonical_node)
        node_tools = get_node_tools(state.cur_canonical_node)
        
        messages = build_node_messages(
            state, 
            node_type="executor",
            skill_name=selected_skill.skill_name,
            justification=selected_skill.justification
        )
        
        # --- PATH A: RESEARCH (Tools + Schema) ---
        if node_tools:
            # Create the dynamic submission tool
            final_report_tool = create_submission_tool(pydantic_class)
            search_tools = get_tools(node_tools)
            tools = [final_report_tool] + search_tools
            
            agent_llm = create_llm(model=FLASH_2_MODEL, temperature=DEFAULT_TEMPERATURE)
            agent_builder = ResearchAgent(
                agent_llm, 
                tools,
                telemetry_service=telemetry_service,
                canonical_node=state.cur_canonical_node,
                subskill=selected_skill.skill_name,
                step_order=state.step_order,
                max_tool_calls=EXECUTOR_MAX_TOOL_CALLS
            )
            research_agent = agent_builder.compile()
            
            # Agent expects a list of messages
            agent_input = {"messages": messages}
            
            start = time.perf_counter()
            agent_result = await research_agent.ainvoke(agent_input)
            duration = time.perf_counter() - start
            
            last_msg = agent_result["messages"][-1]
            
            if last_msg.tool_calls and last_msg.tool_calls[0]["name"] == "Submit_Final_Report":
                    tool_args = last_msg.tool_calls[0]["args"]
                    response = pydantic_class(**tool_args)
            else:
                logger.warning("Agent did not call Submit_Final_Report. Attempting fallback parse.", extra={"content": last_msg.content})
                # FALLBACK: Try to parse text as JSON
                try:
                    content = last_msg.content.strip()
                    # Handle code blocks
                    if content.startswith("```json"): 
                        content = content[7:]
                    if content.endswith("```"):
                        content = content[:-3]
                    
                    content = content.strip()
                    data = json.loads(content)
                    
                    # Validate against schema
                    response = pydantic_class(**data)
                    logger.info("Successfully parsed raw JSON fallback.")
                except Exception as e:
                    logger.error("Fallback parsing failed", extra={"error": str(e)})
                    raise ValueError(f"Agent failed to call Submit_Final_Report and fallback JSON parse failed: {str(e)}")

            # Metrics
            metrics = extract_token_metrics(last_msg)
            finish_reason = last_msg.response_metadata.get("finish_reason")
            fingerprint = last_msg.response_metadata.get("system_fingerprint")


        # --- PATH B: STANDARD (Structured Output) ---
        else:
            llm = create_llm(model=FLASH_2_MODEL, temperature=DEFAULT_TEMPERATURE)
            structured_llm = llm.with_structured_output(pydantic_class, include_raw=True)
            
            # Pass messages list (already built)

            start = time.perf_counter()
            result = await structured_llm.ainvoke(messages)
            duration = time.perf_counter() - start
            
            response = result["parsed"]
            raw_message = result["raw"]
            
            # Log Standard
            metrics = extract_token_metrics(raw_message)
            finish_reason = raw_message.response_metadata.get("finish_reason")
            fingerprint = raw_message.response_metadata.get("system_fingerprint")

            telemetry_service.capture(
                model_name=FLASH_2_MODEL,
                duration=duration,
                output_data=raw_message,
                messages=messages,
                
                # additional kwargs
                node="executor", 
                canonical_node=state.cur_canonical_node,
                step_order=state.step_order,
                subskill=selected_skill.skill_name,
                metrics=metrics,
                finish_reason=finish_reason,
                fingerprint=fingerprint,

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

        results = []
        
        # 1. Warmup: Process the first subskill sequentially to establish cache
        # This ensures subsequent parallel calls hit the cache entry created here.
        first_skill = subskills[0]
        logger.info("Executing warmup subskill (cache primer)", extra={"skill_name": first_skill.skill_name})
        warmup_result = await process_single_subskill(state, first_skill, 1, telemetry_service)
        results.append(warmup_result)

        # 2. Process remaining subskills in parallel
        remaining_skills = subskills[1:]
        if remaining_skills:
            logger.info("Executing remaining subskills in parallel", extra={"count": len(remaining_skills)})
            tasks = [
                process_single_subskill(state, selected_skill, i + 2, telemetry_service)
                for i, selected_skill in enumerate(remaining_skills)
            ]
            parallel_results = await asyncio.gather(*tasks)
            results.extend(parallel_results)
            
        return results

from langchain_core.runnables import RunnableConfig

async def execute_skills_node(state: MainState, config: RunnableConfig, deps: AgentDependencies) -> MainState:
    logger.info(
        "Executor started task",
        extra={"canonical_node": state.cur_canonical_node, "stage": state.cur_stage},
    )
    
    try:
        # Use Injected Service (Pure DI)
        state.step_order += 1
        
        results = await deps.executor_service.process_subskills(state, state.selected_subskills, deps.telemetry)

        logger.info(
            "Completed executing subskills",
            extra={"canonical_node": state.cur_canonical_node, "num_outputs": len(results)},
        )

        output = CanonicalNodeSchema(subskill_outputs=results)
        stage = state.cur_stage
        substate = getattr(state, stage)
        
        # DECOUPLED: Get the correct output field name from registry
        field_name = get_node_config(state.cur_canonical_node).output_field
        setattr(substate, field_name, output)

    except Exception as e:
        raise

    logger.info(
        "Executor finished task",
        extra={"canonical_node": state.cur_canonical_node},
    )
    return state
