# from typing import Any, Callable, Dict, List, Type
# from agents.json_executors import make_tool_executor
# from utils import extract_json_block
# from pydantic import BaseModel
# from langgraph.types import Command
# from prompts.template import get_chatprompt_template
# from llms.llm import create_openai_llm
# from graphs.state_types import MainState
# from utils import in_memory_handler
# from .kwargs_extractor import KWARGS_BY_TEMPLATE
# import logging

# # logging setup
# logger = logging.getLogger(__name__)
# logger.setLevel(logging.DEBUG)
# logger.addHandler(in_memory_handler)

# # llm import
# llm = create_openai_llm()

# def build_prompt_node(
#     template_key: str,
#     parser_model: Type[BaseModel],
#     update_fn: Callable[[BaseModel, Any], Dict[str,Any]],
#     next_fn: Callable[[BaseModel], str],
# ) -> Callable:
#     """
#     A node factory for LLM‐only JSON calls (no tools).
#     """
#     #for graph visualization i need to add -> Command[Literal["research_node", "synthesize_node", "__end__"]]:
#     def node(state: MainState) -> Command:
#         logger.info(f"{template_key} started task")
#         print(f"{template_key} started task")

#         prompt = get_chatprompt_template(template_key)
#         extractor = KWARGS_BY_TEMPLATE[template_key]
#         kwargs   = extractor(state)
#         formatted_prompt = prompt.format_prompt(**kwargs)
        
#         llm_with_parser = llm.with_structured_output(parser_model)
#         raw_response = llm_with_parser.invoke(formatted_prompt.to_messages())

#         logger.info(f"{template_key} finished task")
#         logger.debug(f"{template_key} response: {raw_response}")
#         print(f"{template_key} finished task")
        
#         return Command(
#             update=update_fn(raw_response, state),
#             goto=next_fn(raw_response)
#         )
#     return node


# def build_agent_node(
#     template_key: str,
#     parser_model: Type[BaseModel],
#     tools: List[Any],
#     update_fn: Callable[[BaseModel, Any], Dict[str,Any]],
#     next_fn: Callable[[BaseModel], str],
# ) -> Callable[[Any], Command]:
#     """
#     A node factory for LLM JSON calls with tools.
#     """
#     def node(state : MainState) -> Command:
#         logger.info(f"{template_key} agent starting task")
#         print(f"{template_key} agent starting task")
    
#         extractor = KWARGS_BY_TEMPLATE[template_key]
#         kwargs   = extractor(state)
#         executor = make_tool_executor(template_key, tools)

#         raw_response = executor.invoke(kwargs)
#         parsed = parser_model.model_validate(raw_response["output"])

#         logger.info(f"{template_key} agent finished task")
#         logger.debug(f"{template_key} response: {parsed}")
#         print(f"{template_key} agent finished task")
        
#         return Command(
#             update=update_fn(parsed, state),
#             goto=next_fn(parsed)
#         )
#     return node

