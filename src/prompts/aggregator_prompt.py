from typing import Any
from pydantic import BaseModel
from utils.prompt_utils import get_canonical_template
from prompts.prompt_templates import AGGREGATOR_PROMPT_TEMPLATE

def build_aggregator_prompt(state: BaseModel, outputs: list) -> str:
    """Build aggregation prompt using template from prompt_utils"""
    
    # Get template info
    template = get_canonical_template(state.cur_canonical_node)
    explanation = template["explanation"]
    aggregator_task = template["aggregator_task"]
    aggregator_focus = template["aggregator_focus"]
    aggregator_output = template["aggregator_output"]
    
    # Format outputs
    outputs_text = _format_outputs_text(outputs)
    
    prompt = AGGREGATOR_PROMPT_TEMPLATE.format(
        canonical_node=state.cur_canonical_node,
        stage=state.cur_stage,
        explanation=explanation,
        input_text=state.input_text,
        aggregator_task=aggregator_task,
        num_outputs=len(outputs),
        outputs_text=outputs_text,
        aggregator_focus=aggregator_focus,
        aggregator_output=aggregator_output
    )
    
    return prompt

def _format_outputs_text(outputs: list) -> str:
    """Format outputs for display in prompt"""
    outputs_text = ""
    for i, output in enumerate(outputs, 1):
        skill_name = getattr(output, 'skill_name', f'Skill_{i}')
        outputs_text += f"\n--- {skill_name.upper()} ---\n"
        
        # Research outputs
        if hasattr(output, 'extracted_info'):
            outputs_text += f"Analysis: {output.extracted_info}\n"
        if hasattr(output, 'identified_topics'):
            outputs_text += f"Topics: {output.identified_topics}\n"
        if hasattr(output, 'sources'):
            outputs_text += f"Sources: {len(output.sources)} sources\n"
            
        # Synthesis outputs  
        if hasattr(output, 'synthesized_message'):
            outputs_text += f"Synthesis: {output.synthesized_message}\n"
            
        # Critique outputs
        if hasattr(output, 'critique_analysis'):
            outputs_text += f"Critique: {output.critique_analysis}\n"
        if hasattr(output, 'threshold'):
            outputs_text += f"Score: {output.threshold}\n"
        if hasattr(output, 'concern_flag'):
            outputs_text += f"Concerns: {'Yes' if output.concern_flag else 'No'}\n"
    
    return outputs_text