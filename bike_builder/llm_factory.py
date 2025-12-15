"""Factory for creating OpenAI LLM instances."""

from langchain_openai import ChatOpenAI
from langchain_core.language_models import BaseLanguageModel

from .config import LLMConfig


def create_llm(config: LLMConfig) -> BaseLanguageModel:
    """Create an OpenAI LLM instance."""
    return ChatOpenAI(
        model=config.model_name,
        temperature=config.temperature,
        max_tokens=config.max_tokens,
        api_key=config.api_key
    )