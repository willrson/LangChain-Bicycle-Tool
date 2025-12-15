"""Test LangSmith tracing configuration."""

import os
import pytest
from bike_builder.config import BikeBuilderConfig, LangSmithConfig


def test_langsmith_config_defaults():
    """Test LangSmith configuration defaults."""
    config = LangSmithConfig()
    
    assert config.project_name == "bike-builder"
    assert config.endpoint == "https://eu.api.smith.langchain.com"
    assert config.tracing_enabled is True
    assert config.api_key is None
    assert config.session_name is None
    assert config.tags == []
    assert config.metadata == {}


def test_langsmith_config_with_values():
    """Test LangSmith configuration with custom values."""
    config = LangSmithConfig(
        api_key="test_key",
        project_name="custom-project",
        session_name="test-session",
        tags=["tag1", "tag2"],
        metadata={"env": "test"}
    )
    
    assert config.api_key == "test_key"
    assert config.project_name == "custom-project"
    assert config.session_name == "test-session"
    assert config.tags == ["tag1", "tag2"]
    assert config.metadata == {"env": "test"}


def test_langsmith_setup_enabled(monkeypatch):
    """Test LangSmith setup when enabled with API key."""
    config = BikeBuilderConfig()
    config.langsmith.api_key = "test_key"
    config.langsmith.project_name = "test-project"
    config.langsmith.session_name = "test-session"
    config.langsmith.tags = ["test", "bike-builder"]
    
    # Clear any existing environment variables
    for key in ["LANGCHAIN_TRACING_V2", "LANGCHAIN_API_KEY", "LANGCHAIN_PROJECT", 
                "LANGCHAIN_SESSION", "LANGCHAIN_TAGS"]:
        monkeypatch.delenv(key, raising=False)
    
    config.setup_langsmith()
    
    assert os.environ["LANGCHAIN_TRACING_V2"] == "true"
    assert os.environ["LANGCHAIN_API_KEY"] == "test_key"
    assert os.environ["LANGCHAIN_PROJECT"] == "test-project"
    assert os.environ["LANGCHAIN_SESSION"] == "test-session"
    assert os.environ["LANGCHAIN_TAGS"] == "test,bike-builder"


def test_langsmith_setup_disabled(monkeypatch):
    """Test LangSmith setup when disabled or no API key."""
    config = BikeBuilderConfig()
    config.langsmith.api_key = None  # No API key
    
    # Clear any existing environment variables
    monkeypatch.delenv("LANGCHAIN_TRACING_V2", raising=False)
    
    config.setup_langsmith()
    
    assert os.environ["LANGCHAIN_TRACING_V2"] == "false"


def test_langsmith_env_loading():
    """Test loading LangSmith config from environment variables."""
    # Set environment variables
    os.environ["LANGSMITH_API_KEY"] = "env_test_key"
    os.environ["LANGSMITH_PROJECT"] = "env_project"
    os.environ["LANGSMITH_SESSION"] = "env_session"
    os.environ["LANGSMITH_TAGS"] = "env_tag1, env_tag2, env_tag3"
    
    try:
        config = BikeBuilderConfig()
        
        assert config.langsmith.api_key == "env_test_key"
        assert config.langsmith.project_name == "env_project"
        assert config.langsmith.session_name == "env_session"
        assert config.langsmith.tags == ["env_tag1", "env_tag2", "env_tag3"]
        
    finally:
        # Clean up environment variables
        for key in ["LANGSMITH_API_KEY", "LANGSMITH_PROJECT", "LANGSMITH_SESSION", "LANGSMITH_TAGS"]:
            os.environ.pop(key, None)


def test_tracing_validation():
    """Test tracing configuration validation."""
    config = BikeBuilderConfig()
    
    # Test with no LangSmith API key (should not cause validation errors)
    config.langsmith.api_key = None
    config.llm.api_key = "test_llm_key"
    
    errors = config.validate_configuration()
    langsmith_errors = [e for e in errors if "langsmith" in e.lower()]
    assert len(langsmith_errors) == 0  # LangSmith is optional
    
    # Test with LangSmith enabled but no LLM key
    config.langsmith.api_key = "test_langsmith_key"
    config.llm.api_key = None
    
    errors = config.validate_configuration()
    llm_errors = [e for e in errors if "api key" in e.lower()]
    assert len(llm_errors) > 0  # LLM API key is required