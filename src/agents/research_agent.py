from typing import Literal, List
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt import ToolNode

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
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    tool_node = ToolNode(tools)

    def should_continue(state: AgentState) -> Literal["tools", END]:
        messages = state["messages"]
        last_message = messages[-1]
        
        if not last_message.tool_calls:
            return END
        
        tool_messages = [m for m in messages if m.type == 'tool']
        
        if len(tool_messages) >= max_tool_calls:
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
