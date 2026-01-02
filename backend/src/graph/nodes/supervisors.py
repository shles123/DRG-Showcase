from utils.logger import get_logger
from graph.state import MainState
from core.constants import DEFAULT_CRITIQUE_THRESHOLD
from langchain_core.messages import SystemMessage
from langchain_core.runnables import RunnableConfig
from graph.dependencies import AgentDependencies

logger = get_logger(__name__)

def global_supervisor_node(state: MainState, config: RunnableConfig, deps: AgentDependencies) -> MainState:
    logger.info("Global supervisor entered", extra={"cur_stage": state.cur_stage})

    if state.cur_stage == "crs" and state.crs.status == "done":
        state.cur_stage = "pdms"
        state.step_order += 1
    elif state.cur_stage == "pdms" and state.pdms.status == "done":
        state.cur_stage = "rds"
        state.step_order += 1
    elif state.cur_stage == "rds" and state.rds.status == "done":
        state.cur_stage = "done"
        state.step_order += 1

    logger.info(
        "Global supervisor finished",
        extra={"next_stage": state.cur_stage},
    )
    
    deps.telemetry.capture(
        model_name="global_supervisor",
        duration=0.01,
        step_order=state.step_order,
        output_data=f"Transitioned to stage: {state.cur_stage}",
        messages=[SystemMessage(content=f"Global Supervisor Logic Evaluated. Current Stage Status: {state.cur_stage}")],
        node="SUPERVISOR",
        canonical_node="global_supervisor",
        metrics={"total_tokens": 0, "input_tokens": 0, "output_tokens": 0},
    )
    return state


def crs_supervisor_node(state: MainState, config: RunnableConfig, deps: AgentDependencies) -> MainState:
    logger.info("CRS supervisor entered", extra={"cur_stage": state.cur_stage, "canonical_node": state.cur_canonical_node})
    
    if state.cur_canonical_node is None:
        state.cur_canonical_node = "ctx_research"
        state.crs.status = "in_progress"
        state.step_order += 1

    elif state.cur_canonical_node == "ctx_research":
        state.cur_canonical_node = "ctx_synthesis"
        state.step_order += 1

    elif state.cur_canonical_node == "ctx_synthesis":
        state.cur_canonical_node = "ctx_critique"
        state.step_order += 1

    elif state.cur_canonical_node == "ctx_critique":
        critique_node = getattr(state.crs, 'ctx_critique', None)
        threshold = getattr(critique_node, 'threshold', None)
        threshold = threshold or 0.0
        state.step_order += 1

        if threshold >= DEFAULT_CRITIQUE_THRESHOLD or state.crs.retry_count >= 1:
            if state.crs.retry_count >= 1:
                logger.warning("CRS critique threshold too low, but max retries reached. Forcing progress.", extra={"threshold": threshold})
            else:
                logger.info("CRS critique threshold met", extra={"threshold": threshold})

            state.crs.status = "done"
            state.crs.retry_count = 0
            state.cur_canonical_node = None # update cur_canonical_node when stage is finished
            state.context = state.crs.ctx_synthesis.aggregate_summary
        else:
            logger.warning("CRS critique threshold too low", extra={"threshold": threshold})
            state.cur_canonical_node = "ctx_research"
            state.crs.retry_count += 1

    else:
        raise ValueError(f"Unexpected CRS step: {state.cur_canonical_node}")
    
    logger.info(
        "CRS supervisor exiting",
        extra={"next_canonical_node": state.cur_canonical_node},
    )

    deps.telemetry.capture(
        model_name="crs_supervisor",
        duration=0.01,
        step_order=state.step_order,
        output_data=f"Next Node: {state.cur_canonical_node}",
        messages=[SystemMessage(content=f"CRS Supervisor Logic. Managing Content Research Stage. Transitioning to {state.cur_canonical_node}")],
        node="SUPERVISOR",
        canonical_node="crs_supervisor",
        metrics={"total_tokens": 0, "input_tokens": 0, "output_tokens": 0},
    )
    return state


