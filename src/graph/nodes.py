from langchain.schema import HumanMessage, SystemMessage
from langgraph.types import Command
from langchain.agents import AgentExecutor, create_json_chat_agent
from typing import Literal
from tools import tavily_tool
from llms.llm import create_openai_llm
from utils import extract_json_block
from prompts.template import get_chatprompt_template
from utils import in_memory_handler, build_prompt_node, build_agent_node
import logging
from parsers import *
from .types import MainState

# logging setup
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)
logger.addHandler(in_memory_handler)

# llm import
llm = create_openai_llm()

############### Context and its Subgraph #################
##########################################################

def context_node(state: MainState) -> MainState:
    return state

crs_supervisor_node = build_prompt_node(
    template_key="crs_supervisor",
    parser_model=crs_supervisor_response,
    extract_args=lambda state: {
        "current_context": state.crs.context or "No context done yet",
        "critique": state.crs.critique_context or "No critique done yet",
        "research": state.crs.research or "No research done yet",
        "input_text": state.input_text
    },
    update_fn=lambda parsed, state: (
        {
          "context": state.crs.context,
          "crs":     state.crs
        }
    ) if parsed.next == "Done" else (
        { "crs": state.crs.copy(update={ "crs_supervisor": parsed }) }
    ),
    next_fn=lambda parsed: "__end__" if parsed.next == "Done" else parsed.next
    
)

research_node = build_agent_node(
    template_key="research",
    parser_model=research_response,
    extract_args=lambda state: {
        "input_text":   state.input_text,
        "current_context": state.crs.context or "No context done yet",
        "past_research": state.crs.research or "No previous research",
        "tools": "tavily_tool",
        "tool_names": [tavily_tool.name]
    },
    tools=[tavily_tool],
    update_fn=lambda parsed, state: {
        "crs": state.crs.copy(update={ "research": parsed })
    },
    next_fn=lambda _: "crs_supervisor_node",
)

synthesize_node = build_prompt_node(
    template_key="synthesize",
    parser_model=synthesize_response,
    extract_args=lambda state: {
        "input_text":   state.input_text,
        "past_research": state.crs.research or "No previous research",
    },
    update_fn=lambda parsed, state: {
        "crs": state.crs.copy(update={"context": parsed})
    },
    next_fn=lambda _: "critique_context_node"
)

critique_context_node = build_prompt_node(
    template_key="critique_context",
    parser_model=critique_context_response,
    extract_args=lambda state: {
        "current_context": state.crs.context or "No context done yet",
        "input_text": state.input_text
    },
    update_fn=lambda parsed, state: {
        "crs": state.crs.copy(update={"critique_context": parsed})
    }, 
    next_fn=lambda _: "crs_supervisor_node"
)


# def crs_supervisor_node(state: MainState) -> Command[Literal["research_node", "synthesize_node", "__end__"]]:
#     logger.info("CRS supervisor agent starting task")
#     prompt = get_chatprompt_template("crs_supervisor")
#     formatted_prompt = prompt.format_prompt(
#         current_context=state.crs.get("context", "No context done yet"),
#         critique=state.crs.get("critique_context", "no critique done yet"),
#         research=state.crs.get("research", "No research done yet"),
#         input_text=state.get["input_text"]
#     )
#     raw_response = llm.invoke(formatted_prompt.to_messages())
    
#     try:
#         response_json = extract_json_block(raw_response.content)
#         parsed_response = crs_supervisor_response.model_validate(response_json)
#         logger.info("CRS supervisor agent finished task")
#         logger.debug(f"CRS supervisor response: {parsed_response}")
        
#         if parsed_response.next == "Done":
#             # When done, update main state context with synthesized data
#             return Command(
#                 update={
#                     "context": state.src.get("context", {}),
#                     "crs": {
#                         "research": state.get("research", {}),
#                         "context": state.get("context", {}),
#                         "critique": state.get("critique_context", {}),
#                     }
#                 },
#                 goto="__end__"
#             )
#         else:
#             return Command(
#                 update={
#                     "next": parsed_response.next,
#                     "status": parsed_response.status,
#                     "justification": parsed_response.justification
#                 },
#                 goto=parsed_response.next
#             )
#     except Exception as e:
#         print(f"Error parsing supervisor response: {e}")
#         raise

