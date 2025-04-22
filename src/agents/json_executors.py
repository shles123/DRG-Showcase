from langchain.agents import AgentExecutor, create_json_chat_agent
from llms.llm import create_openai_llm
from prompts.template import get_chatprompt_template

llm = create_openai_llm()

def make_tool_executor(template_key: str, tools: list) -> AgentExecutor:
    """
    A tool‑enabled executor (e.g. for research_node).
    """
    prompt = get_chatprompt_template(template_key)
    agent = create_json_chat_agent(llm=llm, tools=tools, prompt=prompt)
    return AgentExecutor(agent=agent, tools=tools, handle_parsing_errors=True)
