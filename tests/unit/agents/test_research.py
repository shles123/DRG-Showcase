def test_model_node_logic():
    agent = ResearchAgent()
    mock_state = {"messages": [HumanMessage(content="test")]}
    
    # Run ONLY the node logic, no graph overhead
    result = agent.model_node(mock_state, {}) 
    
    assert len(result["messages"]) == 1