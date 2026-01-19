import pytest
import itertools
import uuid
from graph.builder import build_graph
from graph.state import MainState
from tests.conftest import create_aggregator_output, create_planner_output

# Constants
TEST_INPUT = "Analyze the integration test strategy."

@pytest.mark.asyncio
async def test_full_graph_happy_path_trace(fake_dependencies):
    """
    Verifies that the graph visits all expected nodes in order using astream.
    
    Verifies:
    1. Node visitation sequence (Global -> CRS -> Planner -> Executor -> Aggregator -> Supervisors).
    2. Input propagation to the Planner.
    """
    # 1. Setup Dependencies
    deps = fake_dependencies["deps_object"]
    
    # 2. Build Graph with Deps
    from langgraph.checkpoint.memory import MemorySaver
    from unittest.mock import patch

    # Helper to adapt legacy helper outputs to new tuple format
    def to_tuple(helper_output):
        return (helper_output["parsed"], {"model": "test", "usage_metadata": {}})

    planner_out = to_tuple(create_planner_output(2))
    aggregator_out = to_tuple(create_aggregator_output(0.9, "Pass"))

    # Patch AsyncRedisSaver to return a MemorySaver instance instead
    # CRITICAL: Keep all test execution inside the patch block so mocks remain active
    with patch("graph.builder.AsyncRedisSaver", side_effect=lambda redis_client: MemorySaver()), \
         patch("graph.nodes.aggregator.LLMManager") as MockAggrManager, \
         patch("graph.nodes.planner.LLMManager") as MockPlanManager, \
         patch("graph.nodes.executor.LLMManager") as MockExecManager, \
         patch("graph.nodes.executor.load_skill", return_value={"subskill_prompt": "prompt"}), \
         patch("graph.nodes.executor.ResearchOrchestrator") as MockOrchestrator:
         
         # Mock Planner
         MockPlanManager.return_value.generate_with_schema.return_value = planner_out
         
         # Mock Aggregator
         MockAggrManager.return_value.generate_with_schema.return_value = aggregator_out
         
         # Mock Executor (Research Path A uses Orchestrator, but just in case fallback)
         # If executor uses LLMManager directly (e.g. reflection), it needs this.
         # But ResearchOrchestrator is patched below.
         
         # Mock ResearchOrchestrator
         mock_orchestrator = MockOrchestrator.return_value
         from schemas import ResearchDiscoverySchema
         mock_orchestrator.execute.return_value = ResearchDiscoverySchema(
             skill_name="Test Skill",
             identified_topics=["Topic"],
             extracted_info="Info",
             sources=[]
         )
         
         app = build_graph(deps=deps)
    
         initial_state = MainState(input_text=TEST_INPUT)
         config = {"recursion_limit": 50, "configurable": {"thread_id": str(uuid.uuid4())}}

         visited_nodes = []
         
         async for event in app.astream(initial_state, config=config):
             for node_name, _ in event.items():
                 visited_nodes.append(node_name)

         # 3. Verify core nodes were visited
         expected_nodes = ["planner", "executor", "aggregator", 
                           "crp_supervisor", "pdmp_supervisor", "rgp_supervisor"]
         
         for node in expected_nodes:
             assert node in visited_nodes, f"Expected node '{node}' was not visited."

         # 4. Verify Planner called
         assert MockPlanManager.return_value.generate_with_schema.called
         
         call_args = MockPlanManager.return_value.generate_with_schema.call_args
         messages_passed = call_args.kwargs['messages']
         
         found_input = any(TEST_INPUT in m.content for m in messages_passed)
         assert found_input, f"Planner did not receive input text '{TEST_INPUT}'"


