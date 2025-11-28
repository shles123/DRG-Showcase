from typing import List, Dict, Any
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.tools import BaseTool
from utils.logging_utils import get_logger


logger = get_logger(__name__)

class ResearchChain:
    """Handles research skills with tool calling"""
    
    def __init__(self, llm, tools: List[BaseTool], max_iterations: int = 2):
        self.llm = llm
        self.tools = {tool.name: tool for tool in tools}
        self.max_iterations = max_iterations
    
    def execute(self, prompt: str, output_parser) -> Any:
        """Execute research with tools and return parsed output"""
        messages = [HumanMessage(content=prompt)]
        
        for iteration in range(self.max_iterations):
            logger.info("Research iteration", extra={"iteration": iteration + 1})
            
            llm_with_tools = self.llm.bind_tools(list(self.tools.values()))
            response = llm_with_tools.invoke(messages)
            messages.append(response)
            
            if response.tool_calls:
                logger.info(
                    "Executing tool calls",
                    extra={"num_tool_calls": len(response.tool_calls)},
                )
                for tool_call in response.tool_calls:
                    result = self._execute_tool(tool_call)
                    tool_message = ToolMessage(
                        content=str(result),
                        tool_call_id=tool_call['id']
                    )
                    messages.append(tool_message)
                continue
            else:
                return output_parser.parse(response.content)
        
        structured_llm = self.llm.with_structured_output(output_parser.pydantic_object)
        return structured_llm.invoke(messages)
    
    def _execute_tool(self, tool_call: Dict) -> str:
        """Execute a single tool call"""
        tool_name = tool_call['name']
        tool_args = tool_call['args']
        
        logger.debug("Invoking tool", extra={"tool_name": tool_name, "tool_args": tool_args})

        if tool_name in self.tools:
            result = self.tools[tool_name].invoke(tool_args)
            logger.debug("Tool result", extra={"tool_name": tool_name})
            return str(result)
        else:
            return f"Error: Tool {tool_name} not found"
