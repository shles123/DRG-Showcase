from langchain_core.prompts import PromptTemplate
from .context import context_template
    
def get_raw_template(prompt_name: str) -> str:
    template_dict = {
        "context": context_template
    }
    return template_dict[prompt_name]

def get_prompt_template(prompt_name: str) -> PromptTemplate:
    try:
        raw_template = get_raw_template(prompt_name)
        prompt_template = PromptTemplate.from_template(raw_template)
        return prompt_template
    except Exception as e:
        raise ValueError(f"Error applying template {prompt_name}: {e}")