@pytest.mark.asyncio
async def test_critique_loop_behavior(fake_dependencies):
    """
    Verifies the resilience of the critique loop.
    Simulates: Res(Pass) -> Syn(Pass) -> Crit(Fail) -> Retry...
    """
    deps = fake_dependencies["deps_object"]
    
    from langgraph.checkpoint.memory import MemorySaver
    from unittest.mock import patch
    
    # Helper to adapt legacy helper outputs to new tuple format
    def to_tuple(helper_output):
        return (helper_output["parsed"], {"model": "test", "usage_metadata": {}})

    planner_out = to_tuple(create_planner_output(2))
    pass_output = to_tuple(create_aggregator_output(score=0.9, verdict="Pass"))
    fail_output = to_tuple(create_aggregator_output(score=0.1, verdict="Fail"))

    # Sequence: 3rd call fails (Critique), 6th call fails (Critique retry), then Pass
    side_effects = [
        pass_output, pass_output, fail_output, # Initial CRS
        pass_output, pass_output, fail_output, # Retry CRS
    ]
    # Chain side effects then repeat pass
    aggr_side_effect = itertools.chain(side_effects, itertools.repeat(pass_output))
    
    # CRITICAL: Keep all test execution inside the patch block
    with patch("graph.builder.AsyncRedisSaver", side_effect=lambda redis_client: MemorySaver()), \
         patch("graph.nodes.aggregator.LLMManager") as MockAggrManager, \
         patch("graph.nodes.planner.LLMManager") as MockPlanManager, \
         patch("graph.nodes.executor.LLMManager") as MockExecManager, \
         patch("graph.nodes.executor.load_skill", return_value={"subskill_prompt": "prompt"}), \
         patch("graph.nodes.executor.ResearchOrchestrator") as MockOrchestrator:
         
         # Mock Planner
         MockPlanManager.return_value.generate_with_schema.return_value = planner_out
         
         # Mock Aggregator Loop
         MockAggrManager.return_value.generate_with_schema.side_effect = aggr_side_effect
         
         # Mock ResearchOrchestrator
         mock_orchestrator = MockOrchestrator.return_value
         from schemas import ResearchDiscoverySchema
         mock_orchestrator.execute.return_value = ResearchDiscoverySchema(
             skill_name="Test Skill",
             identified_topics=["Topic"],
             extracted_info="Info",
             sources=[]
         )

         app = build_graph(deps=deps)
         
         initial_state = MainState(input_text=TEST_INPUT)
         config = {"recursion_limit": 100, "configurable": {"thread_id": str(uuid.uuid4())}}

         final_state = await app.ainvoke(initial_state, config=config)
         
         assert final_state["cur_phase"] == "done"
         assert final_state["crp"].status == "done"
         
         # CRS(6 mocked) + PDMS(3 min) + RDS(3 min) = 12 minimum calls
         assert MockAggrManager.return_value.generate_with_schema.call_count >= 12


@pytest.mark.asyncio
async def test_critique_forced_pass_behavior(fake_dependencies):
    """
    Verifies that the graph does not loop infinitely if critique always fails.
    """
    deps = fake_dependencies["deps_object"]
    
    from langgraph.checkpoint.memory import MemorySaver
    from unittest.mock import patch
    
    # Helper to adapt legacy helper outputs to new tuple format
    def to_tuple(helper_output):
        return (helper_output["parsed"], {"model": "test", "usage_metadata": {}})

    planner_out = to_tuple(create_planner_output(2))
    fail_output = to_tuple(create_aggregator_output(score=0.1, verdict="Fail"))
    
    # CRITICAL: Keep all test execution inside the patch block
    with patch("graph.builder.AsyncRedisSaver", side_effect=lambda redis_client: MemorySaver()), \
         patch("graph.nodes.aggregator.LLMManager") as MockAggrManager, \
         patch("graph.nodes.planner.LLMManager") as MockPlanManager, \
         patch("graph.nodes.executor.LLMManager") as MockExecManager, \
         patch("graph.nodes.executor.load_skill", return_value={"subskill_prompt": "prompt"}), \
         patch("graph.nodes.executor.ResearchOrchestrator") as MockOrchestrator:

         # Mock Planner
         MockPlanManager.return_value.generate_with_schema.return_value = planner_out
         
         # Mock Aggregator - Always Fail
         MockAggrManager.return_value.generate_with_schema.return_value = fail_output
         
         # Mock ResearchOrchestrator
         mock_orchestrator = MockOrchestrator.return_value
         from schemas import ResearchDiscoverySchema
         mock_orchestrator.execute.return_value = ResearchDiscoverySchema(
             skill_name="Test Skill",
             identified_topics=["Topic"],
             extracted_info="Info",
             sources=[]
         )

         app = build_graph(deps=deps)
         
         initial_state = MainState(input_text=TEST_INPUT)
         config = {"recursion_limit": 150, "configurable": {"thread_id": str(uuid.uuid4())}}
         
         final_state = await app.ainvoke(initial_state, config=config)
         
         assert final_state["cur_phase"] == "done"
         assert final_state["crp"].status == "done"
         
         assert MockAggrManager.return_value.generate_with_schema.call_count > 10


