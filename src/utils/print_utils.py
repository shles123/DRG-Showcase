from typing import Any, List, Optional

def print_node_start(node_name: str, canonical_node: str = None):
    """Print when a node starts"""
    if canonical_node:
        print(f"{node_name} started task for {canonical_node}")
    else:
        print(f"{node_name} started task")

def print_node_end(node_name: str, canonical_node: str = None):
    """Print when a node finishes"""
    if canonical_node:
        print(f"{node_name} finished task for {canonical_node}")
    else:
        print(f"{node_name} finished task")

def print_planner_results(selected_skills: List[Any]):
    """Print planner skill selections with state changes"""
    print(f"📋 Planner selected {len(selected_skills)} subskills:")
    for i, skill in enumerate(selected_skills, 1):
        print(f"   {i}. {skill.skill_name}")
        print(f"      Justification: {skill.justification}")
    print(f"📦 State updated: selected_subskills = {len(selected_skills)} skills")

def print_skill_completion(response: Any, canonical_node: str):
    """Print skill completion details based on canonical node type"""
    skill_name = getattr(response, 'skill_name', 'Unknown')
    print(f"✅ Skill complete: skill_name='{skill_name}'")
    
    if canonical_node == "ctx_research":
        topics = getattr(response, 'identified_topics', [])
        info = getattr(response, 'extracted_info', '')
        sources = getattr(response, 'sources', [])
        print(f"   📋 Topics identified: {topics}")
        print(f"   📊 Extracted info: {info}")
        print(f"   📚 Sources found: {len(sources)}")
        
    elif canonical_node == "ctx_synthesis":
        message = getattr(response, 'synthesized_message', '')
        print(f"   🔄 Synthesized message: {message}")
        
    elif canonical_node == "ctx_critique":
        analysis = getattr(response, 'critique_analysis', '')
        threshold = getattr(response, 'threshold', 'N/A')
        meets_threshold = getattr(response, 'concern_flag', 'N/A')
        print(f"   🔍 Critique analysis: {analysis}")
        print(f"   ⭐ Critique score: {threshold}")
        print(f"   ✅ Meets threshold: {meets_threshold}")

        # ✅ PDMS Nodes
    elif canonical_node == "psy_classifier":
        # For psychological classification/profiling skills
        developmental_signal = getattr(response, 'developmental_signal', '')
        stage_label = getattr(response, 'stage_label', '')
        reasoning = getattr(response, 'reasoning', 'N/A')
        print(f"   🧠 Psychological profile: {developmental_signal}")
        print(f"   🏷️ Classification: {stage_label}")
        print(f"   📈 Confidence: {reasoning}")
        
    elif canonical_node == "psy_nudge":
        # For nudge strategy generation skills
        strategy = getattr(response, 'nudge_strategy', '')
        target_psychological_shift = getattr(response, 'target_psychological_shift', '')
        addressed_issue = getattr(response, 'addressed_issue', 'N/A')
        nudge_text = getattr(response, 'nudge_text', 'N/A')
        print(f"   🎯 Nudge strategy: {strategy}")
        print(f"   📋 Target psychological shift: {target_psychological_shift}")
        print(f"   📊 Addressed issue: {addressed_issue}")
        print(f"   💬 Nudge text: {nudge_text}")

    elif canonical_node == "psy_critique":
        # For psychological critique skills
        analysis = getattr(response, 'critique_analysis', '')
        score = getattr(response, 'critique_score', 'N/A')
        threshold = getattr(response, 'threshold', 'N/A')
        recommendations = getattr(response, 'recommendations', [])
        print(f"   🔍 Psychological critique: {analysis}")
        print(f"   ⭐ Critique score: {score}")
        print(f"   📊 Threshold: {threshold}")
        print(f"   💡 Recommendations: {len(recommendations)}")

def print_executor_state_change(stage: str, canonical_node: str, num_results: int):
    """Print executor state changes"""
    print(f"📦 State updated: {stage}.{canonical_node} now contains {num_results} outputs")

def print_aggregation_details(canonical_node: str, outputs: List[Any], aggregated_result: str):
    """Print aggregation inputs, outputs and state changes"""
    print(f"📊 Aggregating {len(outputs)} outputs:")
    for i, output in enumerate(outputs, 1):
        skill_name = getattr(output, 'skill_name', f'Output_{i}')
        print(f"   {i}. {skill_name}")

    # Handle AIMessage content extraction
    if hasattr(aggregated_result, 'content'):
        result_text = aggregated_result.content
    else:
        result_text = str(aggregated_result)

    print(f"🔄 Aggregation result: {result_text}")
    print(f"📦 State updated: aggregate_output set for {canonical_node}")

def print_critique_completion(canonical_node: str, threshold: Optional[float], threshold_passed: Optional[bool]):
    """Print critique completion details and state changes"""
    print(f"🎯 Processing critique completion for {canonical_node}")
    print(f"📈 Critique threshold calculated: {threshold}")
    print(f"✅ Threshold passed: {threshold_passed}")
    print(f"📦 State updated: threshold = {threshold}, threshold_passed = {threshold_passed}")