import logging
from typing import Any, List, Optional
from utils.logging_utils import get_logger


def _resolve_logger(logger: Optional[logging.Logger]) -> logging.Logger:
    return logger or get_logger(__name__)


def print_node_start(node_name: str, canonical_node: str = None, logger: Optional[logging.Logger] = None):
    """Log when a node starts"""
    log = _resolve_logger(logger)
    if canonical_node:
        log.info("%s started task", node_name, extra={"canonical_node": canonical_node})
    else:
        log.info("%s started task", node_name)


def print_node_end(node_name: str, canonical_node: str = None, logger: Optional[logging.Logger] = None):
    """Log when a node finishes"""
    log = _resolve_logger(logger)
    if canonical_node:
        log.info("%s finished task", node_name, extra={"canonical_node": canonical_node})
    else:
        log.info("%s finished task", node_name)


def print_planner_results(selected_skills: List[Any], logger: Optional[logging.Logger] = None):
    """Log planner skill selections with state changes"""
    log = _resolve_logger(logger)
    log.info("Planner selected %s subskills", len(selected_skills))
    for i, skill in enumerate(selected_skills, 1):
        log.debug("Selected skill %s: %s", i, skill.skill_name)
        log.debug("Justification: %s", skill.justification)
    log.info("State updated: selected_subskills = %s skills", len(selected_skills))


def print_skill_completion(response: Any, canonical_node: str, logger: Optional[logging.Logger] = None):
    """Log skill completion details based on canonical node type"""
    log = _resolve_logger(logger)
    skill_name = response.get('skill_name', 'Unknown Skill Name')
    log.info("Skill complete", extra={"skill_name": skill_name, "canonical_node": canonical_node})
    
    if canonical_node == "ctx_research":
        topics = response.get('identified_topics', [])
        info = response.get('extracted_info', '')
        sources = response.get('sources', [])
        log.debug("Topics identified: %s", topics)
        log.debug("Extracted info: %s", info)
        log.debug("Sources found: %s", len(sources))
        
    elif canonical_node == "ctx_synthesis":
        message = response.get('synthesized_message', '')
        log.debug("Synthesized message: %s", message)
        
    elif canonical_node == "ctx_critique":
        analysis = response.get('critique_analysis', '')
        threshold = response.get('threshold', 'N/A')
        concern_flag = response.get('concern_flag', 'N/A')
        log.debug("Critique analysis: %s", analysis)
        log.debug("Critique score: %s", threshold)
        log.debug("Threshold met: %s", concern_flag)

        # ✅ PDMS Nodes
    elif canonical_node == "psy_classifier":
        # For psychological classification/profiling skills
        developmental_signal = response.get('developmental_signal', '')
        stage_label = response.get('stage_label', '')
        reasoning = response.get('reasoning', 'N/A')
        log.debug("Psychological profile: %s", developmental_signal)
        log.debug("Classification: %s", stage_label)
        log.debug("Confidence: %s", reasoning)
        
    elif canonical_node == "psy_nudge":
        # For nudge strategy generation skills
        strategy = response.get('nudge_strategy', '')
        target_shift = response.get('target_psychological_shift', '')
        addressed_issue = response.get('addressed_issue', 'N/A')
        nudge_text = response.get('nudge_text', 'N/A')
        log.debug("Nudge strategy: %s", strategy)
        log.debug("Target psychological shift: %s", target_shift)
        log.debug("Addressed issue: %s", addressed_issue)
        log.debug("Nudge text: %s", nudge_text)

    elif canonical_node == "psy_critique":
        # For psychological critique skills
        analysis = response.get('critique_analysis', '')
        threshold = response.get('threshold', 'N/A')
        concern_flag = response.get('concern_flag', 'N/A')
        log.debug("Psychological critique: %s", analysis)
        log.debug("Critique score: %s", threshold)
        log.debug("Threshold flag: %s", concern_flag)

def print_executor_state_change(stage: str, canonical_node: str, num_results: int, logger: Optional[logging.Logger] = None):
    """Log executor state changes"""
    log = _resolve_logger(logger)
    log.info("State updated: %s.%s now contains %s outputs", stage, canonical_node, num_results)

def print_aggregation_details(canonical_node: str, outputs: List[Any], aggregated_result: str, logger: Optional[logging.Logger] = None):
    """Log aggregation inputs, outputs and state changes"""
    log = _resolve_logger(logger)
    log.info("Aggregating %s outputs", len(outputs), extra={"canonical_node": canonical_node})
    for i, output in enumerate(outputs, 1):
        skill_name = output.get('skill_name', f'Output_{i}')
        log.debug("Aggregation input %s: %s", i, skill_name)

    # Handle AIMessage content extraction
    if hasattr(aggregated_result, 'content'):
        result_text = aggregated_result.content
    else:
        result_text = str(aggregated_result)

    log.info("Aggregation result captured", extra={"canonical_node": canonical_node})
    log.debug("Aggregated summary: %s", result_text)
    log.info("State updated: aggregate_summary set", extra={"canonical_node": canonical_node})

def print_critique_completion(canonical_node: str, threshold: Optional[float], threshold_passed: Optional[bool], logger: Optional[logging.Logger] = None):
    """Log critique completion details and state changes"""
    log = _resolve_logger(logger)
    log.info("Processing critique completion", extra={"canonical_node": canonical_node})
    log.debug("Critique threshold calculated: %s", threshold)
    log.debug("Threshold passed: %s", threshold_passed)
    log.info("State updated: threshold metrics stored", extra={"canonical_node": canonical_node})
