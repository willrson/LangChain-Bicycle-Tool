"""Main entry point for the bike builder application."""

import asyncio
import sys
from typing import Optional
from langchain_openai import ChatOpenAI

from .config import BikeBuilderConfig, config
from .agents.base import BikeBuilderAgent
from .database.base import ComponentRepository
from .tools.base import ToolRegistry


async def initialize_system(config: BikeBuilderConfig) -> tuple[BikeBuilderAgent, ComponentRepository, ToolRegistry]:
    """Initialize the bike builder system components."""
    
    # Validate configuration
    errors = config.validate_configuration()
    if errors:
        print("Configuration errors:")
        for error in errors:
            print(f"  - {error}")
        print("\nPlease check your environment variables and try again.")
        sys.exit(1)
    
    # Setup tracing and API keys
    config.setup_langsmith()
    config.setup_llm_provider()
    
    # Initialize LLM
    llm = ChatOpenAI(
        model=config.llm.model_name,
        temperature=config.llm.temperature,
        max_tokens=config.llm.max_tokens
    )
    
    # Initialize components
    agent = BikeBuilderAgent(llm=llm, config=config)
    repository = ComponentRepository(config.database)
    tool_registry = ToolRegistry()
    
    # Initialize database
    await repository.initialize()
    
    if config.verbose:
        print("Bike Builder system initialized successfully")
        print(f"LLM Provider: {config.llm.provider}")
        print(f"Model: {config.llm.model_name}")
        print(f"Database: {config.database.sqlite_path}")
    
    return agent, repository, tool_registry


async def main():
    """Main application entry point."""
    
    print("Bike Specification Builder")
    print("=" * 50)
    
    try:
        # Initialize system
        agent, repository, tool_registry = await initialize_system(config)
        
        # Example usage (to be expanded in later tasks)
        user_input = "I need a bike for climbing steep hills. I weigh 70kg and my budget is $3000."
        
        print(f"\nProcessing request: {user_input}")
        
        result = await agent.generate_specification(user_input)
        
        print("\nResult:")
        print(f"Specification: {result['specification']}")
        print(f"Validation Score: {result['validation_score']}")
        
        if result['errors']:
            print(f"Errors: {result['errors']}")
        
        if result['warnings']:
            print(f"Warnings: {result['warnings']}")
    
    except KeyboardInterrupt:
        print("\nShutting down...")
    except Exception as e:
        print(f"Error: {e}")
        if config.debug:
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())