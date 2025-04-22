from typing import Any, Callable, Dict, List, Literal, Type, Union
from agents.json_executors import make_tool_executor
from utils import extract_json_block
from pydantic import BaseModel
from langgraph.types import Command
from prompts.template import get_chatprompt_template
from llms.llm import create_openai_llm
from graph.types import MainState
from utils import in_memory_handler
import logging

# logging setup
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)
logger.addHandler(in_memory_handler)

# llm import
llm = create_openai_llm()


def build_prompt_node(
    template_key: str,
    parser_model: Type[BaseModel],
    extract_args: Callable[[Any], Dict[str,Any]],
    update_fn: Callable[[BaseModel, Any], Dict[str,Any]],
    next_fn: Callable[[BaseModel], str],
) -> Callable:
    """
    A node factory for LLM‐only JSON calls (no tools).
    """
    #for graph visualization i need to add -> Command[Literal["research_node", "synthesize_node", "__end__"]]:
    def node(state: MainState) -> Command:
        logger.info(f"{template_key} started task")
        print(f"{template_key} started task")
        # 1) build the prompt
        prompt = get_chatprompt_template(template_key)
        args   = extract_args(state)
        formatted_prompt = prompt.format_prompt(**args)

        # 2) invoke the LLM directly
        raw_response = llm.invoke(formatted_prompt.to_messages())
        data = extract_json_block(raw_response.content)

        # 3) parse
        parsed = parser_model.model_validate(data)

        # 4) log the response
        logger.info(f"{template_key} finished task")
        logger.debug(f"{template_key} response: {parsed}")
        print(f"{template_key} finished task")
        
        # 5) Update and goto
        return Command(
            update=update_fn(parsed, state),
            goto=  next_fn(parsed)
        )
    return node


def build_agent_node(
    template_key: str,
    parser_model: Type[BaseModel],
    extract_args: Callable[[Any], Dict[str,Any]],
    tools: List[Any],
    update_fn: Callable[[BaseModel, Any], Dict[str,Any]],
    next_fn: Callable[[BaseModel], str],
) -> Callable[[Any], Command]:
    """
    Creates a node that:
      1) Builds inputs via extract_args(state)
      2) Spins up a tool-enabled AgentExecutor via make_tool_executor
      3) Invokes it, parses its JSON output with parser_model
      4) Emits a Command(update={update_key: ...}, goto=next_fn(parsed))
    """
    def node(state : MainState) -> Command:
        logger.info(f"{template_key} agent starting task")
        print(f"{template_key} agent starting task")
        # 1) build args & executor
        args     = extract_args(state)
        executor = make_tool_executor(template_key, tools)

        # 2) call the agent
        raw      = executor.invoke(args)
        data     = raw["output"]

        # 3) parse
        parsed   = parser_model.model_validate(data)
        
        # 4) log the response
        logger.info(f"{template_key} agent finished task")
        logger.debug(f"{template_key} response: {parsed}")
        print(f"{template_key} agent finished task")
        
        # 5) update + goto
        return Command(
            update=update_fn(parsed, state),
            goto=next_fn(parsed)
        )
    return node

