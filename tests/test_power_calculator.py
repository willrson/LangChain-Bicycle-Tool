"""Property-based tests for power calculator tool."""

import pytest
import math
from hypothesis import given, strategies as st, assume, settings
from hypothesis.strategies import composite

from bike_builder.tools.power_calculator import (
    PowerCalculator,
    PowerCalculatorInput,
    PowerCalculatorOutput
)


# Test data generators
@composite
def valid_power_input(draw):
    """Generate valid power calculator input."""
    rider_weight = draw(st.floats(min_value=40.0, max_value=150.0))
    bike_weight = draw(st.floats(min_value=6.0, max_value=20.0))
    gradient = draw(st.floats(min_value=-10.0, max_value=30.0))
    speed_kph = draw(st.floats(min_value=5.0, max_value=60.0))
    
    # Ensure speed is reasonable for gradient
    if gradient > 20:
        speed_kph = min(speed_kph, 15.0)
    elif gradient > 15:
        speed_kph = min(speed_kph, 25.0)
    
    wind_speed = draw(st.floats(min_value=-20.0, max_value=30.0))
    air_density = draw(st.floats(min_value=1.0, max_value=1.4))
    rolling_resistance = draw(st.floats(min_value=0.003, max_value=0.015))
    drag_coefficient = draw(st.floats(min_value=0.6, max_value=1.2))
    drivetrain_efficiency = draw(st.floats(min_value=0.90, max_value=0.98))
    
    user_provided_power = draw(st.one_of(
        st.none(),
        st.floats(min_value=100.0, max_value=600.0)
    ))
    
    return PowerCalculatorInput(
        rider_weight=rider_weight,
        bike_weight=bike_weight,
        gradient=gradient,
        speed_kph=speed_kph,
        wind_speed=wind_speed,
        air_density=air_density,
        rolling_resistance=rolling_resistance,
        drag_coefficient=drag_coefficient,
        drivetrain_efficiency=drivetrain_efficiency,
        user_provided_power=user_provided_power
    )


@composite
def user_power_precedence_input(draw):
    """Generate input specifically for testing user power precedence."""
    base_input = draw(valid_power_input())
    
    # Ensure user_provided_power is specified and different from calculated
    user_power = draw(st.floats(min_value=150.0, max_value=500.0))
    
    return PowerCalculatorInput(
        rider_weight=base_input.rider_weight,
        bike_weight=base_input.bike_weight,
        gradient=base_input.gradient,
        speed_kph=base_input.speed_kph,
        wind_speed=base_input.wind_speed,
        air_density=base_input.air_density,
        rolling_resistance=base_input.rolling_resistance,
        drag_coefficient=base_input.drag_coefficient,
        drivetrain_efficiency=base_input.drivetrain_efficiency,
        user_provided_power=user_power
    )


