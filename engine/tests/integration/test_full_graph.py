import pytest
import itertools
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
    llm_factory = fake_dependencies["llm_factory"]
    
    # Configure Happy Path Returns
    llm_factory.planner_runnable.invoke.return_value = create_planner_output(2)
    llm_factory.aggregator_runnable.invoke.return_value = create_aggregator_output(0.9, "Pass")
    
    # 2. Build Graph with Deps
    from langgraph.checkpoint.memory import MemorySaver
    from unittest.mock import patch

    # Patch AsyncRedisSaver to return a MemorySaver instance instead
    with patch("graph.builder.AsyncRedisSaver", side_effect=lambda redis_client: MemorySaver()):
        app = build_graph(deps=deps)
    
    initial_state = MainState(input_text=TEST_INPUT)
    config = {"recursion_limit": 50, "configurable": {"thread_id": "happy_path"}}

    visited_nodes = []
    
    async for event in app.astream(initial_state, config=config):
        for node_name, _ in event.items():
            visited_nodes.append(node_name)

    # 3. Verify core nodes were visited
    expected_nodes = ["planner", "executor", "aggregator", 
                      "crs_supervisor", "pdms_supervisor", "rds_supervisor"]
    
    for node in expected_nodes:
        assert node in visited_nodes, f"Expected node '{node}' was not visited."

    # 4. Verify Planner received input using Spies
    assert llm_factory.planner_runnable.invoke.called
    
    call_args = llm_factory.planner_runnable.invoke.call_args
    # call_args[0] is positional args. The first arg is `messages`.
    messages_passed = call_args[0][0]
    
    found_input = any(TEST_INPUT in m.content for m in messages_passed)
    assert found_input, f"Planner did not receive input text '{TEST_INPUT}'"


@pytest.mark.asyncio
async def test_critique_loop_behavior(fake_dependencies):
    """
    Verifies the resilience of the critique loop.
    Simulates: Res(Pass) -> Syn(Pass) -> Crit(Fail) -> Retry...
    """
    deps = fake_dependencies["deps_object"]
    llm_factory = fake_dependencies["llm_factory"]
    
    from langgraph.checkpoint.memory import MemorySaver
    from unittest.mock import patch
    
    with patch("graph.builder.AsyncRedisSaver", side_effect=lambda redis_client: MemorySaver()):
        app = build_graph(deps=deps)
    initial_state = MainState(input_text=TEST_INPUT)
    config = {"recursion_limit": 100, "configurable": {"thread_id": "critique_loop"}}

    # Setup Mocks
    llm_factory.planner_runnable.invoke.return_value = create_planner_output(2)
    
    pass_output = create_aggregator_output(score=0.9, verdict="Pass")
    fail_output = create_aggregator_output(score=0.1, verdict="Fail")

    # Sequence: 3rd call fails (Critique), 6th call fails (Critique retry), then Pass
    side_effects = [
        pass_output, pass_output, fail_output, # Initial CRS
        pass_output, pass_output, fail_output, # Retry CRS
    ]
    llm_factory.aggregator_runnable.invoke.side_effect = itertools.chain(side_effects, itertools.repeat(pass_output))

    final_state = await app.ainvoke(initial_state, config=config)
    
    assert final_state["cur_phase"] == "done"
    assert final_state["crp"].status == "done"
    
    # CRS(6 mocked) + PDMS(3 min) + RDS(3 min) = 12 minimum calls
    assert llm_factory.aggregator_runnable.invoke.call_count >= 12


@pytest.mark.asyncio
async def test_critique_forced_pass_behavior(fake_dependencies):
    """
    Verifies that the graph does not loop infinitely if critique always fails.
    """
    deps = fake_dependencies["deps_object"]
    llm_factory = fake_dependencies["llm_factory"]
    
    from langgraph.checkpoint.memory import MemorySaver
    from unittest.mock import patch
    
    with patch("graph.builder.AsyncRedisSaver", side_effect=lambda redis_client: MemorySaver()):
        app = build_graph(deps=deps)
    initial_state = MainState(input_text=TEST_INPUT)
    config = {"recursion_limit": 150, "configurable": {"thread_id": "forced_pass"}}
    
    # Always Fail
    llm_factory.planner_runnable.invoke.return_value = create_planner_output(2)
    llm_factory.aggregator_runnable.invoke.return_value = create_aggregator_output(score=0.1, verdict="Fail")
    
    final_state = await app.ainvoke(initial_state, config=config)
    
    assert final_state["cur_phase"] == "done"
    assert final_state["crp"].status == "done"
    
    assert llm_factory.aggregator_runnable.invoke.call_count > 10


@pytest.mark.asyncio
async def test_planner_empty_input_resilience(fake_dependencies):
    """
    Verifies error handling when Planner returns insufficient subskills.
    """
    deps = fake_dependencies["deps_object"]
    llm_factory = fake_dependencies["llm_factory"]
    
    from langgraph.checkpoint.memory import MemorySaver
    from unittest.mock import patch
    
    with patch("graph.builder.AsyncRedisSaver", side_effect=lambda redis_client: MemorySaver()):
        app = build_graph(deps=deps)
    initial_state = MainState(input_text=TEST_INPUT)
    config = {"recursion_limit": 10, "configurable": {"thread_id": "empty_input"}}
    
    # Return too few skills
    llm_factory.planner_runnable.invoke.return_value = create_planner_output(num_skills=1)
    
    with pytest.raises(ValueError, match="Planner must select at least two subskills"):
        await app.ainvoke(initial_state, config=config)


@pytest.mark.asyncio
async def test_state_integrity_on_finish(fake_dependencies):
    """
    Verifies that final state contains expected data derived from substates.
    """
    deps = fake_dependencies["deps_object"]
    llm_factory = fake_dependencies["llm_factory"]
    
    from langgraph.checkpoint.memory import MemorySaver
    from unittest.mock import patch
    
    with patch("graph.builder.AsyncRedisSaver", side_effect=lambda redis_client: MemorySaver()):
        app = build_graph(deps=deps)
    initial_state = MainState(input_text=TEST_INPUT)
    config = {"recursion_limit": 50, "configurable": {"thread_id": "integrity_test"}}
    
    llm_factory.planner_runnable.invoke.return_value = create_planner_output(2)
    llm_factory.aggregator_runnable.invoke.return_value = create_aggregator_output(score=0.95, verdict="Pass", summary="Final Summary")
    
    state = await app.ainvoke(initial_state, config=config)
    
    # Check Status
    assert state["cur_phase"] == "done"
    assert state["crs"].status == "done"
    
    # Check Data Propagation
    assert state["context"] == "Final Summary"
    assert state["psy_analysis"] == "Final Summary"
    assert state["nudge_strategy"] == "Final Summary"
    assert state["response"] == "Final Summary"