def pdms_supervisor_node(state: MainState, config: RunnableConfig, deps: AgentDependencies) -> MainState:
    logger.info("PDMS supervisor entered", extra={"canonical_node": state.cur_canonical_node})
    
    if state.cur_canonical_node is None:
        state.cur_canonical_node = "psy_classifier"
        state.pdms.status = "in_progress"
        state.step_order += 1
    
    elif state.cur_canonical_node == "psy_classifier":
        state.cur_canonical_node = "psy_nudge"
        state.step_order += 1
    elif state.cur_canonical_node == "psy_nudge":
        state.cur_canonical_node = "psy_critique"
        state.step_order += 1

    elif state.cur_canonical_node == "psy_critique":
        critique_node = getattr(state.pdms, 'psy_critique', None)
        threshold = getattr(critique_node, 'threshold', None)
        threshold = threshold or 0.0
        state.step_order += 1

        if threshold >= DEFAULT_CRITIQUE_THRESHOLD or state.pdms.retry_count >= 1:
            if state.pdms.retry_count >= 1:
                logger.warning("PDMS critique threshold too low, but max retries reached. Forcing progress.", extra={"threshold": threshold})
            else:
                logger.info("PDMS critique threshold met", extra={"threshold": threshold})

            state.pdms.status = "done"
            state.pdms.retry_count = 0
            state.cur_canonical_node = None
            state.psy_analysis = state.pdms.psy_classifier.aggregate_summary
            state.nudge_strategy = state.pdms.psy_nudge.aggregate_summary
        else:
            logger.warning("PDMS critique threshold too low", extra={"threshold": threshold})
            state.cur_canonical_node = "psy_classifier"
            state.pdms.retry_count += 1

    else:
        raise ValueError(f"Unexpected PDMS step: {state.cur_canonical_node}")
    
    logger.info(
        "PDMS supervisor exiting",
        extra={"next_canonical_node": state.cur_canonical_node},
    )

    deps.telemetry.capture(
        model_name="pdms_supervisor",
        duration=0.01,
        step_order=state.step_order,
        output_data=f"Next Node: {state.cur_canonical_node}",
        messages=[SystemMessage(content=f"PDMS Supervisor Logic. Managing Persona & Design Stage. Transitioning to {state.cur_canonical_node}")],
        node="SUPERVISOR",
        canonical_node="pdms_supervisor",
        metrics={"total_tokens": 0, "input_tokens": 0, "output_tokens": 0},
    )
    return state

def rds_supervisor_node(state: MainState, config: RunnableConfig, deps: AgentDependencies) -> MainState:
    logger.info("RDS supervisor entered", extra={"canonical_node": state.cur_canonical_node})
    
    if state.cur_canonical_node is None:
        state.cur_canonical_node = "draft_generator"
        state.rds.status = "in_progress"
        state.step_order += 1
    
    elif state.cur_canonical_node == "draft_generator":
        state.cur_canonical_node = "draft_finalizer"
        state.step_order += 1
    
    elif state.cur_canonical_node == "draft_finalizer":
        state.cur_canonical_node = "draft_critique"
        state.step_order += 1

    elif state.cur_canonical_node == "draft_critique":
        critique_node = getattr(state.rds, 'draft_critique', None)
        threshold = getattr(critique_node, 'threshold', None)
        threshold = threshold or 0.0
        state.step_order += 1

        if threshold >= DEFAULT_CRITIQUE_THRESHOLD or state.rds.retry_count >= 1:
            if state.rds.retry_count >= 1:
                logger.warning("RDS critique threshold too low, but max retries reached. Forcing progress.", extra={"threshold": threshold})
            else:
                logger.info("RDS critique threshold met", extra={"threshold": threshold})
            state.rds.status = "done"
            state.rds.retry_count = 0
            state.response = state.rds.draft_finalized.aggregate_summary
        else:
            logger.warning("RDS critique threshold too low", extra={"threshold": threshold})
            state.cur_canonical_node = "draft_generator"
            state.rds.retry_count += 1

    else:
        raise ValueError(f"Unexpected RDMS step: {state.cur_canonical_node}")
    logger.info(
        "RDS supervisor exiting",
        extra={"next_canonical_node": state.cur_canonical_node},
    )

    deps.telemetry.capture(
        model_name="rds_supervisor",
        duration=0.01,
        step_order=state.step_order,
        output_data=f"Next Node: {state.cur_canonical_node}",
        messages=[SystemMessage(content=f"RDS Supervisor Logic. Managing Draft & Refine Stage. Transitioning to {state.cur_canonical_node}")],
        node="SUPERVISOR",
        canonical_node="rds_supervisor",
        metrics={"total_tokens": 0, "input_tokens": 0, "output_tokens": 0}
    )
    return state
