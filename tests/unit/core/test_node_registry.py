
import pytest
from core.node_registry import get_node_config, get_node_tools, get_output_schema
from schemas.structures import ResearchSchema

def test_get_node_config_valid():
    """Test retrieving a valid node configuration."""
    config = get_node_config("ctx_research")
    assert config.canonical_name == "ctx_research"
    assert config.stage == "crs"
    assert config.output_field == "ctx_research"

def test_get_node_config_invalid():
    """Test error on invalid node."""
    with pytest.raises(ValueError):
        get_node_config("non_existent_node")

def test_get_node_tools_research():
    """Test that ctx_research has tools."""
    tools = get_node_tools("ctx_research")
    assert "tavily_tool" in tools

def test_get_output_schema():
    """Test schema retrieval."""
    schema = get_output_schema("ctx_research")
    assert schema == ResearchSchema
