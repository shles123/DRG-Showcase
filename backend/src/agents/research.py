import logging
import time
from typing import Literal, List, Any

from langchain_core.messages import SystemMessage, BaseMessage
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt import ToolNode
from core.constants import RESEARCH_MAX_TOOL_CALLS
from core.interactions import log_interaction

from core.constants import FLASH_MODEL

llm_tracer = logging.getLogger("llm_tracer")

class ResearchAgent:
    """
    Research Agent that executes tools in a loop until a limit is reached.
    Features robust loop detection and token metric logging.
    """
    
    def __init__(
        self, 
        llm, 
        tools: List[Any], 
        telemetry_service: Any,
        subskill: str = "",
        step_order: int = 0,
        canonical_node: str = "", 
        max_tool_calls: int = RESEARCH_MAX_TOOL_CALLS
    ):
        self.max_tool_calls = max_tool_calls
        self.tools = tools
        self.subskill = subskill
        self.step_order = step_order
        self.canonical_node = canonical_node
        self.telemetry_service = telemetry_service
        self.llm_with_tools = llm.bind_tools(tools)
        self.tool_node = ToolNode(tools)

    def model_node(self, state: MessagesState):
        """The core brain of the agent."""
        messages = state["messages"]
        
        start = time.perf_counter()
        response = self.llm_with_tools.invoke(messages)
        duration = time.perf_counter() - start

        # Metric extraction
        usage = getattr(response, "usage_metadata", None)
        if not usage:
             usage = response.response_metadata.get("token_usage", {})
        
        metrics = {
            "input_tokens": usage.get("input_tokens") or usage.get("prompt_tokens", 0),
            "output_tokens": usage.get("output_tokens") or usage.get("completion_tokens", 0),
            "total_tokens": usage.get("total_tokens", 0),
            "cache_read": usage.get("cache_read_input_tokens", 0)
        }
        
        finish_reason = response.response_metadata.get("finish_reason")
        fingerprint = response.response_metadata.get("system_fingerprint")
        
        output_log = response.content
        if not output_log and response.tool_calls:
            t_name = response.tool_calls[0]["name"]
            t_args = str(response.tool_calls[0]["args"])
            output_log = f"[TOOL CALL] {t_name}: {t_args}" 
            
        self.telemetry_service.capture(
            model_name=FLASH_MODEL,
            duration=duration,
            output_data=output_log,
            messages=messages,
            # additional kwargs
            node="RESEARCH AGENT", 
            canonical_node=self.canonical_node,
            subskill=self.subskill,
            step_order=self.step_order,
            metrics=metrics,
            finish_reason=finish_reason,
            fingerprint=fingerprint,
        )

        return {"messages": [response]}

    def should_continue(self, state: MessagesState) -> Literal["tools", "finalized", END]:
        """
        Decides the next step in the graph based on the last message state.
        
        Logic Flow:
        1. No tools called? -> END (Natural completion)
        2. "Submit_Final_Report" called? -> END (Successful completion)
        3. Tool limit exceeded?
           - If agent ignored "stop" warning? -> END (Hard stop)
           - Else -> "finalized" (Soft stop/Warning)
        4. Else -> "tools" (Continue research)
        """
        messages = state["messages"]
        last_msg = messages[-1]
        
        # 1. Completion Check: If the LLM didn't call any tools, we assume it's done chatting.
        if not getattr(last_msg, "tool_calls", None):
            return END
        
        if any(t["name"] == "Submit_Final_Report" for t in last_msg.tool_calls):
            return END
        
        tool_iterations = sum(
            1 for m in messages 
            if isinstance(m, BaseMessage) and getattr(m, "tool_calls", None)
        )
        
        if tool_iterations > self.max_tool_calls:
            stop_warnings = sum(
                1 for m in messages 
                if isinstance(m, SystemMessage) and "tool limit" in str(m.content)
            )
            
            if stop_warnings >= 1:
                return END
                
            return "finalized"
            
        return "tools"

    def force_final_answer(self, state: MessagesState):
        """Forces a conclusion when limits are hit."""
        return {
            "messages": [
                SystemMessage(content=(
                    "You have reached your tool limit. "
                    "You MUST now immediately call the `Submit_Final_Report` tool with your findings. "
                    "Do NOT output any text, just call the tool."
                ))
            ]
        }

    def compile(self):
        """Builds and returns the compiled LangGraph."""
        workflow = StateGraph(MessagesState)
        
        workflow.add_node("agent", self.model_node)
        workflow.add_node("tools", self.tool_node)
        workflow.add_node("finalized", self.force_final_answer) 
        
        workflow.add_edge(START, "agent")
        
        workflow.add_conditional_edges(
            "agent",
            self.should_continue,
            {
                "tools": "tools",
                "finalized": "finalized",
                END: END
            }
        )
        
        workflow.add_edge("tools", "agent")
        workflow.add_edge("finalized", "agent")

        return workflow.compile()
