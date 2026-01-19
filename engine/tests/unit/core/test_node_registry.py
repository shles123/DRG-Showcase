import pytest
from core.node_registry import get_node_config, get_node_tools, get_output_schema
from schemas.executor import ResearchDiscoverySchema

def test_get_node_config_valid():
    """Test retrieving a valid node configuration."""
    config = get_node_config("crp_researcher")
    assert config.expert_name == "crp_researcher"
    assert config.phase == "crp"
    assert config.output_field == "crp_research_exe"

def test_get_node_config_invalid():
    """Test error on invalid node."""
    with pytest.raises(ValueError):
        get_node_config("non_existent_node")

def test_get_node_tools_research():
    """Test that crp_researcher has tools."""
    tools = get_node_tools("crp_researcher")
    assert "tavily_tool" in tools

def test_get_output_schema():
    """Test schema retrieval."""
    schema = get_output_schema("crp_researcher")
    assert schema == ResearchDiscoverySchema
