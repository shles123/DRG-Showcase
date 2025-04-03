from langchain.schema import HumanMessage, SystemMessage
from llms.llm import create_openai_llm
from utils import extract_json_block
from .types import State
from agents.agents import (
    context_executor
)
from parsers.parser import *


llm = create_openai_llm()

def context_node(state: State):
    agent_output = context_executor.invoke(state)
    # print("\n\nINTERMEDIATE STEPS:")
    # for step in agent_output["intermediate_steps"]:
    #     print(step)
    parsed = context_parser.parse(extract_json_block(agent_output['output']))
    return {"context": parsed.model_dump()}

# context_parser = PydanticOutputParser(pydantic_object=ContextResponse)
# critique_context_parser = PydanticOutputParser(pydantic_object=CritiqueContextResponse)
# psych_map_parser = PydanticOutputParser(pydantic_object=PsychologicalMappingResponse)
# response_parser = PydanticOutputParser(pydantic_object=ResponseResponse)
# critique_response_parser = PydanticOutputParser(pydantic_object=CtitiqueResponseResponse)

# def context_node(state: State):
#     format_instructions = context_parser.get_format_instructions()
    
#     system_prompt_template = """
#         You are an expert in analyzing and contextualizing social media posts. Your task is to examine the provided post, **Input Text**, 
#         extract key insights, and respond in a structured format. The desired description of each key and response format is given by the following:
#         Response Format: {format_instructions}
#     """

#     human_prompt_template = """
#         Input Text:{input_text}
#     """

#     system_prompt = system_prompt_template.format(
#         format_instructions=format_instructions 
#     )

#     human_prompt = human_prompt_template.format(
#         input_text=state["input_text"] 
#     )
    
#     chain = llm | context_parser
#     parsed_context = chain.invoke([SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)])
#     return {"context": parsed_context.model_dump()}

def critique_context_node(state: State):
    format_instructions = critique_context_parser.get_format_instructions()

    system_prompt_template = """
        You are an expert in critically analyzing and evaluating contextual accuracy. Your task is to assess whether the provided 
        **Context** accurately represents the **Input Text** while maintaining factual correctness, relevance, and completeness. 
        The desired description of each key and response format is given by the following:
        Response Format: {format_instructions}
    """

    human_prompt_template = """
        Input Text: {input_text}
        Context: {context}
    """

    system_prompt = system_prompt_template.format(
        format_instructions=format_instructions  
    )

    human_prompt = human_prompt_template.format(
        input_text=state["input_text"],
        context=state["context"]
    )

    chain = llm | critique_context_parser
    parsed_critique = chain.invoke([SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)])
    return {"critique_context": parsed_critique.model_dump()}

def psychological_mapping_node(state: State):
    format_instructions = psych_map_parser.get_format_instructions()

    system_prompt_template = """
        You are an expert in analyzing the psychological developement, based on the STAGES Model, of the user based on the **Input Text** and 
        **Context**. The desired description of each key and response format is given by the following:
        Response Format: {format_instructions}
    """

    human_prompt_template = """
        Input Text: {input_text}
        Context: {context}
    """

    system_prompt = system_prompt_template.format(
        format_instructions=format_instructions  
    )

    human_prompt = human_prompt_template.format(
        input_text=state["input_text"],
        context=state["context"]
    )
    
    chain = llm | psych_map_parser
    parsed_psych_stage = chain.invoke([SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)])
    return {"psych_stage": parsed_psych_stage.model_dump()}

def response_node(state: State):
    format_instructions = response_parser.get_format_instructions()

    system_prompt_template= """
    You are a master of crafting engaging, thought-provoking, and viral social media responses. Your goal is to generate a short, impactful 
    reply that challenges perspectives and encourages engagement. Guidelines for Response Creation are as follows:
    -Concise & Impactful: Keep responses tweet-length or comment-length, making every word count.
    -Tone Adaptability: Choose the most effective tone—witty, humorous, sarcastic, or insightful—based on the psychological development stage of the original poster.
    -Challenge, Don’t Dismiss: Offer a new perspective in a way that intrigues rather than alienates.
    -Clever, Not Antagonistic: If using sarcasm or humor, ensure it remains sharp, engaging, and thought-provoking, not hostile.
    -Encourage Reflection: Subtly nudge the reader to rethink their stance, rather than outright rejecting their viewpoint.
    
    Adapt your response to best fit the **Input Text**, **Context** and **Psych_stage** of the user.
    Return format: {format_instructions}
        """

    human_prompt_template = """
        Input Text: {input_text}
        context: {context}
        Psych Stage: {psych_stage}
    """

    system_prompt = system_prompt_template.format(
        format_instructions=format_instructions  
    )

    human_prompt = human_prompt_template.format(
        input_text=state["input_text"],
        context=state["context"],
        psych_stage=state["psych_stage"]
    )
    
    chain = llm | response_parser
    parsed_response = chain.invoke([SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)])
    return {"response": parsed_response}

def critique_response_node(state: State):
    format_instructions = critique_response_parser.get_format_instructions()

    system_prompt_template = """
        You are an expert in evaluating and critiquing social media responses based on their authenticity, engagement potential, and factual 
        accuracy. Your goal is to analyze a generated response and assess how well it aligns with human-like social media engagement and 
        factual credibility.The desired description of each key and response format is given by the following:
        Response Format: {format_instructions}
    """

    human_prompt_template = """
        Response: {response}
    """

    system_prompt = system_prompt_template.format(
        format_instructions=format_instructions  
    )

    human_prompt = human_prompt_template.format(
        response=state["response"]
    )
    
    chain = llm | critique_response_parser
    parsed_critque_response = chain.invoke([SystemMessage(content=system_prompt), HumanMessage(content=human_prompt)])
    return {"critique_response": parsed_critque_response.model_dump()}