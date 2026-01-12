from utils.logger import get_logger
from graph.state import MainState
from core.constants import DEFAULT_CRITIQUE_THRESHOLD
from langchain_core.messages import SystemMessage
from langchain_core.runnables import RunnableConfig
from graph.dependencies import AgentDependencies

logger = get_logger(__name__)

def global_supervisor_node(state: MainState, config: RunnableConfig, deps: AgentDependencies) -> MainState:
    logger.info("Global supervisor entered", extra={"cur_phase": state.cur_phase})

    if state.cur_phase == "crp" and state.crp.status == "done":
        state.cur_phase = "pdmp"
        state.step_order += 1
    elif state.cur_phase == "pdmp" and state.pdmp.status == "done":
        state.cur_phase = "rgp"
        state.step_order += 1
    elif state.cur_phase == "rgp" and state.rgp.status == "done":
        state.cur_phase = "done"
        state.step_order += 1

    logger.info(
        "Global supervisor finished",
        extra={"next_phase": state.cur_phase},
    )
    # TODO: Check why model name is set here 
    deps.telemetry.capture(
        model_name="global_supervisor",
        duration=0.01,
        step_order=state.step_order,
        output_data=f"Transitioned to phase: {state.cur_phase}",
        messages=[SystemMessage(content=f"Global Supervisor Logic Evaluated. Current Phase Status: {state.cur_phase}")],
        node="SUPERVISOR",
        cur_expert="global_supervisor",
        metrics={"total_tokens": 0, "input_tokens": 0, "output_tokens": 0},
    )
    return state


def crp_supervisor_node(state: MainState, config: RunnableConfig, deps: AgentDependencies) -> MainState:
    logger.info("CRP supervisor entered", extra={"cur_phase": state.cur_phase, "cur_expert": state.cur_expert})
    
    if state.cur_expert is None:
        state.cur_expert = "crp_researcher"
        state.crp.status = "in_progress"
        state.step_order += 1

    elif state.cur_expert == "crp_researcher":
        state.cur_expert = "crp_synthesizer"
        state.step_order += 1

    elif state.cur_expert == "crp_synthesizer":
        state.cur_expert = "crp_critiquer"
        state.step_order += 1

    elif state.cur_expert == "crp_critiquer":
        crp_critique = getattr(state.crp, 'crp_critique', None)
        threshold = getattr(crp_critique, 'threshold', None)
        threshold = threshold or 0.0
        state.step_order += 1

        if threshold >= DEFAULT_CRITIQUE_THRESHOLD or state.crp.retry_count >= 1:
            if state.crp.retry_count >= 1:
                logger.warning("CRP critique threshold too low, but max retries reached. Forcing progress.", extra={"threshold": threshold})
            else:
                logger.info("CRP critique threshold met", extra={"threshold": threshold})

            state.crp.status = "done"
            state.crp.retry_count = 0
            state.cur_expert = None # update cur_expert when stage is finished
            state.context = state.crp.crp_synthesis.aggregate_summary
        else:
            logger.warning("CRP critique threshold too low", extra={"threshold": threshold})
            state.cur_expert = "crp_researcher"
            state.crp.retry_count += 1

    else:
        raise ValueError(f"Unexpected CRP step: {state.cur_expert}")
    
    logger.info(
        "CRP supervisor exiting",
        extra={"next_expert": state.cur_expert},
    )

    deps.telemetry.capture(
        model_name="crp_supervisor",
        duration=0.01,
        step_order=state.step_order,
        output_data=f"Next Expert: {state.cur_expert}",
        messages=[SystemMessage(content=f"CRP Supervisor Logic. Managing Content Research Stage. Transitioning to {state.cur_expert}")],
        node="SUPERVISOR",
        expert="crp_supervisor",
        metrics={"total_tokens": 0, "input_tokens": 0, "output_tokens": 0},
    )
    return state