# def research_node(state: MainState) -> Command[Literal["crs_supervisor_node"]]:
#     logger.info("Research agent starting task")
#     prompt = get_chatprompt_template("research")
#     research_agent = create_json_chat_agent(
#         llm,
#         tools=[tavily_tool],
#         prompt=prompt
#     )
#     research_exector = AgentExecutor(
#         agent=research_agent,
#         tools=[tavily_tool]
#     )
#     try:
#         raw_response = research_exector.invoke({
#             "input_text": state["input_text"],
#             "current_context": state.get("context", "No context yet"),
#             "past_research": state.get("research", "No previous research"),
#             "tools": "tavily_tool",
#             "tool_names": [tavily_tool.name]
#         })
#         parsed_response = research_response.model_validate(raw_response['output'])
        
#         logger.info("Research agent finished task")
#         logger.debug(f"Research agent response: {parsed_response}")
#         return Command(
#             update={
#                 "research": parsed_response
#             },
#             goto="crs_supervisor_node"
#         )
#     except Exception as e:
#         print(f"Error parsing research response: {e}")
#         raise


# def synthesize_node(state: MainState) -> Command[Literal["critique_context_node"]]:
#     logger.info("Synthesize agent starting task")

#     prompt = get_chatprompt_template("synthesize")
#     synthesizer_agent = create_json_chat_agent(
#         llm,
#         tools=[],
#         prompt=prompt
#     )
#     synthesizer_exector = AgentExecutor(
#         agent=synthesizer_agent,
#         tools=[]
#     )

#     try:
#         raw_response = synthesizer_exector.invoke({
#             "input_text": state["input_text"],
#             "past_research": state.get("research", "No previous research"),
#             "tools": "",
#             "tool_names": []
#         })
#         parsed_response = synthesize_response.model_validate(raw_response['output'])
#         logger.debug(f"Synthesizer agent response: {parsed_response}")

#         logger.info("Synthesize agent finished task")
#         logger.debug(f"Synthesize agent response: {parsed_response}")
#         return Command(
#             update={    
#                 "context": parsed_response
#             },
#             goto="critique_context_node"
#         )
    
#     except Exception as e:
#         print(f"Error parsing research response: {e}")
#         raise

# def critique_context_node(state: MainState) -> Command[Literal["crs_supervisor_node"]]:
#     logger.info("critique agent starting task")

#     prompt = get_chatprompt_template("critique")
#     critique_agent = create_json_chat_agent(
#         llm,
#         tools=[],
#         prompt=prompt
#     )
#     critique_exector = AgentExecutor(
#         agent=critique_agent,
#         tools=[]
#     )
#     try:
#         raw_response = critique_exector.invoke({
#             "current_context": state.get("context", "No previous context"),
#             "input_text": state["input_text"],
#             "tools": "",
#             "tool_names": []
#         })
#         parsed_response = critique_context_response.model_validate(raw_response['output'])

#         logger.info("Critique agent finished task")
#         logger.debug(f"Critique agent response: {parsed_response}")

#         return Command(
#             update={    
#                 "critique_context": parsed_response
#             },
#             goto="crs_supervisor_node"
#         )
    
#     except Exception as e:
#         print(f"Error parsing critique response: {e}")
#         raise


############### Psych Mapping and its Subgraph ################
###############################################################
def psych_dev_node(state: MainState) -> MainState:
    return state

def pdms_supervisor_node(state: MainState) -> Command[Literal["stage_classifier_node", "__end__"]]:
    print("PDMS supervisor agent starting task")
    logger.info("PDMS supervisor agent starting task")
    prompt = get_chatprompt_template("pdms_supervisor")
    formatted_prompt = prompt.format_prompt(
        context=state.get("context", "No context done yet"),
        stage_classifification=state.get("stage_classifier", "No research done yet"),
        critique_psych=state.get("critique_psych", "no critique done yet"),
        input_text=state["input_text"]
    )
    raw_response = llm.invoke(formatted_prompt.to_messages())
    
    try:
        response_json = extract_json_block(raw_response.content)
        parsed_response = pdms_supervisor_response.model_validate(response_json)
        print("Parsed PDMS supervisor response:", parsed_response)
        print("PDMS supervisor agent finished task")
        logger.info("PDMS supervisor agent finished task")
        logger.debug(f"PDMS supervisor response: {parsed_response}")
        
        if parsed_response.next == "Done":
            return Command(
                update={
                    "psych_stage": state.get("stage_classifier", {}),
                    "pdms_state": {
                        "stage_classifier": state.get("stage_classifier", {}),
                        "nudge_generator": state.get("nudge_generator", {}),
                        "critique_psych": state.get("critique_psych", {}),
                    }
                },
                goto="__end__"
            )
        else:
            return Command(
                update={
                    "next": parsed_response.next,
                    "status": parsed_response.status,
                    "justification": parsed_response.justification
                },
                goto=parsed_response.next
            )
    except Exception as e:
        print(f"Error parsing supervisor response: {e}")
        raise

