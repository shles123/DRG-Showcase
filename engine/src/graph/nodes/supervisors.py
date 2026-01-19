from dataclasses import dataclass
from typing import Callable, List

from utils.logger import get_logger
from graph.state import MainState
from core.constants import DEFAULT_CRITIQUE_THRESHOLD
from langchain_core.messages import SystemMessage
from langchain_core.runnables import RunnableConfig
from graph.dependencies import AgentDependencies

logger = get_logger(__name__)


@dataclass
class PhaseSupervisorConfig:
    """Configuration for a phase supervisor.
    
    Attributes:
        phase_name: The phase identifier (e.g., "crp", "pdmp", "rgp")
        expert_sequence: List of expert suffixes in order (e.g., ["researcher", "synthesizer", "critiquer"])
        critique_agg_attr: Attribute name for the critique aggregator on the phase state
        log_description: Human-readable description of the phase for logging
        on_complete: Callback to extract final outputs when phase completes
    """
    phase_name: str
    expert_sequence: List[str]
    critique_agg_attr: str
    log_description: str
    on_complete: Callable[[MainState], None]


def create_phase_supervisor(phase_config: PhaseSupervisorConfig):
    """Factory that generates a supervisor node function from configuration.
    
    This reduces code duplication by extracting the common supervisor pattern:
    1. Expert progression through a defined sequence
    2. Critique threshold evaluation with retry logic
    3. Telemetry capture
    
    Args:
        phase_config: PhaseSupervisorConfig defining the phase behavior
        
    Returns:
        A supervisor node function compatible with the graph
    """
    def supervisor_node(state: MainState, config: RunnableConfig, deps: AgentDependencies) -> MainState:
        phase_state = getattr(state, phase_config.phase_name)
        prefix = phase_config.phase_name
        
        logger.info(f"{prefix.upper()} supervisor entered", extra={"cur_expert": state.cur_expert})
        
        # Build full expert names with phase prefix
        experts = [f"{prefix}_{name}" for name in phase_config.expert_sequence]
        first_expert = experts[0]
        critiquer = experts[-1]  # Last expert should be the critiquer
        
        if state.cur_expert is None:
            # Initial entry: start with first expert
            state.cur_expert = first_expert
            phase_state.status = "in_progress"
            state.step_order += 1
            
        elif state.cur_expert == critiquer:
            # Critique evaluation
            critique_agg = getattr(phase_state, phase_config.critique_agg_attr, None)
            threshold = getattr(critique_agg, 'score', None) if critique_agg else None
            threshold = threshold or 0.0
            state.step_order += 1
            
            if threshold >= DEFAULT_CRITIQUE_THRESHOLD or phase_state.retry_count >= 1:
                if phase_state.retry_count >= 1:
                    logger.warning(
                        f"{prefix.upper()} critique threshold too low, but max retries reached. Forcing progress.",
                        extra={"threshold": threshold}
                    )
                else:
                    logger.info(f"{prefix.upper()} critique threshold met", extra={"threshold": threshold})
                
                phase_state.status = "done"
                phase_state.retry_count = 0
                state.cur_expert = None
                phase_config.on_complete(state)  # Extract phase-specific outputs
            else:
                logger.warning(f"{prefix.upper()} critique threshold too low", extra={"threshold": threshold})
                state.cur_expert = first_expert  # Restart from first expert
                phase_state.retry_count += 1
                
        elif state.cur_expert in experts:
            # Progress to next expert in sequence
            current_idx = experts.index(state.cur_expert)
            if current_idx + 1 < len(experts):
                state.cur_expert = experts[current_idx + 1]
            state.step_order += 1
        else:
            raise ValueError(f"Unexpected {prefix.upper()} step: {state.cur_expert}")
        
        logger.info(
            f"{prefix.upper()} supervisor exiting",
            extra={"next_expert": state.cur_expert},
        )
        
        deps.telemetry.capture(
            model_name=f"{prefix}_supervisor",
            duration=0.01,
            step_order=state.step_order,
            output_data=f"Next Expert: {state.cur_expert}",
            messages=[SystemMessage(content=f"{prefix.upper()} Supervisor Logic. Managing {phase_config.log_description}. Transitioning to {state.cur_expert}")],
            node="SUPERVISOR",
            expert=f"{prefix}_supervisor",
            metrics={"total_tokens": 0, "input_tokens": 0, "output_tokens": 0},
        )
        
        return state
    
    return supervisor_node


# --- Phase completion callbacks ---

def _crp_on_complete(state: MainState) -> None:
    """Extract CRP phase outputs on completion."""
    synthesis_agg = state.crp.crp_synthesis_agg
    state.context = synthesis_agg.summary if synthesis_agg else None


def _pdmp_on_complete(state: MainState) -> None:
    """Extract PDMP phase outputs on completion."""
    classifier_agg = state.pdmp.pdmp_classifier_agg
    nudge_agg = state.pdmp.pdmp_nudge_agg
    state.psy_analysis = classifier_agg.summary if classifier_agg else None
    state.nudge_strategy = nudge_agg.summary if nudge_agg else None


def _rgp_on_complete(state: MainState) -> None:
    """Extract RGP phase outputs on completion."""
    finalizer_agg = state.rgp.rgp_finalized_agg
    if finalizer_agg:
        state.response = getattr(finalizer_agg, 'selected_draft', None) or finalizer_agg.summary
    else:
        state.response = None


# --- Phase supervisor configurations ---

CRP_CONFIG = PhaseSupervisorConfig(
    phase_name="crp",
    expert_sequence=["researcher", "synthesizer", "critiquer"],
    critique_agg_attr="crp_critique_agg",
    log_description="Content Research Stage",
    on_complete=_crp_on_complete,
)

PDMP_CONFIG = PhaseSupervisorConfig(
    phase_name="pdmp",
    expert_sequence=["classifier", "nudger", "critiquer"],
    critique_agg_attr="pdmp_critique_agg",
    log_description="Persona & Design Stage",
    on_complete=_pdmp_on_complete,
)

RGP_CONFIG = PhaseSupervisorConfig(
    phase_name="rgp",
    expert_sequence=["generator", "finalizer", "critiquer"],
    critique_agg_attr="rgp_critique_agg",
    log_description="Draft & Refine Stage",
    on_complete=_rgp_on_complete,
)


# --- Generate supervisor nodes from configs ---

crp_supervisor_node = create_phase_supervisor(CRP_CONFIG)
pdmp_supervisor_node = create_phase_supervisor(PDMP_CONFIG)
rgp_supervisor_node = create_phase_supervisor(RGP_CONFIG)


# --- Global supervisor (unique logic, not factored) ---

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
