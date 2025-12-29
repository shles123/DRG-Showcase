import logging
from utils.logger import get_logger
from graph.state import MainState
from core.constants import DEFAULT_CRITIQUE_THRESHOLD

logger = get_logger(__name__)

def global_supervisor_node(state: MainState) -> MainState:
    logger.info("Global supervisor entered", extra={"cur_stage": state.cur_stage})
    
    if state.cur_stage == "crs" and state.crs.status == "done":
        state.cur_stage = "pdms"
    elif state.cur_stage == "pdms" and state.pdms.status == "done":
        state.cur_stage = "rds"
    elif state.cur_stage == "rds" and state.rds.status == "done":
        state.cur_stage = "done"

    logger.info(
        "Global supervisor finished",
        extra={"next_stage": state.cur_stage},
    )
    return state


def crs_supervisor_node(state: MainState) -> MainState:
    logger.info("CRS supervisor entered", extra={"cur_stage": state.cur_stage, "canonical_node": state.cur_canonical_node})

    if state.cur_canonical_node is None:
        state.cur_canonical_node = "ctx_research"
        state.crs.status = "in_progress"
        return state

    if state.cur_canonical_node == "ctx_research":
        state.cur_canonical_node = "ctx_synthesis"

    elif state.cur_canonical_node == "ctx_synthesis":
        state.cur_canonical_node = "ctx_critique"

    elif state.cur_canonical_node == "ctx_critique":
        critique_node = getattr(state.crs, 'ctx_critique', None)
        threshold = getattr(critique_node, 'threshold', None)
        threshold = threshold or 0.0
        
        if threshold >= DEFAULT_CRITIQUE_THRESHOLD or state.crs.retry_count >= 1:
            if state.crs.retry_count >= 1:
                logger.warning("CRS critique threshold too low, but max retries reached. Forcing progress.", extra={"threshold": threshold})
            else:
                logger.info("CRS critique threshold met", extra={"threshold": threshold})

            state.crs.status = "done"
            state.cur_canonical_node = None # update cur_canonical_node when stage is finished
            state.context = state.crs.ctx_synthesis.aggregate_summary
            state.crs.retry_count = 0 # Reset for safety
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
    return state


def pdms_supervisor_node(state: MainState) -> MainState:
    logger.info("PDMS supervisor entered", extra={"canonical_node": state.cur_canonical_node})

    if state.cur_canonical_node is None:
        state.cur_canonical_node = "psy_classifier"
        state.pdms.status = "in_progress"
        return state

    if state.cur_canonical_node == "psy_classifier":
        state.cur_canonical_node = "psy_nudge"

    elif state.cur_canonical_node == "psy_nudge":
        state.cur_canonical_node = "psy_critique"

    elif state.cur_canonical_node == "psy_critique":
        critique_node = getattr(state.pdms, 'psy_critique', None)
        threshold = getattr(critique_node, 'threshold', None)
        threshold = threshold or 0.0
        if threshold >= DEFAULT_CRITIQUE_THRESHOLD or state.pdms.retry_count >= 1:
            if state.pdms.retry_count >= 1:
                logger.warning("PDMS critique threshold too low, but max retries reached. Forcing progress.", extra={"threshold": threshold})
            else:
                logger.info("PDMS critique threshold met", extra={"threshold": threshold})

            state.pdms.status = "done"
            state.cur_canonical_node = None # update cur_canonical_node to None when stage is finished
            state.psy_analysis = state.pdms.psy_classifier.aggregate_summary
            state.nudge_strategy = state.pdms.psy_nudge.aggregate_summary
            state.pdms.retry_count = 0 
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
    return state

def rds_supervisor_node(state: MainState) -> MainState:
    logger.info("RDS supervisor entered", extra={"canonical_node": state.cur_canonical_node})

    if state.cur_canonical_node is None:
        state.cur_canonical_node = "draft_generator"
        state.rds.status = "in_progress"
        return state

    if state.cur_canonical_node == "draft_generator":
        state.cur_canonical_node = "draft_finalizer"

    elif state.cur_canonical_node == "draft_finalizer":
        state.cur_canonical_node = "draft_critique"

    elif state.cur_canonical_node == "draft_critique":
        critique_node = getattr(state.rds, 'draft_critique', None)
        threshold = getattr(critique_node, 'threshold', None)
        threshold = threshold or 0.0
        if threshold >= DEFAULT_CRITIQUE_THRESHOLD or state.rds.retry_count >= 1:
            if state.rds.retry_count >= 1:
                logger.warning("RDS critique threshold too low, but max retries reached. Forcing progress.", extra={"threshold": threshold})
            else:
                logger.info("RDS critique threshold met", extra={"threshold": threshold})
            state.rds.status = "done"
            state.response = state.rds.draft_finalized.aggregate_summary
            state.rds.retry_count = 0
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
    return state