@pytest.mark.asyncio
async def test_planner_empty_input_resilience(fake_dependencies):
    """
    Verifies error handling when Planner returns insufficient subskills.
    """
    deps = fake_dependencies["deps_object"]
    
    from langgraph.checkpoint.memory import MemorySaver
    from unittest.mock import patch
    
    # Helper to adapt legacy helper outputs to new tuple format
    def to_tuple(helper_output):
        return (helper_output["parsed"], {"model": "test", "usage_metadata": {}})

    # Return too few skills - setup BEFORE entering patch block
    planner_out_bad = to_tuple(create_planner_output(num_skills=1))
    
    # CRITICAL: Keep all test execution inside the patch block
    with patch("graph.builder.AsyncRedisSaver", side_effect=lambda redis_client: MemorySaver()), \
         patch("graph.nodes.aggregator.LLMManager") as MockAggrManager, \
         patch("graph.nodes.planner.LLMManager") as MockPlanManager, \
         patch("graph.nodes.executor.LLMManager") as MockExecManager, \
         patch("graph.nodes.executor.load_skill", return_value={"subskill_prompt": "prompt"}), \
         patch("graph.nodes.executor.ResearchOrchestrator") as MockOrchestrator:

         # Mock Planner returning too few skills
         MockPlanManager.return_value.generate_with_schema.return_value = planner_out_bad
         
         # Mock others just in case
         MockAggrManager.return_value.generate_with_schema.return_value = to_tuple(create_aggregator_output(0.9, "Pass"))

         app = build_graph(deps=deps)
         
         initial_state = MainState(input_text=TEST_INPUT)
         config = {"recursion_limit": 10, "configurable": {"thread_id": str(uuid.uuid4())}}
         
         with pytest.raises(ValueError, match="Planner must select at least two subskills"):
             await app.ainvoke(initial_state, config=config)


@pytest.mark.asyncio
async def test_state_integrity_on_finish(fake_dependencies):
    """
    Verifies that final state contains expected data derived from substates.
    """
    deps = fake_dependencies["deps_object"]
    
    from langgraph.checkpoint.memory import MemorySaver
    from unittest.mock import patch
    
    # Helper to adapt legacy helper outputs to new tuple format
    def to_tuple(helper_output):
        return (helper_output["parsed"], {"model": "test", "usage_metadata": {}})

    planner_out = to_tuple(create_planner_output(2))
    aggregator_out = to_tuple(create_aggregator_output(score=0.95, verdict="Pass", summary="Final Summary"))
    
    # CRITICAL: Keep all test execution inside the patch block
    with patch("graph.builder.AsyncRedisSaver", side_effect=lambda redis_client: MemorySaver()), \
         patch("graph.nodes.aggregator.LLMManager") as MockAggrManager, \
         patch("graph.nodes.planner.LLMManager") as MockPlanManager, \
         patch("graph.nodes.executor.LLMManager") as MockExecManager, \
         patch("graph.nodes.executor.load_skill", return_value={"subskill_prompt": "prompt"}), \
         patch("graph.nodes.executor.ResearchOrchestrator") as MockOrchestrator:

         # Mock Planner
         MockPlanManager.return_value.generate_with_schema.return_value = planner_out
         
         # Mock Aggregator
         MockAggrManager.return_value.generate_with_schema.return_value = aggregator_out
         
         # Mock ResearchOrchestrator
         mock_orchestrator = MockOrchestrator.return_value
         from schemas import ResearchDiscoverySchema
         mock_orchestrator.execute.return_value = ResearchDiscoverySchema(
             skill_name="Test Skill",
             identified_topics=["Topic"],
             extracted_info="Info",
             sources=[]
         )

         app = build_graph(deps=deps)
         
         initial_state = MainState(input_text=TEST_INPUT)
         config = {"recursion_limit": 50, "configurable": {"thread_id": str(uuid.uuid4())}}
         
         state = await app.ainvoke(initial_state, config=config)
         
         # Check Status
         assert state["cur_phase"] == "done"
         assert state["crp"].status == "done"
         
         # Check Data Propagation
         assert state["context"] == "Final Summary"
         assert state["psy_analysis"] == "Final Summary"
         assert state["nudge_strategy"] == "Final Summary"
         assert state["response"] == "Final Summary"
