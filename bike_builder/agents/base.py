"""Base agent interface for the bike builder system."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from langchain_core.language_models import BaseLanguageModel
from langchain_core.callbacks import BaseCallbackHandler

from ..config import BikeBuilderConfig
from .state import BikeBuilderState


class BaseAgent(ABC):
    """Base class for bike builder agents."""
    
    def __init__(
        self,
        llm: BaseLanguageModel,
        config: BikeBuilderConfig,
        callbacks: Optional[list[BaseCallbackHandler]] = None
    ):
        self.llm = llm
        self.config = config
        self.callbacks = callbacks or []
    
    @abstractmethod
    async def process(self, state: BikeBuilderState) -> BikeBuilderState:
        """Process the current state and return updated state."""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the agent name."""
        pass
    
    def log(self, message: str, level: str = "info") -> None:
        """Log a message if verbose mode is enabled."""
        if self.config.verbose:
            print(f"[{self.name}] {level.upper()}: {message}")


class BikeBuilderAgent(BaseAgent):
    """Main orchestrator agent for bike specification generation."""
    
    @property
    def name(self) -> str:
        return "BikeBuilderAgent"
    
    async def process(self, state: BikeBuilderState) -> BikeBuilderState:
        """Main processing logic - to be implemented in later tasks."""
        self.log("Processing bike specification request")
        # Implementation will be added in subsequent tasks
        return state
    
    async def generate_specification(self, user_input: str) -> Dict[str, Any]:
        """Generate a complete bike specification from user input."""
        from .state import StateManager
        
        # Initialize state
        state = StateManager.initialize_state(user_input)
        
        # Process through state machine (to be implemented)
        final_state = await self.process(state)
        
        return {
            "specification": final_state.get("final_specification"),
            "validation_score": final_state.get("validation_score"),
            "errors": final_state.get("errors", []),
            "warnings": final_state.get("warnings", [])
        }