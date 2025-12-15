"""Component models for bike parts and specifications."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class ComponentCategory(Enum):
    """Categories of bike components."""
    FRAME = "frame"
    CHAINRING = "chainring"
    CASSETTE = "cassette"
    CHAIN = "chain"
    DERAILLEUR = "derailleur"
    WHEELS = "wheels"
    TIRES = "tires"
    BRAKES = "brakes"


class Component(BaseModel):
    """Model for individual bike components."""
    id: str = Field(..., description="Unique identifier for the component")
    name: str = Field(..., description="Component name")
    manufacturer: str = Field(..., description="Manufacturer name")
    category: ComponentCategory = Field(..., description="Component category")
    specifications: Dict[str, Any] = Field(default_factory=dict, description="Technical specifications")
    weight: Optional[float] = Field(None, description="Weight in grams", ge=0)
    price: Optional[float] = Field(None, description="Price in USD", ge=0)
    efficiency_rating: Optional[float] = Field(None, description="Efficiency rating 0.0-1.0", ge=0, le=1)
    power_rating: Optional[float] = Field(None, description="Power rating in watts", ge=0)
    compatibility_ids: List[str] = Field(default_factory=list, description="Compatible component IDs")

    @field_validator('id')
    @classmethod
    def validate_id(cls, v):
        """Ensure ID is not empty."""
        if not v or not v.strip():
            raise ValueError("Component ID cannot be empty")
        return v.strip()

    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        """Ensure name is not empty."""
        if not v or not v.strip():
            raise ValueError("Component name cannot be empty")
        return v.strip()

    @field_validator('manufacturer')
    @classmethod
    def validate_manufacturer(cls, v):
        """Ensure manufacturer is not empty."""
        if not v or not v.strip():
            raise ValueError("Manufacturer cannot be empty")
        return v.strip()


class UndocumentedCompatibility(BaseModel):
    """Model for undocumented component compatibility data."""
    component_a_id: str = Field(..., description="First component ID")
    component_b_id: str = Field(..., description="Second component ID")
    is_compatible: bool = Field(..., description="Whether components are compatible")
    confidence_score: float = Field(..., description="Confidence score 0.0-1.0", ge=0, le=1)
    notes: str = Field(default="", description="Additional notes about compatibility")
    reported_by: List[str] = Field(default_factory=list, description="Sources of compatibility reports")
    date_added: datetime = Field(default_factory=datetime.now, description="Date compatibility was added")

    @field_validator('component_a_id', 'component_b_id')
    @classmethod
    def validate_component_ids(cls, v):
        """Ensure component IDs are not empty."""
        if not v or not v.strip():
            raise ValueError("Component ID cannot be empty")
        return v.strip()