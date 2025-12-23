import logging
import sys
import asyncio
from typing import Any
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.tools import tool

# Setup logging to stdout
logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)s | %(name)s | %(message)s')
logger = logging.getLogger("diagnostic")

# Add src to path
sys.path.append("src")

try:
    from agents.research import ResearchAgent
    from graph.state import MainState
except ImportError as e:
    logger.error(f"Import failed: {e}. Make sure you are running from the project root.")
    sys.exit(1)

# Mock LLM
class MockLLM:
    def __init__(self, responses):
        self.responses = responses
        self.call_count = 0
    
    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        logger.info(f"MockLLM invoked with {len(messages)} messages")
        if self.call_count < len(self.responses):
            response = self.responses[self.call_count]
            self.call_count += 1
            return response
        return AIMessage(content="Debugging fallback response")

# Mock Tool
@tool
def mock_search(query: str) -> str:
    """Mock search tool"""
    return f"Search results for: {query}"

@tool
def submit_report(summary: str) -> str:
    """Mock submission tool"""
    return "Report Submitted"

async def run_diagnostic():
    logger.info("Starting ResearchAgent Diagnostic...")

    # Scenario 1: Infinite Loop / Limit Check
    logger.info("\n--- TEST 1: Max Recursion / Tool Limit Check ---")
    
    # Mock LLM that keeps calling search forever (tool_calls loop)
    # We want to see if the agent correctly hits "finalized" state
    bad_llm = MockLLM([
        AIMessage(content="", tool_calls=[{"name": "mock_search", "args": {"query": "test"}, "id": "call_1"}]),
        AIMessage(content="", tool_calls=[{"name": "mock_search", "args": {"query": "test"}, "id": "call_2"}]),
        AIMessage(content="", tool_calls=[{"name": "mock_search", "args": {"query": "test"}, "id": "call_3"}]), 
        AIMessage(content="", tool_calls=[{"name": "mock_search", "args": {"query": "test"}, "id": "call_4"}]),
    ])
    # Mock metadata for usage tracking to avoid AttributeError
    for resp in bad_llm.responses:
        resp.usage_metadata = {"input_tokens": 10, "output_tokens": 10, "total_tokens": 20}
        resp.response_metadata = {"finish_reason": "tool_calls"}

    agent_builder = ResearchAgent(bad_llm, [mock_search, submit_report], max_tool_calls=2)
    graph = agent_builder.compile()

    initial_state = {
        "messages": [HumanMessage(content="Find information about X")]
    }

    try:
        final_state = await graph.ainvoke(initial_state)
        messages = final_state["messages"]
        last_msg = messages[-1]
        
        logger.info(f"Graph finished with {len(messages)} messages.")
        logger.info(f"Last message type: {type(last_msg)}")
        logger.info(f"Last message content: {last_msg.content}")

        # Check if we hit the limit
        # We expect a SystemMessage forcing a final answer somewhere in the history
        has_warning = any("reached your tool limit" in str(m.content) for m in messages if isinstance(m, SystemMessage))
        
        if has_warning:
             logger.info("PASS: Agent correctly hit the recursion limit and forced a final answer.")
        else:
             logger.warning("FAIL: Agent did not produce the expected limit message.")

    except Exception as e:
        logger.error(f"CRITICAL ERROR during Test 1: {e}", exc_info=True)


    # Scenario 2: Tool Schema / Serialization Verification
    logger.info("\n--- TEST 2: Successful Submission Flow ---")
    
    # Mock LLM that searches once then submits
    good_llm = MockLLM([
        AIMessage(content="", tool_calls=[{"name": "mock_search", "args": {"query": "success"}, "id": "call_1"}]),
        AIMessage(content="", tool_calls=[{"name": "submit_report", "args": {"summary": "Done"}, "id": "call_2"}])
    ])
    for resp in good_llm.responses:
        resp.usage_metadata = {"input_tokens": 10, "output_tokens": 10, "total_tokens": 20}
        resp.response_metadata = {"finish_reason": "tool_calls"}

    agent_builder_2 = ResearchAgent(good_llm, [mock_search, submit_report], max_tool_calls=5)
    graph_2 = agent_builder_2.compile()
    
    try:
        final_state = await graph_2.ainvoke(initial_state)
        logger.info("PASS: Agent completed successful flow without error.")
    except Exception as e:
        logger.error(f"FAIL: Error during happy path: {e}", exc_info=True)

if __name__ == "__main__":
    asyncio.run(run_diagnostic())
