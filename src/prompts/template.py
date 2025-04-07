from langchain_core.prompts import PromptTemplate, ChatPromptTemplate, MessagesPlaceholder
from prompts import TEMPLATES
    
def get_raw_template(prompt_name: str) -> str:
    return TEMPLATES[prompt_name]

def get_prompt_template(prompt_name: str) -> PromptTemplate:
    try:
        raw_template = get_raw_template(prompt_name)
        prompt_template = PromptTemplate.from_template(raw_template)
        return prompt_template
    except Exception as e:
        raise ValueError(f"Error applying template {prompt_name}: {e}")

def get_raw_dict_template(prompt_name: str) -> dict:
    return TEMPLATES[prompt_name]

def get_chatprompt_template(prompt_name: str) -> ChatPromptTemplate:
    try:
        raw_template = get_raw_dict_template(prompt_name)
        chat_prompt = ChatPromptTemplate.from_messages([
            ("system", raw_template["system"]),
            ("human", raw_template["human"]),
            MessagesPlaceholder("agent_scratchpad", optional=True),
        ])
        return chat_prompt
    except Exception as e:
        raise ValueError(f"Error applying template {prompt_name}: {e}")
