"""Rider categorization tool for determining cycling discipline and component priorities."""

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

from .base import BaseTool, ToolInput, ToolOutput
from ..models.user_requirements import RiderCategory
from ..models.rider_categorization import RiderCategorizer, RiderCategoryPriorities


class RiderCategorizationInput(ToolInput):
    """Input schema for rider categorization."""
    terrain_type: str = Field(default="mixed terrain", description="Description of typical terrain")
    riding_style: str = Field(default="general cycling", description="Description of riding style")
    peak_gradient: Optional[float] = Field(None, description="Peak gradient as percentage", ge=0, le=100)
    target_speeds: Optional[list] = Field(None, description="List of target speeds in kph")
    efficiency_priority: float = Field(0.5, description="Priority weight for efficiency (0.0-1.0)", ge=0, le=1)
    power_priority: float = Field(0.5, description="Priority weight for power (0.0-1.0)", ge=0, le=1)
    user_specified_category: Optional[RiderCategory] = Field(None, description="User-specified rider category")


class RiderCategorizationOutput(ToolOutput):
    """Output schema for rider categorization."""
    predicted_category: RiderCategory = Field(..., description="Predicted rider category")
    confidence_score: float = Field(..., description="Confidence score 0.0-1.0")
    category_description: str = Field(..., description="Description of the rider category")
    component_priorities: Dict[str, float] = Field(..., description="Component priority weights")
    gearing_preferences: Dict[str, Any] = Field(..., description="Gearing preferences for this category")
    reasoning: str = Field(..., description="Explanation of categorization decision")
    user_override: bool = Field(False, description="Whether user specified category was used")


class RiderCategorizationTool(BaseTool[RiderCategorizationInput, RiderCategorizationOutput]):
    """Tool for categorizing riders and determining component priorities."""
    
    @property
    def name(self) -> str:
        return "rider_categorization"
    
    @property
    def description(self) -> str:
        return "Categorizes riders into cycling disciplines and provides component selection priorities"
    
    def validate_input(self, input_data: Dict[str, Any]) -> RiderCategorizationInput:
        """Validate and parse input data."""
        return RiderCategorizationInput(**input_data)
    
    async def execute(self, input_data: RiderCategorizationInput) -> RiderCategorizationOutput:
        """Execute rider categorization."""
        
        # If user specified a category, use it with high confidence
        if input_data.user_specified_category:
            category = input_data.user_specified_category
            confidence = 0.95  # High confidence for user-specified category
            reasoning = f"User explicitly specified rider category as {category.value}"
            user_override = True
        else:
            # Use rule-based categorization
            category = RiderCategorizer.categorize_from_requirements(
                terrain_type=input_data.terrain_type,
                riding_style=input_data.riding_style,
                peak_gradient=input_data.peak_gradient,
                target_speeds=input_data.target_speeds,
                efficiency_priority=input_data.efficiency_priority,
                power_priority=input_data.power_priority
            )
            
            confidence = RiderCategorizer.get_confidence_score(
                predicted_category=category,
                terrain_type=input_data.terrain_type,
                riding_style=input_data.riding_style,
                peak_gradient=input_data.peak_gradient,
                target_speeds=input_data.target_speeds
            )
            
            reasoning = self._generate_reasoning(
                category=category,
                terrain_type=input_data.terrain_type,
                riding_style=input_data.riding_style,
                peak_gradient=input_data.peak_gradient,
                target_speeds=input_data.target_speeds,
                efficiency_priority=input_data.efficiency_priority,
                power_priority=input_data.power_priority
            )
            user_override = False
        
        # Get category-specific data
        category_description = RiderCategoryPriorities.get_category_description(category)
        component_priorities = RiderCategoryPriorities.get_priorities(category)
        gearing_preferences = RiderCategoryPriorities.get_gearing_preferences(category)
        
        return RiderCategorizationOutput(
            predicted_category=category,
            confidence_score=confidence,
            category_description=category_description,
            component_priorities=component_priorities,
            gearing_preferences=gearing_preferences,
            reasoning=reasoning,
            user_override=user_override
        )
    
    def _generate_reasoning(
        self,
        category: RiderCategory,
        terrain_type: str,
        riding_style: str,
        peak_gradient: Optional[float],
        target_speeds: Optional[list],
        efficiency_priority: float,
        power_priority: float
    ) -> str:
        """Generate human-readable reasoning for the categorization decision."""
        
        reasons = []
        
        # Terrain-based reasoning
        terrain_lower = terrain_type.lower()
        if 'track' in terrain_lower or 'velodrome' in terrain_lower:
            reasons.append("track/velodrome terrain indicates specialized track cycling")
        elif 'mountain' in terrain_lower or 'hill' in terrain_lower:
            reasons.append("mountainous/hilly terrain suggests climbing focus")
        elif 'flat' in terrain_lower:
            reasons.append("flat terrain allows focus on speed and aerodynamics")
        
        # Style-based reasoning
        style_lower = riding_style.lower()
        if 'sprint' in style_lower or 'crit' in style_lower:
            reasons.append("sprint/criterium style indicates explosive power focus")
        elif 'time trial' in style_lower or 'tt' in style_lower:
            reasons.append("time trial style prioritizes aerodynamics and sustained power")
        elif 'endurance' in style_lower or 'long' in style_lower:
            reasons.append("endurance style suggests all-around versatility needs")
        
        # Gradient-based reasoning
        if peak_gradient:
            if peak_gradient > 20:
                reasons.append(f"very steep gradients ({peak_gradient}%) require climbing specialization")
            elif peak_gradient > 10:
                reasons.append(f"moderate gradients ({peak_gradient}%) suggest mixed terrain needs")
            else:
                reasons.append(f"gentle gradients ({peak_gradient}%) allow focus on speed")
        
        # Speed-based reasoning
        if target_speeds:
            max_speed = max(target_speeds)
            if max_speed > 45:
                reasons.append(f"high target speeds ({max_speed} kph) indicate speed/power focus")
            elif max_speed < 25:
                reasons.append(f"moderate target speeds ({max_speed} kph) suggest climbing or endurance focus")
        
        # Priority-based reasoning
        if power_priority > 0.7:
            reasons.append("high power priority suggests sprint or track focus")
        elif efficiency_priority > 0.7:
            reasons.append("high efficiency priority suggests climbing or endurance focus")
        
        # Combine reasoning
        if reasons:
            reasoning = f"Categorized as {category.value} based on: " + "; ".join(reasons)
        else:
            reasoning = f"Categorized as {category.value} (default for mixed/recreational riding)"
        
        return reasoning


# Create a singleton instance for easy access
rider_categorization_tool = RiderCategorizationTool()