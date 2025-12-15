"""Configuration management for the bike builder system."""

import os
from typing import Optional, List
from pydantic import BaseModel
from pydantic_settings import BaseSettings


class LangSmithConfig(BaseModel):
    """Configuration for LangSmith tracing."""
    api_key: Optional[str] = None
    project_name: str = "bike-builder"
    endpoint: str = "https://api.smith.langchain.com"
    tracing_enabled: bool = True


class LLMConfig(BaseModel):
    """Configuration for LLM providers."""
    provider: str = "openai"  # openai, anthropic, google, etc.
    model_name: str = "gpt-4"
    api_key: Optional[str] = None
    temperature: float = 0.1
    max_tokens: Optional[int] = None


class DatabaseConfig(BaseModel):
    """Configuration for database connections."""
    sqlite_path: str = "bike_builder.db"
    create_tables: bool = True


class BikeBuilderConfig(BaseSettings):
    """Main configuration class for the bike builder system."""
    
    # LangSmith configuration
    langsmith: LangSmithConfig = LangSmithConfig()
    
    # LLM configuration
    llm: LLMConfig = LLMConfig()
    
    # Database configuration
    database: DatabaseConfig = DatabaseConfig()
    
    # Application settings
    verbose: bool = False
    debug: bool = False
    
    model_config = {
        "env_prefix": "BIKE_BUILDER_",
        "env_nested_delimiter": "__"
    }
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._load_from_env()
    
    def _load_from_env(self):
        """Load configuration from environment variables."""
        
        # LangSmith configuration
        if langsmith_key := os.getenv("LANGSMITH_API_KEY"):
            self.langsmith.api_key = langsmith_key
        
        if langsmith_project := os.getenv("LANGSMITH_PROJECT"):
            self.langsmith.project_name = langsmith_project
        
        if langsmith_endpoint := os.getenv("LANGSMITH_ENDPOINT"):
            self.langsmith.endpoint = langsmith_endpoint
        
        # LLM configuration
        if openai_key := os.getenv("OPENAI_API_KEY"):
            self.llm.api_key = openai_key
        
        if llm_provider := os.getenv("LLM_PROVIDER"):
            self.llm.provider = llm_provider
        
        if model_name := os.getenv("LLM_MODEL_NAME"):
            self.llm.model_name = model_name
        
        # Application settings
        if verbose := os.getenv("VERBOSE"):
            self.verbose = verbose.lower() in ("true", "1", "yes")
        
        if debug := os.getenv("DEBUG"):
            self.debug = debug.lower() in ("true", "1", "yes")
    
    def setup_langsmith(self):
        """Configure LangSmith tracing."""
        if self.langsmith.tracing_enabled and self.langsmith.api_key:
            os.environ["LANGCHAIN_TRACING_V2"] = "true"
            os.environ["LANGCHAIN_API_KEY"] = self.langsmith.api_key
            os.environ["LANGCHAIN_PROJECT"] = self.langsmith.project_name
            os.environ["LANGCHAIN_ENDPOINT"] = self.langsmith.endpoint
            
            if self.verbose:
                print(f"LangSmith tracing enabled for project: {self.langsmith.project_name}")
        else:
            os.environ["LANGCHAIN_TRACING_V2"] = "false"
            if self.verbose:
                print("LangSmith tracing disabled")
    
    def setup_llm_provider(self):
        """Configure LLM provider API keys."""
        if self.llm.provider == "openai" and self.llm.api_key:
            os.environ["OPENAI_API_KEY"] = self.llm.api_key
        elif self.llm.provider == "anthropic" and self.llm.api_key:
            os.environ["ANTHROPIC_API_KEY"] = self.llm.api_key
        elif self.llm.provider == "google" and self.llm.api_key:
            os.environ["GOOGLE_API_KEY"] = self.llm.api_key
    
    def validate_configuration(self) -> List[str]:
        """Validate the configuration and return any errors."""
        errors = []
        
        if self.langsmith.tracing_enabled and not self.langsmith.api_key:
            errors.append("LangSmith tracing is enabled but no API key provided")
        
        if not self.llm.api_key:
            errors.append(f"No API key provided for LLM provider: {self.llm.provider}")
        
        return errors


# Global configuration instance
config = BikeBuilderConfig()