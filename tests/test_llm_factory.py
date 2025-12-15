"""Test OpenAI LLM factory functionality."""

import pytest
from bike_builder.config import LLMConfig
from bike_builder.llm_factory import create_llm


def test_openai_llm_creation():
    """Test OpenAI LLM creation."""
    config = LLMConfig(
        model_name="gpt-4",
        api_key="test_key"
    )
    
    llm = create_llm(config)
    assert llm is not None
    # Check it's the right type
    assert "ChatOpenAI" in str(type(llm))


def test_openai_llm_with_custom_settings():
    """Test OpenAI LLM creation with custom settings."""
    config = LLMConfig(
        model_name="gpt-3.5-turbo",
        api_key="test_key",
        temperature=0.5,
        max_tokens=1000
    )
    
    llm = create_llm(config)
    assert llm is not None
    assert "ChatOpenAI" in str(type(llm))


def test_llm_config_defaults():
    """Test LLM configuration defaults."""
    config = LLMConfig()
    
    assert config.model_name == "gpt-4o-mini"
    assert config.api_key is None
    assert config.temperature == 0.1
    assert config.max_tokens is None