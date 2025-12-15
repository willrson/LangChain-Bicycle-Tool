"""Test basic setup and configuration."""

import pytest
from bike_builder.config import BikeBuilderConfig, LangSmithConfig, LLMConfig
from bike_builder.tools.base import ToolRegistry, BaseTool
from bike_builder.agents.state import StateManager, BikeBuilderState, RiderCategory


def test_config_initialization():
    """Test that configuration initializes correctly."""
    config = BikeBuilderConfig()
    
    assert config.langsmith.project_name == "bike-builder"
    assert config.llm.provider == "openai"
    assert config.llm.model_name == "gpt-4"
    assert config.database.sqlite_path == "bike_builder.db"


def test_tool_registry():
    """Test tool registry functionality."""
    registry = ToolRegistry()
    
    # Test empty registry
    assert len(registry.list_tools()) == 0
    assert registry.get_tool("nonexistent") is None
    
    # Test tool registration would require a concrete tool implementation
    # This will be tested in later tasks when we implement actual tools


def test_state_initialization():
    """Test state manager functionality."""
    user_input = "I need a bike for climbing"
    state = StateManager.initialize_state(user_input)
    
    assert state["user_input"] == user_input
    assert state["rider_weight"] is None
    assert state["errors"] == []
    assert state["warnings"] == []
    assert state["current_step"] == "initialize"
    assert state["completed_steps"] == []


def test_state_error_handling():
    """Test state error and warning management."""
    state = StateManager.initialize_state("test input")
    
    # Test adding errors
    state = StateManager.add_error(state, "Test error")
    assert "Test error" in state["errors"]
    assert StateManager.has_errors(state)
    
    # Test adding warnings
    state = StateManager.add_warning(state, "Test warning")
    assert "Test warning" in state["warnings"]


def test_state_step_management():
    """Test state step tracking."""
    state = StateManager.initialize_state("test input")
    
    # Test step updates
    state = StateManager.update_step(state, "parse_requirements")
    assert state["current_step"] == "parse_requirements"
    assert "initialize" in state["completed_steps"]
    
    # Test step completion checking
    assert StateManager.is_step_completed(state, "initialize")
    assert not StateManager.is_step_completed(state, "parse_requirements")


def test_required_parameters():
    """Test required parameter detection."""
    state = StateManager.initialize_state("test input")
    
    missing = StateManager.get_required_parameters(state)
    assert "rider_weight" in missing
    assert "peak_gradient" in missing
    assert "target_speeds" in missing
    
    # Add some parameters
    state["rider_weight"] = 70.0
    state["target_speeds"] = [20, 25, 30]
    
    missing = StateManager.get_required_parameters(state)
    assert "rider_weight" not in missing
    assert "target_speeds" not in missing
    assert "peak_gradient" in missing


def test_rider_category_enum():
    """Test rider category enumeration."""
    assert RiderCategory.SPRINTER == "sprinter"
    assert RiderCategory.CLIMBER == "climber"
    assert RiderCategory.TIME_TRIALLIST == "time_triallist"
    
    # Test all categories are defined
    categories = [cat.value for cat in RiderCategory]
    expected = ["sprinter", "pursuiter", "time_triallist", "climber", "rouleur"]
    assert set(categories) == set(expected)