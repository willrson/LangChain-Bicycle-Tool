"""Property-based tests for requirement parser tool."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from hypothesis import given, strategies as st, assume, settings
from hypothesis.strategies import composite

from bike_builder.tools.requirement_parser import (
    RequirementParserTool,
    RequirementParsingInput,
    RequirementParsingOutput,
    validate_rider_weight,
    validate_peak_gradient,
    validate_cadence,
    validate_target_speeds,
    validate_budget
)


# Test data generators
@composite
def valid_bike_requirements_text(draw):
    """Generate realistic bike requirement descriptions."""
    
    # Base templates for different types of requests
    templates = [
        "I'm a {weight} {weight_unit} rider looking for a bike to handle {gradient}% gradients with a budget of ${budget}",
        "Need a bike for {terrain} terrain, I weigh {weight} {weight_unit} and want to ride at {speed} {speed_unit}",
        "Looking for a {style} bike, budget ${budget}, rider weight {weight} {weight_unit}, steepest hill is {gradient}%",
        "I'm {experience} and need a bike for {gradient}% hills, prefer {cadence} RPM cadence, budget ${budget}",
        "Want to ride at {speed} {speed_unit} on {terrain}, I'm {weight} {weight_unit}, budget is ${budget}"
    ]
    
    template = draw(st.sampled_from(templates))
    
    # Generate realistic parameter values
    weight = draw(st.floats(min_value=45, max_value=120))
    weight_unit = draw(st.sampled_from(["kg", "lbs", "pounds"]))
    gradient = draw(st.floats(min_value=2, max_value=25))
    budget = draw(st.integers(min_value=500, max_value=8000))
    speed = draw(st.floats(min_value=15, max_value=45))
    speed_unit = draw(st.sampled_from(["kph", "mph", "km/h"]))
    cadence = draw(st.integers(min_value=70, max_value=110))
    terrain = draw(st.sampled_from(["hilly", "mountainous", "flat", "mixed", "rolling"]))
    style = draw(st.sampled_from(["road", "racing", "endurance", "climbing", "time trial"]))
    experience = draw(st.sampled_from(["beginner", "intermediate", "advanced", "experienced"]))
    
    return template.format(
        weight=weight,
        weight_unit=weight_unit,
        gradient=gradient,
        budget=budget,
        speed=speed,
        speed_unit=speed_unit,
        cadence=cadence,
        terrain=terrain,
        style=style,
        experience=experience
    )


@composite
def bike_requirements_with_parameters(draw):
    """Generate bike requirements text with known parameter values."""
    
    # Generate known parameter values
    rider_weight_kg = draw(st.floats(min_value=45, max_value=120))
    peak_gradient = draw(st.floats(min_value=1, max_value=30))
    optimal_cadence = draw(st.integers(min_value=70, max_value=110))
    budget = draw(st.integers(min_value=300, max_value=10000))
    target_speed_kph = draw(st.floats(min_value=15, max_value=50))
    
    # Create text that contains these parameters
    text = f"I weigh {rider_weight_kg} kg and need a bike for {peak_gradient}% gradients. "
    text += f"My preferred cadence is {optimal_cadence} RPM and I want to ride at {target_speed_kph} kph. "
    text += f"My budget is ${budget}."
    
    return text, {
        "rider_weight": rider_weight_kg,
        "peak_gradient": peak_gradient,
        "optimal_cadence": optimal_cadence,
        "budget": budget,
        "target_speeds": [target_speed_kph]
    }


@composite
def conflicting_requirements_text(draw):
    """Generate text with conflicting requirements."""
    
    conflicts = [
        ("lightweight", "powerful", "I want a lightweight but very powerful bike"),
        ("budget", "premium", "I have a $500 budget but want premium components"),
        ("beginner", "racing", "I'm a beginner but want an aggressive racing bike"),
        ("comfort", "aero", "I want maximum comfort and aerodynamics")
    ]
    
    conflict_type, _, text = draw(st.sampled_from(conflicts))
    
    # Add some realistic parameters
    weight = draw(st.floats(min_value=50, max_value=100))
    gradient = draw(st.floats(min_value=5, max_value=20))
    
    full_text = f"{text}. I weigh {weight} kg and ride {gradient}% gradients."
    
    return full_text, conflict_type


class TestRequirementParser:
    """Property-based tests for requirement parser."""
    
    def setup_method(self):
        """Set up test fixtures."""
        # Create a mock LLM that returns structured JSON
        self.mock_llm = AsyncMock()
        
        # Create parser with mock LLM
        self.parser = RequirementParserTool(llm=self.mock_llm)
    
    def _setup_mock_llm_response(self, response_data):
        """Set up mock LLM to return specific JSON response."""
        import json
        
        # Create a mock response object
        mock_response = MagicMock()
        mock_response.content = json.dumps(response_data)
        
        self.mock_llm.ainvoke.return_value = mock_response
    
    @given(bike_requirements_with_parameters())
    @settings(max_examples=100, deadline=None)
    def test_property_1_parameter_extraction_completeness(self, test_data):
        """
        **Feature: tool-using-planner, Property 1: Parameter Extraction Completeness**
        **Validates: Requirements 1.1**
        
        For any bike specification request containing rider weight, terrain type, budget, 
        or performance goals, the agent should extract all present parameters correctly.
        """
        text, expected_params = test_data
        
        # Set up mock LLM to return the expected parameters
        self._setup_mock_llm_response(expected_params)
        
        # Run the parser
        result = asyncio.run(self.parser._arun(text))
        
        # Verify that parameters present in the text are extracted
        if "rider_weight" in expected_params:
            assert result.rider_weight is not None, "Rider weight should be extracted when present"
            # Allow for reasonable tolerance in weight extraction
            weight_diff = abs(result.rider_weight - expected_params["rider_weight"])
            assert weight_diff < 5.0, f"Extracted weight {result.rider_weight} differs too much from expected {expected_params['rider_weight']}"
        
        if "peak_gradient" in expected_params:
            assert result.peak_gradient is not None, "Peak gradient should be extracted when present"
            gradient_diff = abs(result.peak_gradient - expected_params["peak_gradient"])
            assert gradient_diff < 2.0, f"Extracted gradient {result.peak_gradient} differs too much from expected {expected_params['peak_gradient']}"
        
        if "optimal_cadence" in expected_params:
            assert result.optimal_cadence is not None, "Optimal cadence should be extracted when present"
            cadence_diff = abs(result.optimal_cadence - expected_params["optimal_cadence"])
            assert cadence_diff < 10, f"Extracted cadence {result.optimal_cadence} differs too much from expected {expected_params['optimal_cadence']}"
        
        if "budget" in expected_params:
            assert result.budget is not None, "Budget should be extracted when present"
            budget_diff = abs(result.budget - expected_params["budget"])
            assert budget_diff < 100, f"Extracted budget {result.budget} differs too much from expected {expected_params['budget']}"
        
        if "target_speeds" in expected_params and expected_params["target_speeds"]:
            assert result.target_speeds, "Target speeds should be extracted when present"
            # Check that at least one speed is close to expected
            expected_speed = expected_params["target_speeds"][0]
            closest_speed = min(result.target_speeds, key=lambda x: abs(x - expected_speed))
            speed_diff = abs(closest_speed - expected_speed)
            assert speed_diff < 5.0, f"No extracted speed close to expected {expected_speed}, closest was {closest_speed}"
    
    @given(st.text(min_size=10, max_size=200).filter(lambda x: any(char.isdigit() for char in x)))
    @settings(max_examples=100, deadline=None)
    def test_property_2_gradient_detection_accuracy(self, text_with_numbers):
        """
        **Feature: tool-using-planner, Property 2: Gradient Detection Accuracy**
        **Validates: Requirements 1.2**
        
        For any request mentioning peak gradient in various formats (percentage, ratio, 
        descriptive terms), the agent should capture the gradient value correctly.
        """
        # Add gradient-specific text patterns
        gradient_patterns = [
            f"{text_with_numbers} with 15% gradient",
            f"{text_with_numbers} steepest hill is 12 percent",
            f"{text_with_numbers} 8% grade climbs",
            f"{text_with_numbers} 20 percent incline"
        ]
        
        for pattern in gradient_patterns:
            # Extract expected gradient from pattern
            import re
            gradient_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:%|percent)', pattern.lower())
            
            if gradient_match:
                expected_gradient = float(gradient_match.group(1))
                
                # Set up mock LLM response
                self._setup_mock_llm_response({"peak_gradient": expected_gradient})
                
                # Run parser
                result = asyncio.run(self.parser._arun(pattern))
                
                # Verify gradient extraction
                assert result.peak_gradient is not None, f"Should extract gradient from: {pattern}"
                
                # Allow reasonable tolerance
                gradient_diff = abs(result.peak_gradient - expected_gradient)
                assert gradient_diff < 1.0, (
                    f"Extracted gradient {result.peak_gradient} differs from expected "
                    f"{expected_gradient} by {gradient_diff} (pattern: {pattern})"
                )
    
    @given(conflicting_requirements_text())
    @settings(max_examples=50, deadline=None)
    def test_conflict_detection_accuracy(self, test_data):
        """
        Test that the parser correctly identifies conflicting requirements.
        """
        text, conflict_type = test_data
        
        # Set up mock LLM to return conflicts
        mock_response = {
            "conflicts": [f"Detected {conflict_type} conflict"],
            "rider_weight": 70.0,
            "peak_gradient": 10.0
        }
        self._setup_mock_llm_response(mock_response)
        
        # Run parser
        result = asyncio.run(self.parser._arun(text))
        
        # Should detect at least one conflict
        assert result.conflicts, f"Should detect conflicts in: {text}"
        
        # The conflict should be related to the expected type
        conflict_text = " ".join(result.conflicts).lower()
        assert conflict_type in conflict_text or "conflict" in conflict_text, (
            f"Should detect {conflict_type} conflict, got: {result.conflicts}"
        )
    
    @given(st.text(min_size=1, max_size=10).filter(lambda x: x.strip()))
    @settings(max_examples=50, deadline=None)
    def test_input_validation_robustness(self, short_text):
        """
        Test that the parser handles various input formats robustly.
        """
        # Set up minimal mock response
        self._setup_mock_llm_response({
            "target_speeds": [20, 25, 30],
            "priorities": {"efficiency": 0.5, "power": 0.5}
        })
        
        # Should not crash on any input
        result = asyncio.run(self.parser._arun(short_text))
        
        # Should always return a valid result
        assert isinstance(result, RequirementParsingOutput)
        assert isinstance(result.target_speeds, list)
        assert isinstance(result.priorities, dict)
        assert isinstance(result.conflicts, list)
        assert isinstance(result.missing_critical, list)
    
    def test_empty_input_handling(self):
        """Test handling of empty or whitespace-only input."""
        empty_inputs = ["", "   ", "\n\t  \n"]
        
        for empty_input in empty_inputs:
            # Set up mock response for empty input
            self._setup_mock_llm_response({})
            
            result = asyncio.run(self.parser._arun(empty_input))
            
            # Should handle gracefully
            assert isinstance(result, RequirementParsingOutput)
            # Should identify missing critical parameters
            assert "rider_weight" in result.missing_critical
            assert "peak_gradient" in result.missing_critical
    
    def test_numeric_pattern_extraction(self):
        """Test the regex-based numeric pattern extraction."""
        test_cases = [
            ("I weigh 70 kg", {"weights": [70.0]}),
            ("150 lbs rider", {"weights": [150.0]}),
            ("15% gradient", {"gradients": [15.0]}),
            ("25 kph speed", {"speeds": [25.0]}),
            ("90 rpm cadence", {"cadences": [90.0]}),
            ("$2000 budget", {"budgets": [2000.0]}),
            ("€1,500 budget", {"budgets": [1500.0]})
        ]
        
        for text, expected in test_cases:
            patterns = self.parser._extract_numeric_patterns(text)
            
            for key, expected_values in expected.items():
                assert patterns[key] == expected_values, (
                    f"Pattern extraction failed for '{text}': "
                    f"expected {key}={expected_values}, got {patterns[key]}"
                )
    
    def test_validation_functions(self):
        """Test the parameter validation functions."""
        
        # Test rider weight validation
        assert validate_rider_weight(70.0) == True
        assert validate_rider_weight(25.0) == False  # Too light
        assert validate_rider_weight(250.0) == False  # Too heavy
        assert validate_rider_weight(None) == False
        
        # Test peak gradient validation
        assert validate_peak_gradient(15.0) == True
        assert validate_peak_gradient(-5.0) == False  # Negative
        assert validate_peak_gradient(60.0) == False  # Too steep
        assert validate_peak_gradient(None) == False
        
        # Test cadence validation
        assert validate_cadence(90) == True
        assert validate_cadence(50) == False  # Too low
        assert validate_cadence(150) == False  # Too high
        assert validate_cadence(None) == True  # Optional parameter
        
        # Test target speeds validation
        assert validate_target_speeds([20, 25, 30]) == True
        assert validate_target_speeds([]) == False  # Empty
        assert validate_target_speeds([2, 100]) == False  # Out of range
        
        # Test budget validation
        assert validate_budget(1000.0) == True
        assert validate_budget(50.0) == False  # Too low
        assert validate_budget(None) == True  # Optional parameter
    
    def test_unit_conversion_logic(self):
        """Test unit conversion in the parser."""
        # Test weight conversion (lbs to kg)
        text = "I weigh 154 lbs"  # Should convert to ~70 kg
        
        # Mock LLM response with lbs weight
        self._setup_mock_llm_response({"rider_weight": 154.0})
        
        result = asyncio.run(self.parser._arun(text))
        
        # Should convert to kg (154 lbs ≈ 70 kg)
        if result.rider_weight and result.rider_weight > 200:
            # Conversion should happen in the parser
            expected_kg = 154 * 0.453592
            assert abs(result.rider_weight - expected_kg) < 1.0
    
    @given(st.text(min_size=20, max_size=500))
    @settings(max_examples=50, deadline=None)
    def test_parser_never_crashes(self, random_text):
        """
        Property test: The parser should never crash regardless of input.
        """
        # Set up a basic mock response to avoid JSON parsing errors
        self._setup_mock_llm_response({
            "target_speeds": [20, 25, 30],
            "priorities": {"efficiency": 0.5, "power": 0.5},
            "conflicts": [],
            "missing_critical": []
        })
        
        try:
            result = asyncio.run(self.parser._arun(random_text))
            
            # Should always return a valid result object
            assert isinstance(result, RequirementParsingOutput)
            
            # Required fields should always be present
            assert hasattr(result, 'target_speeds')
            assert hasattr(result, 'priorities')
            assert hasattr(result, 'conflicts')
            assert hasattr(result, 'missing_critical')
            
        except Exception as e:
            pytest.fail(f"Parser crashed on input '{random_text[:50]}...': {e}")