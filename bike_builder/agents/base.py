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
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .graph import BikeBuilderGraph
        self.graph = BikeBuilderGraph(self.llm, self.config, self.callbacks)
    
    @property
    def name(self) -> str:
        return "BikeBuilderAgent"
    
    async def process(self, state: BikeBuilderState) -> BikeBuilderState:
        """Process the current state through the LangGraph state machine."""
        self.log("Processing bike specification request through state machine")
        return await self.graph.run(state["user_input"])
    
    async def generate_specification(self, user_input: str) -> Dict[str, Any]:
        """Generate a complete bike specification from user input."""
        self.log(f"Generating specification for input: {user_input[:100]}...")
        
        # Run through the complete state machine
        final_state = await self.graph.run(user_input)
        
        return {
            "specification": final_state.get("final_specification"),
            "validation_score": final_state.get("validation_score"),
            "errors": final_state.get("errors", []),
            "warnings": final_state.get("warnings", []),
            "execution_metadata": {
                "completed_steps": final_state.get("completed_steps", []),
                "step_timestamps": final_state.get("step_timestamps", {}),
                "execution_start_time": final_state.get("execution_start_time")
            }
        }