def stage_classifier_node(state: MainState) -> Command[Literal["nudge_recommendation_node"]]:
    logger.info("Stage classifier agent starting task")
    logger.info("Stage classifier agent starting task")
    prompt = get_chatprompt_template("stage_classifier")
    formatted_prompt = prompt.format_prompt(
        context=state.get("context", "No context done yet"),
        input_text=state["input_text"]
    )
    raw_response = llm.invoke(formatted_prompt.to_messages())
    try:
        response_json = extract_json_block(raw_response.content)
        parsed_response = stage_classifier_response.model_validate(response_json)
        logger.info("Stage classifier finished task")
        logger.debug(f"Stage classifier response: {parsed_response}")
        print("Stage classifier response:", parsed_response)
        print("Stage classifier agent finished task")
    
        return Command(
            update={
                "stage": parsed_response.stage,
                "justification": parsed_response.justification
            },
            goto="nudge_recommendation_node"
        )
    except Exception as e:
        print(f"Error parsing stage classifier response: {e}")
        raise

def nudge_recommendation_node(state: MainState) -> Command[Literal["pdms_supervisor_node"]]:
    return None

def critique_psych_node(state: MainState) -> Command[Literal["pdms_supervisor_node"]]:
    return None

# Response Draft Step and its Subgraph

def response_node(state: MainState) -> MainState:
    return state

################## old code saved for future reference ###############
######################################################################


# def psychological_mapping_node(state: Main_State):
#     format_instructions = psych_map_parser.get_format_instructions()

#     system_prompt_template = """
#         You are an expert in analyzing the psychological developement, based on the STAGES Model, of the user based on the **Input Text** and 
#         **Context**. The desired description of each key and response format is given by the following:
#         Response Format: {format_instructions}
#     """

#     human_prompt_template = """
#         Input Text: {input_text}
#         Context: {context}
#     """

#     system_prompt = system_prompt_template.format(
#         format_instructions=format_instructions  
#     )

#     human_prompt = human_prompt_template.format(
#         input_text=state["input_text"],
#         context=state["context"]
#     )
    
#     chain = llm | psych_map_parser
#     parsed_psych_stage = chain.invoke([SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)])
#     return {"psych_stage": parsed_psych_stage.model_dump()}

# def response_node(state: Main_State):
#     format_instructions = response_parser.get_format_instructions()

#     system_prompt_template= """
#     You are a master of crafting engaging, thought-provoking, and viral social media responses. Your goal is to generate a short, impactful 
#     reply that challenges perspectives and encourages engagement. Guidelines for Response Creation are as follows:
#     -Concise & Impactful: Keep responses tweet-length or comment-length, making every word count.
#     -Tone Adaptability: Choose the most effective tone—witty, humorous, sarcastic, or insightful—based on the psychological development stage of the original poster.
#     -Challenge, Don’t Dismiss: Offer a new perspective in a way that intrigues rather than alienates.
#     -Clever, Not Antagonistic: If using sarcasm or humor, ensure it remains sharp, engaging, and thought-provoking, not hostile.
#     -Encourage Reflection: Subtly nudge the reader to rethink their stance, rather than outright rejecting their viewpoint.
    
#     Adapt your response to best fit the **Input Text**, **Context** and **Psych_stage** of the user.
#     Return format: {format_instructions}
#         """

#     human_prompt_template = """
#         Input Text: {input_text}
#         context: {context}
#         Psych Stage: {psych_stage}
#     """

#     system_prompt = system_prompt_template.format(
#         format_instructions=format_instructions  
#     )

#     human_prompt = human_prompt_template.format(
#         input_text=state["input_text"],
#         context=state["context"],
#         psych_stage=state["psych_stage"]
#     )
    
#     chain = llm | response_parser
#     parsed_response = chain.invoke([SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)])
#     return {"response": parsed_response}

# def critique_response_node(state: Main_State):
#     format_instructions = critique_response_parser.get_format_instructions()

#     system_prompt_template = """
#         You are an expert in evaluating and critiquing social media responses based on their authenticity, engagement potential, and factual 
#         accuracy. Your goal is to analyze a generated response and assess how well it aligns with human-like social media engagement and 
#         factual credibility.The desired description of each key and response format is given by the following:
#         Response Format: {format_instructions}
#     """

#     human_prompt_template = """
#         Response: {response}
#     """

#     system_prompt = system_prompt_template.format(
#         format_instructions=format_instructions  
#     )

#     human_prompt = human_prompt_template.format(
#         response=state["response"]
#     )
    
#     chain = llm | critique_response_parser
#     parsed_critque_response = chain.invoke([SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)])
#     return {"critique_response": parsed_critque_response.model_dump()}