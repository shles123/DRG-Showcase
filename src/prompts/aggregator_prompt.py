from typing import Any
from pydantic import BaseModel
from utils.prompt_utils import get_canonical_template, load_prompt_string

def build_aggregator_prompt(state: BaseModel, outputs: list) -> str:
    """Build aggregation prompt using template from prompt_utils"""
    
    # Get template info
    template = get_canonical_template(state.cur_canonical_node)
    explanation = template["explanation"]
    aggregator_task = template["aggregator_task"]
    aggregator_output = template["aggregator_output"]
    
    # Format outputs
    outputs_text = _format_outputs_text(outputs)
    
    prompt_template = load_prompt_string("templates/aggregator_template.md")
    prompt = prompt_template.format(
        canonical_node=state.cur_canonical_node,
        stage=state.cur_stage,
        explanation=explanation,
        input_text=state.input_text,
        aggregator_task=aggregator_task,
        num_outputs=len(outputs),
        outputs_text=outputs_text,
        aggregator_output=aggregator_output
    )
    
    return prompt

def _format_outputs_text(outputs: list) -> str:
    """Format outputs for display in prompt"""
    outputs_text = ""
    for i, output in enumerate(outputs, 1):
        skill_name = output.get('skill_name', f'Skill_{i}')
        outputs_text += f"\n--- {skill_name.upper()} ---\n"

        # Research outputs
        if 'extracted_info' in output:
            outputs_text += f"Analysis: {output['extracted_info']}\n"
        if 'identified_topics' in output:
            outputs_text += f"Topics: {output['identified_topics']}\n"
        if 'sources' in output:
            outputs_text += f"Sources: {len(output['sources'])} sources\n"
            
        # Synthesis outputs  
        if 'synthesized_message' in output:
            outputs_text += f"Synthesis: {output['synthesized_message']}\n"
            
        # Critique outputs (both Ctx and Psy)
        if 'critique_analysis' in output:
            outputs_text += f"Critique: {output['critique_analysis']}\n"
        if 'threshold' in output:
            outputs_text += f"Score: {output['threshold']}\n"
        if 'concern_flag' in output:
            outputs_text += f"Concerns: {'Yes' if output['concern_flag'] else 'No'}\n"
            
        # Psychological classifier outputs
        if 'stage_label' in output:
            outputs_text += f"Stage: {output['stage_label']}\n"
        if 'developmental_signal' in output:
            outputs_text += f"Signal: {output['developmental_signal']}\n"
        if 'reasoning' in output:
            outputs_text += f"Reasoning: {output['reasoning']}\n"
            
        # Psychological nudge outputs
        if 'nudge_strategy' in output:
            outputs_text += f"Strategy: {output['nudge_strategy']}\n"
        if 'target_psychological_shift' in output:
            outputs_text += f"Target Shift: {output['target_psychological_shift']}\n"
        if 'addressed_issue' in output:
            outputs_text += f"Addressed Issue: {output['addressed_issue']}\n"
        if 'nudge_text' in output:
            outputs_text += f"Nudge: {output['nudge_text']}\n"

        # Response drafting outputs
        if 'draft_content' in output:
            outputs_text += f"Draft: {output['draft_content']}\n"
        if 'feedback' in output and output['feedback']:
            outputs_text += f"Feedback: {output['feedback']}\n"
        if 'finalized_draft' in output:
            outputs_text += f"Finalized Draft: {output['finalized_draft']}\n"
    
    return outputs_text