"""Property-based tests for cadence calculator tool."""

import pytest
import math
from hypothesis import given, strategies as st, assume, settings
from hypothesis.strategies import composite

from bike_builder.tools.cadence_calculator import (
    CadenceCalculator,
    CadenceCalculatorInput,
    CadenceCalculatorOutput
)


# Test data generators
@composite
def valid_cadence_input(draw):
    """Generate valid cadence calculator input."""
    wheel_diameter = draw(st.floats(min_value=0.6, max_value=0.8))
    chainring_teeth = draw(st.integers(min_value=30, max_value=56))
    
    # Generate realistic cassette progression
    min_cog = draw(st.integers(min_value=10, max_value=12))
    max_cog = draw(st.integers(min_value=25, max_value=50))
    assume(max_cog > min_cog + 5)  # Ensure reasonable range
    
    # Create cassette progression
    cassette_cogs = [min_cog]
    current = min_cog
    while current < max_cog - 2:
        jump = draw(st.integers(min_value=1, max_value=3))
        current += jump
        if current < max_cog:
            cassette_cogs.append(current)
    cassette_cogs.append(max_cog)
    
    # Generate target speeds
    num_speeds = draw(st.integers(min_value=2, max_value=6))
    target_speeds = draw(st.lists(
        st.floats(min_value=10.0, max_value=50.0),
        min_size=num_speeds,
        max_size=num_speeds,
        unique=True
    ))
    target_speeds = sorted(target_speeds)
    
    optimal_cadence = draw(st.integers(min_value=70, max_value=110))
    climbing_cadence = draw(st.one_of(
        st.none(),
        st.integers(min_value=60, max_value=100)
    ))
    
    cadence_range_min = draw(st.integers(min_value=60, max_value=80))
    cadence_range_max = draw(st.integers(min_value=90, max_value=120))
    assume(cadence_range_max > cadence_range_min + 10)
    
    return CadenceCalculatorInput(
        wheel_diameter=wheel_diameter,
        chainring_teeth=chainring_teeth,
        cassette_cogs=cassette_cogs,
        target_speeds=target_speeds,
        optimal_cadence=optimal_cadence,
        climbing_cadence=climbing_cadence,
        cadence_range_min=cadence_range_min,
        cadence_range_max=cadence_range_max
    )


@composite
def user_cadence_precedence_input(draw):
    """Generate input specifically for testing user cadence precedence."""
    base_input = draw(valid_cadence_input())
    
    # Ensure we have both optimal and climbing cadence specified
    optimal_cadence = draw(st.integers(min_value=70, max_value=110))
    climbing_cadence = draw(st.integers(min_value=60, max_value=100))
    
    # Make them different to test precedence
    assume(abs(optimal_cadence - climbing_cadence) >= 5)
    
    return CadenceCalculatorInput(
        wheel_diameter=base_input.wheel_diameter,
        chainring_teeth=base_input.chainring_teeth,
        cassette_cogs=base_input.cassette_cogs,
        target_speeds=base_input.target_speeds,
        optimal_cadence=optimal_cadence,
        climbing_cadence=climbing_cadence,
        cadence_range_min=base_input.cadence_range_min,
        cadence_range_max=base_input.cadence_range_max
    )


