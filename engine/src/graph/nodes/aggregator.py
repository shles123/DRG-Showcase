import time
from core.node_registry import get_node_config, get_aggregator_schema
from core.assembly import build_node_messages

from utils.logger import get_logger
from core.constants import CRITIQUE_NODE_NAMES
from graph.state import MainState
from graph.dependencies import AgentDependencies
from llms.llm_manager import LLMManager

logger = get_logger(__name__)

from langchain_core.runnables import RunnableConfig

def aggregator_node(state: MainState, config: RunnableConfig, deps: AgentDependencies = None) -> MainState:
    deps = deps or AgentDependencies()
    state.step_order += 1

    logger.info(
        "Aggregator node entered",
        extra={"cur_expert": state.cur_expert, "phase": state.cur_phase},
    )

    try:
        node_config = get_node_config(state.cur_expert)
        output_field = node_config.output_field
        aggregator_field = node_config.aggregator_field

        cur_phase_state = getattr(state, state.cur_phase)
        expert_output = getattr(cur_phase_state, output_field)

        # 1. Prepare Prompt
        messages = build_node_messages(state, "aggregator", subskill_outputs=expert_output.subskill_outputs)
        logger.debug("Aggregator prompt prepared", extra={"expert": state.cur_expert})

        # 2. Execute LLM with Structured Output via raw GenAI SDK
        aggregator_schema = get_aggregator_schema(state.cur_expert)

        start = time.perf_counter()
        parsed_output, metadata = LLMManager().generate_with_schema(
            messages=messages,
            pydantic_class=aggregator_schema,
            model=None, # Use default active model
        )
        duration = time.perf_counter() - start

        deps.telemetry.capture(
            model_name=metadata.get("model", "unknown"),
            duration=duration,
            output_data=parsed_output.model_dump(),
            messages=messages,
            node="aggregator",
            expert=state.cur_expert,
            step_order=state.step_order,
            metrics=metadata.get("usage_metadata", {}),
            cached=metadata.get("cached", False),
        )

        # 4. Update State
        if not parsed_output:
                logger.error("Failed to parse aggregator output")
                raise ValueError("Aggregator failed to produce structured output")

        # Store aggregator output in separate state field
        setattr(cur_phase_state, aggregator_field, parsed_output)

        # Log score for critique nodes
        if state.cur_expert in CRITIQUE_NODE_NAMES:
            if hasattr(parsed_output, 'score') and parsed_output.score is not None:
                logger.info("Critique score from Aggregator", extra={"score": parsed_output.score})

    except Exception as e:
        logger.error("Error in Aggregator Node", extra={"error": str(e)})
        raise e

    logger.info(
        "Aggregator finished task",
        extra={"expert": state.cur_expert},
    )
    return state
