"""Configuration management for the bike builder system."""

import os
from typing import Optional, List, Dict
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class LangSmithConfig(BaseModel):
    """Configuration for LangSmith tracing."""
    api_key: Optional[str] = None
    project_name: str = "bike-builder"
    endpoint: str = "https://eu.api.smith.langchain.com"
    tracing_enabled: bool = True
    
    # Advanced tracing options
    session_name: Optional[str] = None  # For grouping related traces
    tags: List[str] = []  # Custom tags for filtering traces
    metadata: Dict[str, str] = {}  # Additional metadata for traces


class LLMConfig(BaseModel):
    """Configuration for OpenAI LLM."""
    model_name: str = "gpt-4o-mini"
    api_key: Optional[str] = None
    temperature: float = 0.1
    max_tokens: Optional[int] = None


class DatabaseConfig(BaseModel):
    """Configuration for PostgreSQL database connections."""
    
    # PostgreSQL configuration
    host: Optional[str] = None
    port: int = 5432
    database: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    ssl_mode: str = "prefer"
    
    # Connection pool settings
    min_pool_size: int = 5
    max_pool_size: int = 20
    
    # General settings
    create_tables: bool = True
    
    @property
    def connection_url(self) -> Optional[str]:
        """Generate PostgreSQL connection URL."""
        if not all([self.host, self.database, self.username, self.password]):
            return None
        
        from urllib.parse import quote_plus
        
        return (
            f"postgresql://{quote_plus(self.username)}:{quote_plus(self.password)}"
            f"@{self.host}:{self.port}/{quote_plus(self.database)}"
            f"?sslmode={self.ssl_mode}&sslcert=&sslkey=&sslrootcert="
        )
    
    @property
    def async_connection_url(self) -> Optional[str]:
        """Generate async PostgreSQL connection URL."""
        if not all([self.host, self.database, self.username, self.password]):
            return None
        
        from urllib.parse import quote_plus
        
        return (
            f"postgresql://{quote_plus(self.username)}:{quote_plus(self.password)}"
            f"@{self.host}:{self.port}/{quote_plus(self.database)}"
            f"?sslmode={self.ssl_mode}&sslcert=&sslkey=&sslrootcert="
        )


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
    interactive: bool = False  # Enable interactive clarification questions
    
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
        
        if langsmith_session := os.getenv("LANGSMITH_SESSION"):
            self.langsmith.session_name = langsmith_session
        
        if langsmith_tags := os.getenv("LANGSMITH_TAGS"):
            self.langsmith.tags = [tag.strip() for tag in langsmith_tags.split(",")]
        
        # OpenAI LLM configuration
        if openai_key := os.getenv("OPENAI_API_KEY"):
            self.llm.api_key = openai_key
        
        if model_name := os.getenv("OPENAI_MODEL_NAME"):
            self.llm.model_name = model_name
        
        # Database configuration
        if postgres_host := os.getenv("POSTGRES_HOST"):
            self.database.host = postgres_host
        
        if postgres_port := os.getenv("POSTGRES_PORT"):
            self.database.port = int(postgres_port)
        
        if postgres_db := os.getenv("POSTGRES_DATABASE"):
            self.database.database = postgres_db
        
        if postgres_user := os.getenv("POSTGRES_USERNAME"):
            self.database.username = postgres_user
        
        if postgres_password := os.getenv("POSTGRES_PASSWORD"):
            self.database.password = postgres_password
        
        if postgres_ssl := os.getenv("POSTGRES_SSL_MODE"):
            self.database.ssl_mode = postgres_ssl
        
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
            
            # Set session name if provided
            if self.langsmith.session_name:
                os.environ["LANGCHAIN_SESSION"] = self.langsmith.session_name
            
            # Set tags if provided (comma-separated)
            if self.langsmith.tags:
                os.environ["LANGCHAIN_TAGS"] = ",".join(self.langsmith.tags)
            
            if self.verbose:
                print(f"LangSmith tracing enabled for project: {self.langsmith.project_name}")
                if self.langsmith.session_name:
                    print(f"Session: {self.langsmith.session_name}")
                if self.langsmith.tags:
                    print(f"Tags: {', '.join(self.langsmith.tags)}")
        else:
            os.environ["LANGCHAIN_TRACING_V2"] = "false"
            if self.verbose:
                print("LangSmith tracing disabled")
    
    def setup_llm_provider(self):
        """Configure OpenAI API key."""
        if self.llm.api_key:
            os.environ["OPENAI_API_KEY"] = self.llm.api_key
    
    def validate_configuration(self) -> List[str]:
        """Validate the configuration and return any errors."""
        errors = []
        
        # LangSmith is optional - only warn if explicitly enabled but missing key
        # (tracing_enabled=True by default, but we only require key if user sets one)
        
        if not self.llm.api_key:
            errors.append("OpenAI API key is required")
        
        # Validate database configuration
        if not self.database.host:
            errors.append("PostgreSQL host is required")
        if not self.database.database:
            errors.append("PostgreSQL database name is required")
        if not self.database.username:
            errors.append("PostgreSQL username is required")
        if not self.database.password:
            errors.append("PostgreSQL password is required")
        
        return errors


# Global configuration instance
config = BikeBuilderConfig()