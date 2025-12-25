import asyncio
import time
import json

from typing import Any
from core.assembly import build_node_messages
from utils.logger import get_logger
from core.prompt_loader import load_subskill
from utils.metrics import extract_token_metrics
from tools.registry import get_tools
from agents.research import ResearchAgent
from tools.submission import create_submission_tool
from llms.factory import create_llm
from graph.state import MainState
from schemas.structures import CanonicalNodeSchema
from core.interactions import log_interaction
from core.node_registry import get_node_tools, get_output_schema, get_node_config
from core.constants import (
    FLASH_MODEL, 
    DEFAULT_TEMPERATURE, 
    EXECUTOR_MAX_TOOL_CALLS
)

logger = get_logger(__name__)

async def process_single_subskill(state: MainState, selected_skill: Any, order: int) -> dict:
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
            submission_tool = create_submission_tool(pydantic_class)
            search_tools = get_tools(node_tools)
            tools = [submission_tool] + search_tools
            
            agent_llm = create_llm(model=FLASH_MODEL, temperature=DEFAULT_TEMPERATURE)
            agent_builder = ResearchAgent(
                agent_llm, 
                tools, 
                canonical_node=state.cur_canonical_node,
                max_tool_calls=EXECUTOR_MAX_TOOL_CALLS
            )
            research_agent = agent_builder.compile()
            
            # Agent expects a list of messages
            initial_state = {"messages": messages}
            
            start = time.perf_counter()
            final_state = await research_agent.ainvoke(initial_state)
            duration = time.perf_counter() - start
            
            last_msg = final_state["messages"][-1]
            tool_output = last_msg.content # Default fallback
            
            if last_msg.tool_calls and last_msg.tool_calls[0]["name"] == "Submit_Final_Report":
                    tool_args = last_msg.tool_calls[0]["args"]
                    response = pydantic_class(**tool_args)
                    tool_output = str(tool_args)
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
                    tool_output = str(data)
                    logger.info("Successfully parsed raw JSON fallback.")
                except Exception as e:
                    logger.error("Fallback parsing failed", extra={"error": str(e)})
                    raise ValueError(f"Agent failed to call Submit_Final_Report and fallback JSON parse failed: {str(e)}")

            # Metrics
            metrics = extract_token_metrics(last_msg)
            finish_reason = last_msg.response_metadata.get("finish_reason")
            fingerprint = last_msg.response_metadata.get("system_fingerprint")


            log_interaction(
                model_name=FLASH_MODEL,
                duration=duration,
                output_data=last_msg,
                messages=final_state["messages"], # Log full conversation history
            
            # additional kwargs
                node="executor", 
                canonical_node=state.cur_canonical_node,
                subskill=selected_skill.skill_name,
                metrics=metrics,
                finish_reason=finish_reason,
                fingerprint=fingerprint
            )

        # --- PATH B: STANDARD (Structured Output) ---
        else:
            llm = create_llm(model=FLASH_MODEL, temperature=DEFAULT_TEMPERATURE)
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

            log_interaction(
                model_name=FLASH_MODEL,
                duration=duration,
                output_data=raw_message,
                messages=messages,
                
                # additional kwargs
                node="executor", 
                canonical_node=state.cur_canonical_node,
                subskill=selected_skill.skill_name,
                metrics=metrics,
                finish_reason=finish_reason,
                fingerprint=fingerprint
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


async def execute_skills_node(state: MainState) -> MainState:
    logger.info(
        "Executor started task",
        extra={"canonical_node": state.cur_canonical_node, "stage": state.cur_stage},
    )
    
    try:
        # Create tasks for all subskills
        tasks = [
            process_single_subskill(state, selected_skill, i + 1)
            for i, selected_skill in enumerate(state.selected_subskills)
        ]

        # Run them in parallel
        results = await asyncio.gather(*tasks)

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
