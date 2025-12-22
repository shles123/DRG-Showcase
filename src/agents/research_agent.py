import logging
import time
import json
from datetime import datetime
from typing import Literal, List
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt import ToolNode


llm_tracer = logging.getLogger("llm_tracer")

def create_research_agent(llm, tools, max_tool_calls: int = 1):
    """
    Creates a research graph that can execute tools with a limit on iterations.
    
    Args:
        llm: The LLM to use.
        tools: List of tools available.
        max_tool_calls: Maximum number of tool execution rounds (default 1).
        
    Returns:
        A compiled StateGraph.
    """
    
    class AgentState(MessagesState):
        pass

    llm_with_tools = llm.bind_tools(tools)
    
    def model_node(state: AgentState):
        messages = state["messages"]
        
        start = time.perf_counter()
        response = llm_with_tools.invoke(messages)
        duration = time.perf_counter() - start

        # Token Extraction (Gemini + OpenAI Support)
        usage = getattr(response, "usage_metadata", None)
        if not usage:
             usage = response.response_metadata.get("token_usage", {})
        
        metrics = {
            "input_tokens": usage.get("input_tokens") or usage.get("prompt_tokens", 0),
            "output_tokens": usage.get("output_tokens") or usage.get("completion_tokens", 0),
            "total_tokens": usage.get("total_tokens", 0),
            "cache_read": usage.get("cache_read_input_tokens", 0) # <--- Gemini Cache
        }
        finish_reason = response.response_metadata.get("finish_reason")
        fingerprint = response.response_metadata.get("system_fingerprint")
        
        output_log = response.content
        if not output_log and response.tool_calls:
            t_name = response.tool_calls[0]["name"]
            t_args = str(response.tool_calls[0]["args"])
            output_log = f"[TOOL CALL] {t_name}: {t_args}" 

        llm_tracer.info(json.dumps({
            "timestamp": datetime.now().isoformat(),
            "node": "research_agent_node",
            "model": "gemini-2.5-flash",
            "latency_sec": duration,
            "finish_reason": finish_reason,
            "fingerprint": fingerprint,
            "metrics": metrics,
            "interaction": {
                "input": str(messages[-1].content),
                "output": output_log
            }
        }))

        return {"messages": [response]}

    tool_node = ToolNode(tools)

    def should_continue(state: AgentState) -> Literal["tools", END]:
        messages = state["messages"]
        last_message = messages[-1]
        
        if not last_message.tool_calls:
            return END
        
        if last_message.tool_calls[0]["name"] == "Submit_Final_Report":
            return END
        
        if len(messages) > max_tool_calls * 2: # heuristic: messages include both ai and tool calls
             tool_calls_count = sum(1 for m in messages if hasattr(m, "tool_calls") and m.tool_calls)
             if tool_calls_count >= max_tool_calls:
                 return "finalized"
            
        return "tools"

    def force_final_answer(state: AgentState):
        return {
            "messages": [
                SystemMessage(content="You have reached your research limit. stop searching and provide the best answer you can with the information you have.")
            ]
    }

    # Build graph
    workflow = StateGraph(AgentState)
    workflow.add_node("agent", model_node)
    workflow.add_node("tools", tool_node)
    workflow.add_node("finalized", force_final_answer) 

    workflow.add_edge(START, "agent")
    
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "finalized": "finalized",
            END: END
        }
    )
    
    workflow.add_edge("tools", "agent")

    return workflow.compile()
