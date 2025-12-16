"""State management for the bike builder agent."""

from typing import Dict, List, Optional, Any
from typing_extensions import TypedDict
from enum import Enum
from pydantic import BaseModel


class RiderCategory(str, Enum):
    """Rider categories for component selection optimization."""
    SPRINTER = "sprinter"
    PURSUITER = "pursuiter"
    TIME_TRIALLIST = "time_triallist"
    CLIMBER = "climber"
    ROULEUR = "rouleur"


class BikeBuilderState(TypedDict):
    """State schema for the LangGraph state machine."""
    
    # Input parameters
    user_input: str
    rider_weight: Optional[float]
    peak_gradient: Optional[float]
    optimal_cadence: Optional[int]
    climbing_cadence: Optional[int]
    budget: Optional[float]
    rider_category: Optional[RiderCategory]
    priorities: Dict[str, float]  # efficiency vs power weights
    target_speeds: List[float]  # speeds in kph
    
    # Calculation results
    calculated_gear_ratios: List[float]
    cadence_table: Dict[str, Any]
    power_requirements: Optional[float]
    compatible_components: Dict[str, List[Dict]]
    optimization_results: Dict[str, Any]
    
    # Final outputs
    final_specification: Optional[Dict[str, Any]]
    validation_score: Optional[float]
    validation_feedback: Optional[str]
    validation_result: Optional[Dict[str, Any]]  # LLM-as-a-Judge validation result
    requires_refinement: Optional[bool]  # Whether refinement is needed
    refinement_priorities: List[str]  # Priority areas for refinement
    alternative_suggestions: List[str]  # Alternative suggestions
    execution_graph: Optional[str]  # Path to generated graph file
    
    # Error handling
    errors: List[str]
    warnings: List[str]
    
    # Execution metadata
    current_step: str
    completed_steps: List[str]
    execution_start_time: Optional[str]
    step_timestamps: Dict[str, str]
    graph_refinement_attempts: int  # Track graph-level refinement attempts


class StateManager:
    """Utility class for managing state transitions and validation."""
    
    @staticmethod
    def initialize_state(user_input: str) -> BikeBuilderState:
        """Initialize a new state with user input."""
        return BikeBuilderState(
            user_input=user_input,
            rider_weight=None,
            peak_gradient=None,
            optimal_cadence=None,
            climbing_cadence=None,
            budget=None,
            rider_category=None,
            priorities={},
            target_speeds=[],
            calculated_gear_ratios=[],
            cadence_table={},
            power_requirements=None,
            compatible_components={},
            optimization_results={},
            final_specification=None,
            validation_score=None,
            validation_feedback=None,
            validation_result=None,
            requires_refinement=None,
            refinement_priorities=[],
            alternative_suggestions=[],
            graph_refinement_attempts=0,
            execution_graph=None,
            errors=[],
            warnings=[],
            current_step="initialize",
            completed_steps=[],
            execution_start_time=None,
            step_timestamps={}
        )
    
    @staticmethod
    def ensure_state_fields(state: BikeBuilderState) -> BikeBuilderState:
        """Ensure all required fields exist in the state."""
        # Initialize missing fields with defaults
        if "errors" not in state:
            state["errors"] = []
        if "warnings" not in state:
            state["warnings"] = []
        if "completed_steps" not in state:
            state["completed_steps"] = []
        if "step_timestamps" not in state:
            state["step_timestamps"] = {}
        if "current_step" not in state:
            state["current_step"] = "initialize"
        if "priorities" not in state:
            state["priorities"] = {}
        if "target_speeds" not in state:
            state["target_speeds"] = []
        if "calculated_gear_ratios" not in state:
            state["calculated_gear_ratios"] = []
        if "cadence_table" not in state:
            state["cadence_table"] = {}
        if "compatible_components" not in state:
            state["compatible_components"] = {}
        if "optimization_results" not in state:
            state["optimization_results"] = {}
        
        # Initialize input parameter fields with None if missing
        if "rider_weight" not in state:
            state["rider_weight"] = None
        if "peak_gradient" not in state:
            state["peak_gradient"] = None
        if "optimal_cadence" not in state:
            state["optimal_cadence"] = None
        if "climbing_cadence" not in state:
            state["climbing_cadence"] = None
        if "budget" not in state:
            state["budget"] = None
        if "rider_category" not in state:
            state["rider_category"] = None
        
        # Initialize output fields with None if missing
        if "power_requirements" not in state:
            state["power_requirements"] = None
        if "final_specification" not in state:
            state["final_specification"] = None
        if "validation_score" not in state:
            state["validation_score"] = None
        if "validation_feedback" not in state:
            state["validation_feedback"] = None
        if "execution_graph" not in state:
            state["execution_graph"] = None
        if "execution_start_time" not in state:
            state["execution_start_time"] = None
        if "validation_result" not in state:
            state["validation_result"] = None
        if "requires_refinement" not in state:
            state["requires_refinement"] = None
        if "refinement_priorities" not in state:
            state["refinement_priorities"] = []
        if "alternative_suggestions" not in state:
            state["alternative_suggestions"] = []
        if "graph_refinement_attempts" not in state:
            state["graph_refinement_attempts"] = 0
            
        return state
    
    @staticmethod
    def add_error(state: BikeBuilderState, error: str) -> BikeBuilderState:
        """Add an error to the state."""
        state = StateManager.ensure_state_fields(state)
        state["errors"].append(error)
        return state
    
    @staticmethod
    def add_warning(state: BikeBuilderState, warning: str) -> BikeBuilderState:
        """Add a warning to the state."""
        state = StateManager.ensure_state_fields(state)
        state["warnings"].append(warning)
        return state
    
    @staticmethod
    def update_step(state: BikeBuilderState, step_name: str) -> BikeBuilderState:
        """Update the current step and mark previous step as completed."""
        state = StateManager.ensure_state_fields(state)
        if state["current_step"] and state["current_step"] not in state["completed_steps"]:
            state["completed_steps"].append(state["current_step"])
        
        state["current_step"] = step_name
        return state
    
    @staticmethod
    def is_step_completed(state: BikeBuilderState, step_name: str) -> bool:
        """Check if a step has been completed."""
        state = StateManager.ensure_state_fields(state)
        return step_name in state.get("completed_steps", [])
    
    @staticmethod
    def has_errors(state: BikeBuilderState) -> bool:
        """Check if the state has any errors."""
        state = StateManager.ensure_state_fields(state)
        return len(state.get("errors", [])) > 0
    
    @staticmethod
    def get_required_parameters(state: BikeBuilderState) -> List[str]:
        """Get list of missing required parameters."""
        state = StateManager.ensure_state_fields(state)
        missing = []
        
        if state.get("rider_weight") is None:
            missing.append("rider_weight")
        if state.get("peak_gradient") is None:
            missing.append("peak_gradient")
        if not state.get("target_speeds", []):
            missing.append("target_speeds")
            
        return missing