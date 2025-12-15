"""Bike specification models for complete bike builds."""

from typing import Any, Dict, List, Optional, Tuple
from pydantic import BaseModel, Field, field_validator

from .components import Component


class BikeSpecification(BaseModel):
    """Model for complete bike specifications."""
    frame: Component = Field(..., description="Frame component")
    chainring: Component = Field(..., description="Chainring component")
    cassette: Component = Field(..., description="Cassette component")
    chain: Component = Field(..., description="Chain component")
    derailleur: Component = Field(..., description="Derailleur component")
    wheels: Component = Field(..., description="Wheels component")
    tires: Component = Field(..., description="Tires component")
    brakes: Component = Field(..., description="Brakes component")
    total_weight: float = Field(..., description="Total bike weight in grams", ge=0)
    total_cost: float = Field(..., description="Total cost in USD", ge=0)
    gear_ratios: List[float] = Field(..., description="Available gear ratios")
    cadence_table: Dict[str, List[int]] = Field(..., description="Cadence table for different speeds")
    reasoning: Dict[str, str] = Field(..., description="Explanation for each component choice")
    undocumented_compatibility_used: List[Tuple[str, str]] = Field(
        default_factory=list, 
        description="Component pairs using undocumented compatibility"
    )
    performance_scores: Dict[str, float] = Field(
        default_factory=dict, 
        description="Performance scores for different criteria"
    )

    @field_validator('gear_ratios')
    @classmethod
    def validate_gear_ratios(cls, v):
        """Ensure gear ratios are positive and sorted."""
        if not v:
            raise ValueError("Gear ratios cannot be empty")
        for ratio in v:
            if ratio <= 0:
                raise ValueError("Gear ratios must be positive")
        return sorted(v)

    @field_validator('cadence_table')
    @classmethod
    def validate_cadence_table(cls, v):
        """Ensure cadence table has valid structure."""
        if not v:
            raise ValueError("Cadence table cannot be empty")
        for speed, cadences in v.items():
            try:
                float(speed)  # Speed should be convertible to float
            except ValueError:
                raise ValueError(f"Invalid speed key in cadence table: {speed}")
            if not cadences:
                raise ValueError(f"Cadence list cannot be empty for speed {speed}")
            for cadence in cadences:
                if not isinstance(cadence, int) or cadence <= 0:
                    raise ValueError(f"Invalid cadence value: {cadence}")
        return v

    @field_validator('reasoning')
    @classmethod
    def validate_reasoning(cls, v):
        """Ensure reasoning is provided for key components."""
        required_components = ['frame', 'chainring', 'cassette', 'derailleur', 'wheels']
        for component in required_components:
            if component not in v or not v[component].strip():
                raise ValueError(f"Reasoning required for {component}")
        return v

    @field_validator('performance_scores')
    @classmethod
    def validate_performance_scores(cls, v):
        """Ensure performance scores are within valid range."""
        for metric, score in v.items():
            if not isinstance(score, (int, float)):
                raise ValueError(f"Performance score for {metric} must be numeric")
            if score < 0 or score > 1:
                raise ValueError(f"Performance score for {metric} must be between 0 and 1")
        return v

    def calculate_totals(self) -> None:
        """Calculate total weight and cost from components."""
        components = [
            self.frame, self.chainring, self.cassette, self.chain,
            self.derailleur, self.wheels, self.tires, self.brakes
        ]
        
        # Calculate total weight
        total_weight = 0.0
        for component in components:
            if component.weight is not None:
                total_weight += component.weight
        self.total_weight = total_weight
        
        # Calculate total cost
        total_cost = 0.0
        for component in components:
            if component.price is not None:
                total_cost += component.price
        self.total_cost = total_cost