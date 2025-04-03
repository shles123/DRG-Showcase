from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.language_models import BaseLanguageModel
from langchain_core.prompts import PromptTemplate
from llms.llm import create_openai_llm
from prompts.template import get_prompt_template
from tools import tavily_tool
from parsers.parser import (
    context_parser, 
    critique_context_parser, 
    psych_map_parser, 
    response_parser,
    critique_response_parser
)

llm = create_openai_llm()

def create_agent(llm: BaseLanguageModel, tools: list, prompt: str):
    partial_prompt = get_prompt_template(prompt)
    return create_react_agent(
        llm=llm,
        tools=tools,
        prompt=partial_prompt
    )

context_agent = create_agent(llm, [tavily_tool], "context")
context_executor = AgentExecutor(agent=context_agent, tools=[tavily_tool], verbose=True, return_intermediate_steps=True)