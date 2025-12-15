"""State management for the bike builder agent."""

from typing import Dict, List, Optional, Any, TypedDict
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
    
    # Final outputs
    final_specification: Optional[Dict[str, Any]]
    validation_score: Optional[float]
    validation_feedback: Optional[str]
    execution_graph: Optional[str]  # Path to generated graph file
    
    # Error handling
    errors: List[str]
    warnings: List[str]
    
    # Execution metadata
    current_step: str
    completed_steps: List[str]
    execution_start_time: Optional[str]
    step_timestamps: Dict[str, str]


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
            final_specification=None,
            validation_score=None,
            validation_feedback=None,
            execution_graph=None,
            errors=[],
            warnings=[],
            current_step="initialize",
            completed_steps=[],
            execution_start_time=None,
            step_timestamps={}
        )
    
    @staticmethod
    def add_error(state: BikeBuilderState, error: str) -> BikeBuilderState:
        """Add an error to the state."""
        state["errors"].append(error)
        return state
    
    @staticmethod
    def add_warning(state: BikeBuilderState, warning: str) -> BikeBuilderState:
        """Add a warning to the state."""
        state["warnings"].append(warning)
        return state
    
    @staticmethod
    def update_step(state: BikeBuilderState, step_name: str) -> BikeBuilderState:
        """Update the current step and mark previous step as completed."""
        if state["current_step"] and state["current_step"] not in state["completed_steps"]:
            state["completed_steps"].append(state["current_step"])
        
        state["current_step"] = step_name
        return state
    
    @staticmethod
    def is_step_completed(state: BikeBuilderState, step_name: str) -> bool:
        """Check if a step has been completed."""
        return step_name in state["completed_steps"]
    
    @staticmethod
    def has_errors(state: BikeBuilderState) -> bool:
        """Check if the state has any errors."""
        return len(state["errors"]) > 0
    
    @staticmethod
    def get_required_parameters(state: BikeBuilderState) -> List[str]:
        """Get list of missing required parameters."""
        missing = []
        
        if state["rider_weight"] is None:
            missing.append("rider_weight")
        if state["peak_gradient"] is None:
            missing.append("peak_gradient")
        if not state["target_speeds"]:
            missing.append("target_speeds")
            
        return missing