"""Property-based tests for rider categorization tool."""

import pytest
import asyncio
from hypothesis import given, strategies as st, assume, settings
from hypothesis.strategies import composite

from bike_builder.tools.rider_categorization import (
    RiderCategorizationTool,
    RiderCategorizationInput,
    RiderCategorizationOutput
)
from bike_builder.models.user_requirements import RiderCategory


# Test data generators
@composite
def valid_terrain_type(draw):
    """Generate valid terrain type descriptions."""
    terrain_types = [
        "flat", "rolling", "hilly", "mountainous", "mixed",
        "track", "velodrome", "road", "gravel", "urban",
        "coastal", "desert", "forest", "countryside"
    ]
    base_terrain = draw(st.sampled_from(terrain_types))
    
    # Sometimes add descriptive words
    descriptors = ["smooth", "rough", "technical", "fast", "challenging", "varied"]
    if draw(st.booleans()):
        descriptor = draw(st.sampled_from(descriptors))
        return f"{descriptor} {base_terrain}"
    
    return base_terrain


@composite
def valid_riding_style(draw):
    """Generate valid riding style descriptions."""
    styles = [
        "recreational", "competitive", "racing", "touring", "commuting",
        "sprint", "criterium", "time trial", "endurance", "climbing",
        "pursuit", "track", "road racing", "gran fondo", "sportive"
    ]
    base_style = draw(st.sampled_from(styles))
    
    # Sometimes add intensity descriptors
    intensities = ["casual", "serious", "aggressive", "relaxed", "focused"]
    if draw(st.booleans()):
        intensity = draw(st.sampled_from(intensities))
        return f"{intensity} {base_style}"
    
    return base_style


@composite
def valid_categorization_input(draw):
    """Generate valid rider categorization input."""
    terrain_type = draw(valid_terrain_type())
    riding_style = draw(valid_riding_style())
    peak_gradient = draw(st.one_of(
        st.none(),
        st.floats(min_value=0.1, max_value=35.0)
    ))
    target_speeds = draw(st.one_of(
        st.none(),
        st.lists(
            st.floats(min_value=10.0, max_value=60.0),
            min_size=1,
            max_size=6
        )
    ))
    efficiency_priority = draw(st.floats(min_value=0.0, max_value=1.0))
    power_priority = draw(st.floats(min_value=0.0, max_value=1.0))
    user_specified_category = draw(st.one_of(
        st.none(),
        st.sampled_from(list(RiderCategory))
    ))
    
    return RiderCategorizationInput(
        terrain_type=terrain_type,
        riding_style=riding_style,
        peak_gradient=peak_gradient,
        target_speeds=target_speeds,
        efficiency_priority=efficiency_priority,
        power_priority=power_priority,
        user_specified_category=user_specified_category
    )


class TestRiderCategorization:
    """Property-based tests for rider categorization."""
    
    @given(valid_categorization_input())
    @settings(max_examples=100, deadline=None)
    def test_property_29_rider_category_classification(self, input_data):
        """
        **Feature: tool-using-planner, Property 29: Rider Category Classification**
        **Validates: Requirements 1A.1**
        
        For any user requirements containing riding preferences, terrain, and performance goals,
        the agent should classify the rider into one of the five categories.
        """
        tool = RiderCategorizationTool()
        output = asyncio.run(tool.execute(input_data))
        
        # Verify that a valid category was assigned
        assert isinstance(output.predicted_category, RiderCategory), (
            f"Output category must be a RiderCategory enum, got {type(output.predicted_category)}"
        )
        
        # Verify the category is one of the five valid categories
        valid_categories = {
            RiderCategory.SPRINTER,
            RiderCategory.PURSUITER,
            RiderCategory.TIME_TRIALLIST,
            RiderCategory.CLIMBER,
            RiderCategory.ROULEUR
        }
        assert output.predicted_category in valid_categories, (
            f"Category {output.predicted_category} must be one of {valid_categories}"
        )
        
        # Verify confidence score is in valid range
        assert 0.0 <= output.confidence_score <= 1.0, (
            f"Confidence score {output.confidence_score} must be between 0.0 and 1.0"
        )
        
        # Verify output completeness
        assert output.category_description, "Category description must not be empty"
        assert output.component_priorities, "Component priorities must not be empty"
        assert output.gearing_preferences, "Gearing preferences must not be empty"
        assert output.reasoning, "Reasoning must not be empty"
        
        # Verify component priorities are valid
        for priority_name, priority_value in output.component_priorities.items():
            assert isinstance(priority_value, (int, float)), (
                f"Priority value for {priority_name} must be numeric, got {type(priority_value)}"
            )
            assert 0.0 <= priority_value <= 1.0, (
                f"Priority value for {priority_name} must be between 0.0 and 1.0, got {priority_value}"
            )
    
    @given(st.sampled_from(list(RiderCategory)), valid_terrain_type(), valid_riding_style())
    @settings(max_examples=100, deadline=None)
    def test_property_30_user_category_precedence(self, user_category, terrain_type, riding_style):
        """
        **Feature: tool-using-planner, Property 30: User Category Precedence**
        **Validates: Requirements 1A.2**
        
        For any request where the user explicitly specifies their riding category,
        that classification should be used instead of inferred categorization.
        """
        tool = RiderCategorizationTool()
        
        # Create input with user-specified category
        input_data = RiderCategorizationInput(
            terrain_type=terrain_type,
            riding_style=riding_style,
            user_specified_category=user_category
        )
        
        output = asyncio.run(tool.execute(input_data))
        
        # Verify that the user-specified category was used
        assert output.predicted_category == user_category, (
            f"User-specified category {user_category} should be used, "
            f"but got {output.predicted_category}"
        )
        
        # Verify high confidence for user-specified category
        assert output.confidence_score >= 0.9, (
            f"User-specified category should have high confidence (≥0.9), "
            f"got {output.confidence_score}"
        )
        
        # Verify user override flag is set
        assert output.user_override is True, (
            "User override flag should be True when user specifies category"
        )
        
        # Verify reasoning mentions user specification
        assert "user" in output.reasoning.lower() or "specified" in output.reasoning.lower(), (
            f"Reasoning should mention user specification: {output.reasoning}"
        )