class TestCadenceCalculator:
    """Property-based tests for cadence calculator."""
    
    @given(user_cadence_precedence_input())
    @settings(max_examples=100)
    def test_property_10_user_cadence_precedence(self, input_data):
        """
        **Feature: tool-using-planner, Property 10: User Cadence Precedence**
        **Validates: Requirements 3.2**
        
        For any request where both user-specified optimal cadence and system defaults exist,
        the user-specified value should be used in all calculations.
        """
        # Execute the calculator
        import asyncio
        calculator = CadenceCalculator()
        output = asyncio.run(calculator.execute(input_data))
        
        # Verify that user-specified optimal cadence is used in optimal gear selection
        for speed_str, optimal_gear_num in output.optimal_gears_by_speed.items():
            speed = float(speed_str)
            
            # Find the cadence entry for this speed and optimal gear
            optimal_entry = None
            for entry in output.cadence_table:
                if (entry.speed_kph == speed and 
                    entry.gear_number == optimal_gear_num and 
                    entry.is_optimal_gear):
                    optimal_entry = entry
                    break
            
            assert optimal_entry is not None, (
                f"Could not find optimal gear entry for speed {speed} kph, gear {optimal_gear_num}"
            )
            
            # The optimal gear should be the one closest to user's optimal cadence
            # Check that no other gear at this speed is closer to optimal cadence
            speed_entries = [e for e in output.cadence_table if e.speed_kph == speed]
            
            optimal_cadence_diff = abs(optimal_entry.cadence_rpm - input_data.optimal_cadence)
            
            for entry in speed_entries:
                other_cadence_diff = abs(entry.cadence_rpm - input_data.optimal_cadence)
                assert optimal_cadence_diff <= other_cadence_diff + 0.1, (  # Small tolerance for floating point
                    f"Gear {entry.gear_number} (cadence {entry.cadence_rpm:.1f}) is closer to "
                    f"optimal cadence {input_data.optimal_cadence} than selected optimal gear "
                    f"{optimal_gear_num} (cadence {optimal_entry.cadence_rpm:.1f})"
                )
        
        # Verify climbing cadence is used if specified
        if input_data.climbing_cadence is not None:
            climbing_analysis = output.climbing_gear_analysis
            
            # The climbing analysis should reflect the user's climbing cadence preference
            # This is verified by checking that the climbing speed calculation uses the right cadence
            largest_cog = max(input_data.cassette_cogs)
            gear_ratio = input_data.chainring_teeth / largest_cog
            wheel_circumference = math.pi * input_data.wheel_diameter
            development = gear_ratio * wheel_circumference
            
            # Calculate expected climbing speed using user's climbing cadence
            expected_climbing_speed = (input_data.climbing_cadence * development / 60) * 3.6
            
            actual_climbing_speed = climbing_analysis["climbing_speed_at_preferred_cadence_kph"]
            
            # Should match within reasonable tolerance
            speed_diff = abs(actual_climbing_speed - expected_climbing_speed)
            assert speed_diff < 0.5, (
                f"Climbing speed calculation doesn't use user's climbing cadence. "
                f"Expected {expected_climbing_speed:.2f} kph, got {actual_climbing_speed:.2f} kph"
            )
    
    @given(valid_cadence_input())
    @settings(max_examples=100)
    def test_property_13_cadence_table_completeness(self, input_data):
        """
        **Feature: tool-using-planner, Property 13: Cadence Table Completeness**
        **Validates: Requirements 3.5**
        
        For any completed cadence calculation, the output should include RPM values for each gear 
        at each target speed, with preferred ranges highlighted.
        """
        # Execute the calculator
        import asyncio
        calculator = CadenceCalculator()
        output = asyncio.run(calculator.execute(input_data))
        
        # Verify completeness: should have entry for every gear at every speed
        expected_entries = len(input_data.cassette_cogs) * len(input_data.target_speeds)
        assert len(output.cadence_table) == expected_entries, (
            f"Expected {expected_entries} cadence table entries "
            f"({len(input_data.cassette_cogs)} gears × {len(input_data.target_speeds)} speeds), "
            f"got {len(output.cadence_table)}"
        )
        
        # Verify each gear-speed combination exists exactly once
        gear_speed_combinations = set()
        for entry in output.cadence_table:
            combination = (entry.gear_number, entry.speed_kph)
            assert combination not in gear_speed_combinations, (
                f"Duplicate entry for gear {entry.gear_number} at {entry.speed_kph} kph"
            )
            gear_speed_combinations.add(combination)
        
        # Verify all expected combinations are present
        for gear_num in range(1, len(input_data.cassette_cogs) + 1):
            for speed in input_data.target_speeds:
                combination = (gear_num, speed)
                assert combination in gear_speed_combinations, (
                    f"Missing entry for gear {gear_num} at {speed} kph"
                )
        
        # Verify cadence calculations are mathematically correct
        wheel_circumference = math.pi * input_data.wheel_diameter
        
        for entry in output.cadence_table:
            # Get the cassette cog for this gear
            cog_teeth = input_data.cassette_cogs[entry.gear_number - 1]
            
            # Verify gear ratio calculation
            expected_ratio = input_data.chainring_teeth / cog_teeth
            assert abs(entry.gear_ratio - expected_ratio) < 0.001, (
                f"Incorrect gear ratio for gear {entry.gear_number}: "
                f"expected {expected_ratio:.3f}, got {entry.gear_ratio:.3f}"
            )
            
            # Verify cadence calculation
            speed_ms = entry.speed_kph / 3.6
            development = expected_ratio * wheel_circumference
            expected_cadence = (speed_ms * 60) / development
            
            cadence_diff = abs(entry.cadence_rpm - expected_cadence)
            assert cadence_diff < 0.1, (
                f"Incorrect cadence for gear {entry.gear_number} at {entry.speed_kph} kph: "
                f"expected {expected_cadence:.1f} RPM, got {entry.cadence_rpm:.1f} RPM"
            )
            
            # Verify preferred range highlighting is correct
            in_range = (input_data.cadence_range_min <= entry.cadence_rpm <= input_data.cadence_range_max)
            assert entry.in_preferred_range == in_range, (
                f"Incorrect preferred range marking for gear {entry.gear_number} at {entry.speed_kph} kph: "
                f"cadence {entry.cadence_rpm:.1f} RPM, range {input_data.cadence_range_min}-{input_data.cadence_range_max}, "
                f"marked as {entry.in_preferred_range}, should be {in_range}"
            )
        
        # Verify gear summaries are complete
        assert len(output.gear_summaries) == len(input_data.cassette_cogs), (
            f"Expected {len(input_data.cassette_cogs)} gear summaries, got {len(output.gear_summaries)}"
        )
        
        # Verify each gear summary corresponds to a gear
        for i, summary in enumerate(output.gear_summaries):
            expected_gear_num = i + 1
            assert summary.gear_number == expected_gear_num, (
                f"Gear summary {i} has gear_number {summary.gear_number}, expected {expected_gear_num}"
            )
            
            # Verify gear summary calculations
            cog_teeth = input_data.cassette_cogs[i]
            expected_ratio = input_data.chainring_teeth / cog_teeth
            expected_development = expected_ratio * wheel_circumference
            
            assert abs(summary.gear_ratio - expected_ratio) < 0.001
            assert abs(summary.development - expected_development) < 0.001
        
        # Verify optimal gear selection exists for each speed
        for speed in input_data.target_speeds:
            speed_str = str(speed)
            assert speed_str in output.optimal_gears_by_speed, (
                f"Missing optimal gear selection for speed {speed} kph"
            )
            
            optimal_gear = output.optimal_gears_by_speed[speed_str]
            assert 1 <= optimal_gear <= len(input_data.cassette_cogs), (
                f"Optimal gear {optimal_gear} for speed {speed} kph is out of range "
                f"(1-{len(input_data.cassette_cogs)})"
            )
    
    def test_input_validation(self):
        """Test input validation for cadence calculator."""
        # Test empty cassette cogs
        with pytest.raises(ValueError, match="Cassette cogs cannot be empty"):
            CadenceCalculatorInput(
                chainring_teeth=50,
                cassette_cogs=[],
                target_speeds=[20.0, 30.0]
            )
        
        # Test invalid cassette cog
        with pytest.raises(ValueError, match="Cassette cogs must be integers between 8 and 60 teeth"):
            CadenceCalculatorInput(
                chainring_teeth=50,
                cassette_cogs=[5, 15, 25],  # 5 is too small
                target_speeds=[20.0, 30.0]
            )
        
        # Test empty target speeds
        with pytest.raises(ValueError, match="Target speeds cannot be empty"):
            CadenceCalculatorInput(
                chainring_teeth=50,
                cassette_cogs=[11, 15, 21, 28],
                target_speeds=[]
            )
        
        # Test invalid target speed
        with pytest.raises(ValueError, match="Target speeds must be between 0 and 100 kph"):
            CadenceCalculatorInput(
                chainring_teeth=50,
                cassette_cogs=[11, 15, 21, 28],
                target_speeds=[20.0, 150.0]  # 150 is too high
            )
        
        # Test invalid cadence range
        with pytest.raises(ValueError, match="Maximum cadence must be greater than minimum cadence"):
            CadenceCalculatorInput(
                chainring_teeth=50,
                cassette_cogs=[11, 15, 21, 28],
                target_speeds=[20.0, 30.0],
                cadence_range_min=100,
                cadence_range_max=80  # Max < Min
            )
    
    @given(
        st.integers(min_value=30, max_value=56),  # chainring
        st.lists(st.integers(min_value=10, max_value=50), min_size=3, max_size=12, unique=True),  # cogs
        st.floats(min_value=0.6, max_value=0.8),  # wheel diameter
        st.lists(st.floats(min_value=15.0, max_value=45.0), min_size=2, max_size=5, unique=True)  # speeds
    )
    @settings(max_examples=50)
    def test_cadence_calculation_mathematical_properties(self, chainring_teeth, cassette_cogs, wheel_diameter, target_speeds):
        """
        Test mathematical properties of cadence calculations.
        
        Verifies that cadence calculations follow expected mathematical relationships.
        """
        cassette_cogs = sorted(cassette_cogs)
        target_speeds = sorted(target_speeds)
        
        input_data = CadenceCalculatorInput(
            wheel_diameter=wheel_diameter,
            chainring_teeth=chainring_teeth,
            cassette_cogs=cassette_cogs,
            target_speeds=target_speeds,
            optimal_cadence=85,
            cadence_range_min=70,
            cadence_range_max=100
        )
        
        import asyncio
        calculator = CadenceCalculator()
        output = asyncio.run(calculator.execute(input_data))
        
        # Property: For the same gear, higher speeds should require higher cadence
        for gear_num in range(1, len(cassette_cogs) + 1):
            gear_entries = [e for e in output.cadence_table if e.gear_number == gear_num]
            gear_entries.sort(key=lambda x: x.speed_kph)
            
            for i in range(len(gear_entries) - 1):
                current_entry = gear_entries[i]
                next_entry = gear_entries[i + 1]
                
                assert current_entry.cadence_rpm < next_entry.cadence_rpm, (
                    f"Gear {gear_num}: cadence should increase with speed, but "
                    f"{current_entry.speed_kph} kph -> {current_entry.cadence_rpm:.1f} RPM and "
                    f"{next_entry.speed_kph} kph -> {next_entry.cadence_rpm:.1f} RPM"
                )
        
        # Property: For the same speed, easier gears (larger cogs, lower gear ratios) should require higher cadence
        for speed in target_speeds:
            speed_entries = [e for e in output.cadence_table if e.speed_kph == speed]
            speed_entries.sort(key=lambda x: x.gear_ratio, reverse=True)  # Sort by gear ratio, highest first
            
            for i in range(len(speed_entries) - 1):
                current_entry = speed_entries[i]
                next_entry = speed_entries[i + 1]
                
                # Lower gear ratio (easier gear) should require higher cadence for same speed
                assert current_entry.cadence_rpm < next_entry.cadence_rpm, (
                    f"Speed {speed} kph: lower gear ratio should require lower cadence, but "
                    f"ratio {current_entry.gear_ratio:.2f} -> {current_entry.cadence_rpm:.1f} RPM and "
                    f"ratio {next_entry.gear_ratio:.2f} -> {next_entry.cadence_rpm:.1f} RPM"
                )
    
    @given(valid_cadence_input())
    @settings(max_examples=50)
    def test_climbing_analysis_consistency(self, input_data):
        """
        Test that climbing analysis is consistent with cadence calculations.
        """
        import asyncio
        calculator = CadenceCalculator()
        output = asyncio.run(calculator.execute(input_data))
        
        climbing_analysis = output.climbing_gear_analysis
        
        # Verify climbing analysis uses the largest cog (easiest gear)
        expected_largest_cog = max(input_data.cassette_cogs)
        assert climbing_analysis["largest_cassette_cog"] == expected_largest_cog
        
        # Verify climbing gear ratio calculation
        expected_climbing_ratio = input_data.chainring_teeth / expected_largest_cog
        assert abs(climbing_analysis["lowest_gear_ratio"] - expected_climbing_ratio) < 0.001
        
        # Verify climbing speed calculation uses correct cadence
        climbing_cadence = input_data.climbing_cadence or input_data.optimal_cadence
        wheel_circumference = math.pi * input_data.wheel_diameter
        development = expected_climbing_ratio * wheel_circumference
        expected_climbing_speed = (climbing_cadence * development / 60) * 3.6
        
        actual_climbing_speed = climbing_analysis["climbing_speed_at_preferred_cadence_kph"]
        assert abs(actual_climbing_speed - expected_climbing_speed) < 0.1