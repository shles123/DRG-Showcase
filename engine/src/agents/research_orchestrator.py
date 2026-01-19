"""
ResearchOrchestrator: Two-step LLM flow with parallel Tavily research.

Flow:
1. LLM₁ generates 2-3 search queries from input
2. TavilyService runs parallel search + extract
3. LLM₂ synthesizes results into structured output
"""
import time
from typing import Type, List, Any

from pydantic import BaseModel
from langchain_core.messages import SystemMessage, HumanMessage
from langfuse import propagate_attributes, get_client as get_langfuse_client

from tools.tavily_service import TavilyService, format_research_context
from llms.llm_manager import LLMManager
from core.constants import RESEARCH_NUM_QUERIES
from schemas import SearchQueries
from utils.logger import get_logger

logger = get_logger(__name__)


QUERY_GENERATION_PROMPT = """You are a research query specialist. Your task is to generate focused, effective search queries.

Given the context and task below, generate {num_queries} distinct search queries that will help gather comprehensive information.
{skill_guidance}
**Query Guidelines:**
- Be specific and targeted (not broad/vague)
- Include key entities, names, or events mentioned
- Cover different angles of the topic
- Optimize for finding factual, verifiable information

Generate exactly {num_queries} queries."""


SYNTHESIS_PROMPT = """You are synthesizing research findings into a structured response for the subskill: "{subskill}".

**Research Context:**
{research_context}

**Original Task:**
{original_task}

Analyze the research above and provide your response according to the required schema.
- Ensure the 'skill_name' field is exactly set to "{subskill}".
- Synthesize the findings into a coherent summary.
- Cite specific sources where relevant."""


class ResearchOrchestrator:
    """
    Orchestrates the two-step LLM + parallel Tavily research flow.
    
    Usage:
        orchestrator = ResearchOrchestrator(telemetry_service)
        result = await orchestrator.execute(messages, output_schema)
    """
    
    def __init__(
        self,
        telemetry_service: Any,
        num_queries: int = RESEARCH_NUM_QUERIES
    ):
        self.telemetry = telemetry_service
        self.num_queries = num_queries
        self.tavily = TavilyService()
        self.llm_manager = LLMManager()
    
    async def execute(
        self,
        messages: List[Any],
        output_schema: Type[BaseModel],
        cur_expert: str = "",
        step_order: int = 0,
        subskill: str = "",
        skill_prompt: str = ""
    ) -> BaseModel:
        """
        Execute full research flow: query generation → parallel search → synthesis.
        
        Args:
            messages: Input messages (system + human)
            output_schema: Pydantic schema for final output
            cur_expert: Current expert name for telemetry
            step_order: Step order for telemetry
            subskill: Subskill name for telemetry
            
        Returns:
            Parsed output conforming to output_schema
        """
        total_start = time.perf_counter()

        # Extract task context from messages
        task_context = self._extract_task_context(messages)

        # Wrap entire research flow in Langfuse span for proper nesting
        langfuse = get_langfuse_client()
        with langfuse.start_as_current_observation(
            as_type="span",
            name=f"research:{subskill}",
            metadata={
                "expert": cur_expert,
                "step_order": step_order,
                "subskill": subskill,
            }
        ):
            with propagate_attributes(
                tags=["research-orchestrator", subskill],
                metadata={"expert": cur_expert, "subskill": subskill}
            ):
                # Step 1: Generate search queries
                logger.info(f"Research [{subskill}]: Generating queries...")
                query_start = time.perf_counter()

                # Build skill-specific guidance for query generation
                skill_guidance = ""
                if skill_prompt:
                    skill_guidance = f"\n**Skill-Specific Focus:**\n{skill_prompt}\n"

                query_messages = [
                    SystemMessage(content=QUERY_GENERATION_PROMPT.format(
                        num_queries=self.num_queries,
                        skill_guidance=skill_guidance
                    )),
                    HumanMessage(content=task_context)
                ]

                queries_response, query_meta = await self.llm_manager.generate_with_schema_async(
                    messages=query_messages,
                    pydantic_class=SearchQueries
                )

                queries = queries_response.queries
                query_duration = time.perf_counter() - query_start

                # Telemetry for query generation
                self.telemetry.capture(
                    model_name=self.llm_manager.get_default_model(),
                    duration=query_duration,
                    output_data={"queries": queries, "reasoning": queries_response.reasoning},
                    messages=query_messages,
                    node="RESEARCH_ORCHESTRATOR",
                    cur_expert=cur_expert,
                    step_order=step_order,
                    subskill=subskill,
                    metrics=query_meta.get("usage_metadata", {}),
                    path="query_generation"
                )

                # Step 2: Parallel Tavily research (wrap in span for visibility)
                with langfuse.start_as_current_observation(
                    as_type="span",
                    name="tavily:parallel_research",
                    metadata={"num_queries": len(queries), "queries": queries}
                ):
                    tavily_start = time.perf_counter()
                    research_results = await self.tavily.parallel_research(queries)
                    tavily_duration = time.perf_counter() - tavily_start

                # Format research context
                research_context = format_research_context(research_results)

                # Step 3: Synthesize into output schema
                logger.info(f"Research [{subskill}]: Synthesizing {len(research_results.all_snippets)} results...")
                synth_start = time.perf_counter()

                synthesis_content = SYNTHESIS_PROMPT.format(
                    subskill=subskill,
                    research_context=research_context,
                    original_task=task_context
                )

                synth_messages = [
                    SystemMessage(content="You are a research synthesis expert."),
                    HumanMessage(content=synthesis_content)
                ]

                result, synth_meta = await self.llm_manager.generate_with_schema_async(
                    messages=synth_messages,
                    pydantic_class=output_schema
                )

                synth_duration = time.perf_counter() - synth_start
                total_duration = time.perf_counter() - total_start

                # Single summary log for the complete research flow
                logger.info(
                    f"Research [{subskill}] complete: {len(queries)} queries, "
                    f"{len(research_results.extracted_contents)} extracts | {total_duration:.2f}s"
                )

                # Telemetry for synthesis
                self.telemetry.capture(
                    model_name=self.llm_manager.get_default_model(),
                    duration=synth_duration,
                    output_data=result.model_dump() if hasattr(result, 'model_dump') else str(result),
                    messages=synth_messages,
                    node="RESEARCH_ORCHESTRATOR",
                    cur_expert=cur_expert,
                    step_order=step_order,
                    subskill=subskill,
                    metrics=synth_meta.get("usage_metadata", {}),
                    path="synthesis",
                    research_stats={
                        "num_queries": len(queries),
                        "num_snippets": len(research_results.all_snippets),
                        "num_extracts": len(research_results.extracted_contents),
                        "tavily_duration": tavily_duration,
                        "total_duration": total_duration
                    }
                )

        return result
    
    def _extract_task_context(self, messages: List[Any]) -> str:
        """Extract Layer 2 Static Project Context (input text, context, psy analysis)."""
        # Look for the Layer 2 SystemMessage containing project reference material
        for msg in messages:
            if isinstance(msg, SystemMessage) and "### PROJECT REFERENCE MATERIAL" in msg.content:
                return msg.content
        
        # Fallback to HumanMessage if Layer 2 not found
        for msg in messages:
            if isinstance(msg, HumanMessage):
                return msg.content
        return ""
    

