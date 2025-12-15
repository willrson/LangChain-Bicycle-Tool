"""User requirements and rider categorization models."""

from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator, ValidationInfo


class RiderCategory(Enum):
    """Categories of cycling disciplines that influence component selection."""
    SPRINTER = "sprinter"
    PURSUITER = "pursuiter"
    TIME_TRIALLIST = "time_triallist"
    CLIMBER = "climber"
    ROULEUR = "rouleur"


class UserRequirements(BaseModel):
    """Model for user requirements and preferences."""
    rider_weight: Optional[float] = Field(None, description="Rider weight in kg", gt=0, le=200)
    peak_gradient: Optional[float] = Field(None, description="Peak gradient as percentage", ge=0, le=100)
    optimal_cadence: Optional[int] = Field(None, description="Optimal cadence in RPM", ge=30, le=150)
    climbing_cadence: Optional[int] = Field(None, description="Climbing cadence in RPM", ge=30, le=150)
    budget: Optional[float] = Field(None, description="Budget in USD", ge=0)
    rider_category: Optional[RiderCategory] = Field(None, description="Rider category")
    efficiency_priority: float = Field(0.5, description="Efficiency priority 0.0-1.0", ge=0, le=1)
    power_priority: float = Field(0.5, description="Power priority 0.0-1.0", ge=0, le=1)
    target_speeds: List[float] = Field(default=[15, 20, 25, 30], description="Target speeds in kph")
    terrain_type: str = Field("mixed", description="Terrain type description")
    riding_style: str = Field("recreational", description="Riding style description")

    @field_validator('target_speeds')
    @classmethod
    def validate_target_speeds(cls, v):
        """Ensure target speeds are positive and reasonable."""
        if not v:
            raise ValueError("Target speeds cannot be empty")
        for speed in v:
            if speed <= 0:
                raise ValueError("Target speeds must be positive")
            if speed > 100:  # 100 kph is very fast for cycling
                raise ValueError("Target speeds must be reasonable (≤100 kph)")
        return sorted(v)  # Sort speeds for consistency

    @field_validator('efficiency_priority', 'power_priority')
    @classmethod
    def validate_priorities(cls, v):
        """Ensure priorities are within valid range."""
        return max(0.0, min(1.0, v))

    @field_validator('terrain_type', 'riding_style')
    @classmethod
    def validate_text_fields(cls, v):
        """Ensure text fields are not empty."""
        if not v or not v.strip():
            raise ValueError("Text fields cannot be empty")
        return v.strip().lower()

    @field_validator('climbing_cadence')
    @classmethod
    def validate_climbing_cadence(cls, v, info: ValidationInfo):
        """Ensure climbing cadence is reasonable compared to optimal cadence."""
        if v is not None and info.data and 'optimal_cadence' in info.data and info.data['optimal_cadence'] is not None:
            optimal = info.data['optimal_cadence']
            # Climbing cadence is typically lower than optimal cadence
            if v > optimal + 20:  # Allow some flexibility
                raise ValueError("Climbing cadence should not be significantly higher than optimal cadence")
        return v