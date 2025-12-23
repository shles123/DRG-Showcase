import logging
import asyncio
import time
import json
from datetime import datetime
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from utils.logger import get_logger
from core.loader import load_subskill, load_split_prompt, get_global_system_context
from utils.metrics import extract_token_metrics
from prompts.executor import prepare_executor_variables
from tools.registry import get_tools
from agents.research import ResearchAgent
from tools.submission import create_submission_tool
from llms.factory import create_llm
from graph.state import MainState
from core.constants import (
    FLASH_MODEL, 
    DEFAULT_TEMPERATURE, 
    EXECUTOR_MAX_TOOL_CALLS, 
    EXECUTOR_TEMPLATE_PATH
)
from schemas.structures import CanonicalNodeSchema, OUTPUT_SCHEMA_REGISTRY

logger = get_logger(__name__)
llm_tracer = logging.getLogger("llm_tracer")

async def process_single_subskill(state: MainState, selected_skill: Any, order: int) -> dict:
    """
    Helper function to process a single subskill asynchronously.
    """
    logger.info(
        "Processing subskill",
        extra={"skill_name": selected_skill.skill_name, "order": order},
    )
    
    try:
        metadata = load_subskill(state.cur_stage, state.cur_canonical_node, selected_skill.skill_name)
        pydantic_class = OUTPUT_SCHEMA_REGISTRY[metadata["output_schema"]]
        
        logger.debug("Executor prompt prepared", extra={"canonical_node": state.cur_canonical_node})

        # Prepare Variables & Load Split Prompt
        variables = prepare_executor_variables(state, metadata, selected_skill.justification)
        sys_instruction, user_data = load_split_prompt(str(EXECUTOR_TEMPLATE_PATH), variables)
        
        # Global Context (System Only)
        global_context = get_global_system_context()

        # --- PATH A: RESEARCH (Tools + Schema) ---
        if metadata.get("requires_tool", False):
            submission_tool = create_submission_tool(pydantic_class)
            search_tools = get_tools(metadata["tool_names"])
            tools = [submission_tool] + search_tools
            
            agent_llm = create_llm(model=FLASH_MODEL, temperature=DEFAULT_TEMPERATURE)
            agent_builder = ResearchAgent(agent_llm, tools, max_tool_calls=EXECUTOR_MAX_TOOL_CALLS)
            research_agent = agent_builder.compile()
            
            # Agent expects a list of messages. System message anchor + Human instructions.
            initial_state = {
                "messages": [
                    SystemMessage(content=global_context),
                    HumanMessage(content=f"### INSTRUCTIONS ###\n{sys_instruction}\n\n### DATA ###\n{user_data}")
                ]
            }
            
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

            llm_tracer.info(json.dumps({
                "timestamp": datetime.now().isoformat(),
                "canonical_node": state.cur_canonical_node,
                "node": "executor",
                "subskill": selected_skill.skill_name,
                "model": FLASH_MODEL,
                "latency_sec": duration,
                "finish_reason": finish_reason,
                "fingerprint": fingerprint,
                "metrics": metrics,
                "interaction": {
                    "input": f"SYSTEM:\n{global_context}\n\n---\n\nHUMAN:\n### INSTRUCTIONS ###\n{sys_instruction}\n\n### DATA ###\n{user_data}",
                    "output": tool_output
                }
            }))

        # --- PATH B: STANDARD (Structured Output) ---
        else:
            llm = create_llm(model=FLASH_MODEL, temperature=DEFAULT_TEMPERATURE)
            structured_llm = llm.with_structured_output(pydantic_class, include_raw=True)
            
            # Pass messages list with strict separation
            messages = [
                SystemMessage(content=global_context),
                HumanMessage(content=f"### INSTRUCTIONS ###\n{sys_instruction}\n\n### DATA ###\n{user_data}")
            ]

            start = time.perf_counter()
            result = await structured_llm.ainvoke(messages)
            duration = time.perf_counter() - start
            
            response = result["parsed"]
            raw_message = result["raw"]
            
            # Log Standard
            metrics = extract_token_metrics(raw_message)
            finish_reason = raw_message.response_metadata.get("finish_reason")
            fingerprint = raw_message.response_metadata.get("system_fingerprint")

            llm_tracer.info(json.dumps({
                "timestamp": datetime.now().isoformat(),
                "canonical_node": state.cur_canonical_node,
                "node": "executor",
                "subskill": selected_skill.skill_name,
                "model": FLASH_MODEL,
                "latency_sec": duration,
                "finish_reason": finish_reason,
                "fingerprint": fingerprint,
                "metrics": metrics,
                "interaction": {
                    "input": f"SYSTEM:\n{global_context}\n\n---\n\nHUMAN:\n### INSTRUCTIONS ###\n{sys_instruction}\n\n### DATA ###\n{user_data}",
                    "output": raw_message.content
                }
            }))

        logger.debug("Skill execution complete", extra={"skill_name": selected_skill.skill_name})
        
        # Convert BaseModel to dict before storing
        if hasattr(response, 'model_dump'):
            serialized_response = response.model_dump()
        else:
            serialized_response = response.dict()

        return serialized_response

    except Exception as e:
        logger.error(
            f"Error executing subskill {selected_skill.skill_name}", 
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
        setattr(substate, state.cur_canonical_node, output)

    except Exception as e:
        raise

    logger.info(
        "Executor finished task",
        extra={"canonical_node": state.cur_canonical_node},
    )
    return state