def pdmp_supervisor_node(state: MainState, config: RunnableConfig, deps: AgentDependencies) -> MainState:
    logger.info("PDMP supervisor entered", extra={"expert": state.cur_expert})
    
    if state.cur_expert is None:
        state.cur_expert = "pdmp_classifier"
        state.pdmp.status = "in_progress"
        state.step_order += 1
    
    elif state.cur_expert == "pdmp_classifier":
        state.cur_expert = "pdmp_nudger"
        state.step_order += 1
    elif state.cur_expert == "pdmp_nudger":
        state.cur_expert = "pdmp_critiquer"
        state.step_order += 1

    elif state.cur_expert == "pdmp_critiquer":
        critique_node = getattr(state.pdmp, 'pdmp_critique', None)
        threshold = getattr(critique_node, 'threshold', None)
        threshold = threshold or 0.0
        state.step_order += 1

        if threshold >= DEFAULT_CRITIQUE_THRESHOLD or state.pdmp.retry_count >= 1:
            if state.pdmp.retry_count >= 1:
                logger.warning("PDMP critique threshold too low, but max retries reached. Forcing progress.", extra={"threshold": threshold})
            else:
                logger.info("PDMP critique threshold met", extra={"threshold": threshold})

            state.pdmp.status = "done"
            state.pdmp.retry_count = 0
            state.cur_expert = None
            state.psy_analysis = state.pdmp.pdmp_classifier.aggregate_summary
            state.nudge_strategy = state.pdmp.pdmp_nudge.aggregate_summary
        else:
            logger.warning("PDMP critique threshold too low", extra={"threshold": threshold})
            state.cur_expert = "pdmp_classifier"
            state.pdmp.retry_count += 1

    else:
        raise ValueError(f"Unexpected PDMP step: {state.cur_expert}")
    
    logger.info(
        "PDMP supervisor exiting",
        extra={"next_procedural_node": state.cur_expert},
    )

    deps.telemetry.capture(
        model_name="pdmp_supervisor",
        duration=0.01,
        step_order=state.step_order,
        output_data=f"Next Node: {state.cur_expert}",
        messages=[SystemMessage(content=f"PDMP Supervisor Logic. Managing Persona & Design Stage. Transitioning to {state.cur_expert}")],
        node="SUPERVISOR",
        expert="pdmp_supervisor",
        metrics={"total_tokens": 0, "input_tokens": 0, "output_tokens": 0},
    )
    return state

def rgp_supervisor_node(state: MainState, config: RunnableConfig, deps: AgentDependencies) -> MainState:
    logger.info("RGP supervisor entered", extra={"cur_expert": state.cur_expert})
    
    if state.cur_expert is None:
        state.cur_expert = "rgp_generator"
        state.rgp.status = "in_progress"
        state.step_order += 1
    
    elif state.cur_expert == "rgp_generator":
        state.cur_expert = "rgp_finalizer"
        state.step_order += 1
    
    elif state.cur_expert == "rgp_finalizer":
        state.cur_expert = "rgp_critiquer"
        state.step_order += 1

    elif state.cur_expert == "rgp_critiquer":
        critique_node = getattr(state.rgp, 'rgp_critique', None)
        threshold = getattr(critique_node, 'threshold', None)
        threshold = threshold or 0.0
        state.step_order += 1

        if threshold >= DEFAULT_CRITIQUE_THRESHOLD or state.rgp.retry_count >= 1:
            if state.rgp.retry_count >= 1:
                logger.warning("RGP critique threshold too low, but max retries reached. Forcing progress.", extra={"threshold": threshold})
            else:
                logger.info("RGP critique threshold met", extra={"threshold": threshold})
            state.rgp.status = "done"
            state.rgp.retry_count = 0
            state.response = state.rgp.rgp_finalized.aggregate_summary
        else:
            logger.warning("RGP critique threshold too low", extra={"threshold": threshold})
            state.cur_expert = "rgp_generator"
            state.rgp.retry_count += 1

    else:
        raise ValueError(f"Unexpected RGP step: {state.cur_expert}")
    logger.info(
        "RGP supervisor exiting",
        extra={"next_expert": state.cur_expert},
    )

    deps.telemetry.capture(
        model_name="rgp_supervisor",
        duration=0.01,
        step_order=state.step_order,
        output_data=f"Next Node: {state.cur_expert}",
        messages=[SystemMessage(content=f"RGP Supervisor Logic. Managing Draft & Refine Stage. Transitioning to {state.cur_expert}")],
        node="SUPERVISOR",
        expert="rgp_supervisor",
        metrics={"total_tokens": 0, "input_tokens": 0, "output_tokens": 0}
    )
    return state