class TestPowerCalculator:
    """Property-based tests for power calculator."""
    
    @given(valid_power_input())
    @settings(max_examples=100)
    def test_property_20_power_calculation_completeness(self, input_data):
        """
        **Feature: tool-using-planner, Property 20: Power Calculation Completeness**
        **Validates: Requirements 5.2**
        
        For any power calculation, the result should account for rider weight, gradient, 
        wind resistance, and target speed.
        """
        # Execute the calculator
        import asyncio
        calculator = PowerCalculator()
        output = asyncio.run(calculator.execute(input_data))
        
        power_breakdown = output.power_breakdown
        
        # Verify all power components are calculated
        assert hasattr(power_breakdown, 'gravitational_power'), "Missing gravitational power component"
        assert hasattr(power_breakdown, 'rolling_resistance_power'), "Missing rolling resistance component"
        assert hasattr(power_breakdown, 'air_resistance_power'), "Missing air resistance component"
        assert hasattr(power_breakdown, 'total_power_at_wheel'), "Missing total power at wheel"
        assert hasattr(power_breakdown, 'drivetrain_losses'), "Missing drivetrain losses"
        assert hasattr(power_breakdown, 'total_power_required'), "Missing total power required"
        
        # Verify power components sum correctly
        calculated_total = (power_breakdown.gravitational_power + 
                          power_breakdown.rolling_resistance_power + 
                          power_breakdown.air_resistance_power)
        
        assert abs(calculated_total - power_breakdown.total_power_at_wheel) < 0.1, (
            f"Power components don't sum to total: "
            f"{power_breakdown.gravitational_power:.1f} + {power_breakdown.rolling_resistance_power:.1f} + "
            f"{power_breakdown.air_resistance_power:.1f} = {calculated_total:.1f}, "
            f"but total_power_at_wheel = {power_breakdown.total_power_at_wheel:.1f}"
        )
        
        # Verify drivetrain efficiency is applied correctly
        expected_total_power = power_breakdown.total_power_at_wheel / input_data.drivetrain_efficiency
        assert abs(expected_total_power - power_breakdown.total_power_required) < 0.1, (
            f"Drivetrain efficiency not applied correctly: "
            f"{power_breakdown.total_power_at_wheel:.1f} / {input_data.drivetrain_efficiency:.3f} = "
            f"{expected_total_power:.1f}, but got {power_breakdown.total_power_required:.1f}"
        )
        
        # Verify drivetrain losses calculation
        expected_losses = power_breakdown.total_power_at_wheel * (1 - input_data.drivetrain_efficiency)
        assert abs(expected_losses - power_breakdown.drivetrain_losses) < 0.1, (
            f"Drivetrain losses calculation incorrect: expected {expected_losses:.1f}, "
            f"got {power_breakdown.drivetrain_losses:.1f}"
        )
        
        # Verify gravitational power accounts for rider weight and gradient
        total_weight = input_data.rider_weight + input_data.bike_weight
        speed_ms = input_data.speed_kph / 3.6
        gradient_radians = math.atan(input_data.gradient / 100)
        
        expected_gravity_power = total_weight * 9.81 * math.sin(gradient_radians) * speed_ms
        assert abs(expected_gravity_power - power_breakdown.gravitational_power) < 0.1, (
            f"Gravitational power calculation incorrect: expected {expected_gravity_power:.1f}, "
            f"got {power_breakdown.gravitational_power:.1f}"
        )
        
        # Verify rolling resistance accounts for weight
        expected_rolling_power = (total_weight * 9.81 * math.cos(gradient_radians) * 
                                input_data.rolling_resistance * speed_ms)
        assert abs(expected_rolling_power - power_breakdown.rolling_resistance_power) < 0.1, (
            f"Rolling resistance power calculation incorrect: expected {expected_rolling_power:.1f}, "
            f"got {power_breakdown.rolling_resistance_power:.1f}"
        )
        
        # Verify air resistance accounts for wind and speed
        effective_air_speed = speed_ms + (input_data.wind_speed / 3.6)
        if effective_air_speed > 0:
            expected_air_power = (0.5 * input_data.air_density * input_data.drag_coefficient * 
                                 (effective_air_speed ** 2) * speed_ms)
        else:
            expected_air_power = 0.0
        
        assert abs(expected_air_power - power_breakdown.air_resistance_power) < 0.1, (
            f"Air resistance power calculation incorrect: expected {expected_air_power:.1f}, "
            f"got {power_breakdown.air_resistance_power:.1f}"
        )
    
    @given(user_power_precedence_input())
    @settings(max_examples=100)
    def test_property_22_user_power_precedence(self, input_data):
        """
        **Feature: tool-using-planner, Property 22: User Power Precedence**
        **Validates: Requirements 5.4**
        
        For any request where both user-provided power output and calculated power exist,
        the user-provided value should be used.
        """
        # Execute the calculator
        import asyncio
        calculator = PowerCalculator()
        output = asyncio.run(calculator.execute(input_data))
        
        # Verify that effective power equals user-provided power
        assert output.effective_power == input_data.user_provided_power, (
            f"Effective power {output.effective_power:.1f}W should equal user-provided power "
            f"{input_data.user_provided_power:.1f}W"
        )
        
        # Verify that calculated power is still computed (for comparison)
        calculated_power = output.power_breakdown.total_power_required
        # Note: calculated power can be negative when descending (braking power)
        assert calculated_power is not None, "Calculated power should still be computed for comparison"
        
        # Verify that a note is added about using user-provided power
        user_power_note_found = any(
            "user-provided power" in note.lower() for note in output.calculation_notes
        )
        assert user_power_note_found, (
            "Should include a note about using user-provided power instead of calculated power"
        )
        
        # If there's a significant difference, should include a warning note
        power_difference = abs(input_data.user_provided_power - calculated_power)
        if power_difference > 50:
            warning_note_found = any(
                "warning" in note.lower() or "exceeds" in note.lower() or "below" in note.lower()
                for note in output.calculation_notes
            )
            assert warning_note_found, (
                f"Should include a warning when user power ({input_data.user_provided_power:.0f}W) "
                f"differs significantly from calculated power ({calculated_power:.0f}W) by {power_difference:.0f}W"
            )
    
    def test_input_validation(self):
        """Test input validation for power calculator."""
        # Test invalid rider weight
        with pytest.raises(ValueError):
            PowerCalculatorInput(
                rider_weight=0.0,  # Zero weight not allowed
                speed_kph=25.0
            )
        
        # Test invalid gradient
        with pytest.raises(ValueError):
            PowerCalculatorInput(
                rider_weight=70.0,
                gradient=60.0,  # Too steep
                speed_kph=25.0
            )
        
        # Test invalid speed for steep gradient
        with pytest.raises(ValueError):
            PowerCalculatorInput(
                rider_weight=70.0,
                gradient=25.0,  # Very steep
                speed_kph=30.0  # Too fast for this gradient
            )
        
        # Test invalid speed
        with pytest.raises(ValueError):
            PowerCalculatorInput(
                rider_weight=70.0,
                speed_kph=0.0  # Zero speed not allowed
            )
    
    @given(
        st.floats(min_value=50.0, max_value=120.0),  # total weight
        st.floats(min_value=0.0, max_value=25.0),    # gradient
        st.floats(min_value=10.0, max_value=40.0),   # speed
        st.floats(min_value=0.92, max_value=0.98)    # efficiency
    )
    @settings(max_examples=50)
    def test_power_calculation_mathematical_properties(self, total_weight, gradient, speed_kph, efficiency):
        """
        Test mathematical properties of power calculations.
        
        Verifies that power calculations follow expected physical relationships.
        """
        # Skip invalid combinations: speed > 15 kph on gradients > 20%
        assume(not (gradient > 20.0 and speed_kph > 15.0))
        
        input_data = PowerCalculatorInput(
            rider_weight=total_weight - 10.0,  # Assume 10kg bike
            bike_weight=10.0,
            gradient=gradient,
            speed_kph=speed_kph,
            drivetrain_efficiency=efficiency
        )
        
        import asyncio
        calculator = PowerCalculator()
        output = asyncio.run(calculator.execute(input_data))
        power_breakdown = output.power_breakdown
        
        # Property: Steeper gradients should require more power (for positive gradients)
        if gradient > 0.01:  # Use a reasonable threshold to avoid floating point precision issues
            assert power_breakdown.gravitational_power > 0, (
                f"Positive gradient {gradient:.1f}% should require positive gravitational power"
            )
        elif gradient < 0:
            assert power_breakdown.gravitational_power < 0, (
                f"Negative gradient {gradient:.1f}% should give negative gravitational power (descending)"
            )
        
        # Property: Rolling resistance should always be positive (opposes motion)
        assert power_breakdown.rolling_resistance_power >= 0, (
            "Rolling resistance power should always be non-negative"
        )
        
        # Property: Air resistance should be non-negative (no tailwind in this test)
        assert power_breakdown.air_resistance_power >= 0, (
            "Air resistance power should be non-negative with no wind"
        )
        
        # Property: Total power should increase with drivetrain losses
        assert power_breakdown.total_power_required > power_breakdown.total_power_at_wheel, (
            "Total required power should be greater than power at wheel due to drivetrain losses"
        )
        
        # Property: Drivetrain losses should be reasonable percentage
        loss_percentage = power_breakdown.drivetrain_losses / power_breakdown.total_power_required
        expected_loss_percentage = 1 - efficiency
        assert abs(loss_percentage - expected_loss_percentage) < 0.01, (
            f"Drivetrain loss percentage {loss_percentage:.1%} should match "
            f"expected {expected_loss_percentage:.1%}"
        )
    
    @given(valid_power_input())
    @settings(max_examples=50)
    def test_power_validation_consistency(self, input_data):
        """
        Test that power validation is consistent with calculated values.
        """
        import asyncio
        calculator = PowerCalculator()
        output = asyncio.run(calculator.execute(input_data))
        
        power_validation = output.power_validation
        effective_power = output.effective_power
        
        # Verify power categorization is consistent with implementation logic
        # Note: Power validation is based on calculated power requirements, not user-provided power
        calculated_power = output.power_breakdown.total_power_required
        
        # Test extreme threshold
        if calculated_power > 500:
            assert power_validation.is_extreme, f"Calculated power {calculated_power:.0f}W should be marked as extreme"
        else:
            assert not power_validation.is_extreme, f"Calculated power {calculated_power:.0f}W should not be marked as extreme"
        
        # Test very high threshold
        if calculated_power > 400:
            assert power_validation.is_very_high, f"Calculated power {calculated_power:.0f}W should be marked as very high"
        else:
            assert not power_validation.is_very_high, f"Calculated power {calculated_power:.0f}W should not be marked as very high"
        
        # Test high threshold
        if calculated_power > 300:
            assert power_validation.is_high, f"Calculated power {calculated_power:.0f}W should be marked as high"
        else:
            assert not power_validation.is_high, f"Calculated power {calculated_power:.0f}W should not be marked as high"
        
        # Test moderate range (200-300W inclusive)
        if 200 <= calculated_power <= 300:
            assert power_validation.is_moderate, f"Calculated power {calculated_power:.0f}W should be marked as moderate"
        else:
            assert not power_validation.is_moderate, f"Calculated power {calculated_power:.0f}W should not be marked as moderate"
        
        # Test low threshold
        if calculated_power < 200:
            assert power_validation.is_low, f"Calculated power {calculated_power:.0f}W should be marked as low"
        else:
            assert not power_validation.is_low, f"Power {effective_power:.0f}W should not be marked as low"
        
        # Verify rider category estimate is reasonable
        assert power_validation.rider_category_estimate, "Rider category estimate should not be empty"
        
        # Verify sustainability assessment exists
        assert power_validation.sustainability_assessment, "Sustainability assessment should not be empty"
        
        # Verify extreme power gets appropriate sustainability warning
        if power_validation.is_extreme:
            assert ("unsustainable" in power_validation.sustainability_assessment.lower() or
                   "elite" in power_validation.sustainability_assessment.lower()), (
                f"Extreme power should have appropriate sustainability warning, got: "
                f"{power_validation.sustainability_assessment}"
            )
    
    @given(
        st.floats(min_value=-15.0, max_value=25.0),  # gradient
        st.floats(min_value=10.0, max_value=40.0),   # speed
        st.floats(min_value=-20.0, max_value=30.0)   # wind speed
    )
    @settings(max_examples=50)
    def test_wind_and_gradient_effects(self, gradient, speed_kph, wind_speed):
        """
        Test that wind and gradient effects are calculated correctly.
        """
        # Ensure speed is reasonable for gradient
        if gradient > 20:
            assume(speed_kph <= 15.0)
        elif gradient > 15:
            assume(speed_kph <= 25.0)
        
        input_data = PowerCalculatorInput(
            rider_weight=70.0,
            gradient=gradient,
            speed_kph=speed_kph,
            wind_speed=wind_speed
        )
        
        import asyncio
        calculator = PowerCalculator()
        output = asyncio.run(calculator.execute(input_data))
        power_breakdown = output.power_breakdown
        
        # Test wind effect on air resistance
        speed_ms = speed_kph / 3.6
        wind_speed_ms = wind_speed / 3.6
        effective_air_speed = speed_ms + wind_speed_ms
        
        if effective_air_speed <= 0:
            # Strong tailwind - no air resistance
            assert power_breakdown.air_resistance_power == 0.0, (
                f"Strong tailwind should result in zero air resistance power"
            )
        else:
            # Headwind or weak tailwind - positive air resistance
            assert power_breakdown.air_resistance_power >= 0, (
                f"Air resistance power should be non-negative with effective air speed {effective_air_speed:.1f} m/s"
            )
        
        # Test gradient effect on gravitational power
        if gradient > 0:
            assert power_breakdown.gravitational_power > 0, (
                f"Climbing (gradient {gradient:.1f}%) should require positive gravitational power"
            )
        elif gradient < 0:
            assert power_breakdown.gravitational_power < 0, (
                f"Descending (gradient {gradient:.1f}%) should give negative gravitational power"
            )
        else:
            assert abs(power_breakdown.gravitational_power) < 0.1, (
                f"Flat terrain should have near-zero gravitational power"
            )