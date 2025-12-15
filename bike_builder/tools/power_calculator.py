"""Power calculator tool for bike specifications."""

import math
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field, field_validator, ValidationInfo

from .base import BaseTool, ToolInput, ToolOutput


class PowerCalculatorInput(ToolInput):
    """Input schema for power calculations."""
    rider_weight: float = Field(..., description="Rider weight in kg", gt=0, le=200)
    bike_weight: float = Field(10.0, description="Bike weight in kg", gt=0, le=50)
    gradient: float = Field(0.0, description="Gradient as percentage", ge=-20, le=50)
    speed_kph: float = Field(..., description="Target speed in kph", gt=0, le=100)
    wind_speed: float = Field(0.0, description="Headwind speed in kph (negative for tailwind)", ge=-50, le=50)
    air_density: float = Field(1.225, description="Air density in kg/m³", gt=0, le=2.0)
    rolling_resistance: float = Field(0.005, description="Rolling resistance coefficient", gt=0, le=0.02)
    drag_coefficient: float = Field(0.9, description="Drag coefficient * frontal area (CdA)", gt=0, le=2.0)
    drivetrain_efficiency: float = Field(0.97, description="Drivetrain efficiency", gt=0.8, le=1.0)
    user_provided_power: Optional[float] = Field(None, description="User-provided power output in watts", gt=0, le=2000)

    @field_validator('gradient')
    @classmethod
    def validate_gradient(cls, v):
        """Ensure gradient is reasonable."""
        if v > 35:
            raise ValueError("Gradients above 35% are extremely rare and may not be realistic")
        return v

    @field_validator('speed_kph')
    @classmethod
    def validate_speed(cls, v, info: ValidationInfo):
        """Validate speed is reasonable for the gradient."""
        gradient = info.data.get('gradient', 0) if info.data else 0
        if gradient > 20 and v > 15:
            raise ValueError("Speed above 15 kph on gradients over 20% is unrealistic for most riders")
        return v


class PowerBreakdown(BaseModel):
    """Breakdown of power requirements by component."""
    gravitational_power: float = Field(..., description="Power to overcome gravity (climbing)")
    rolling_resistance_power: float = Field(..., description="Power to overcome rolling resistance")
    air_resistance_power: float = Field(..., description="Power to overcome air resistance")
    total_power_at_wheel: float = Field(..., description="Total power required at the wheel")
    drivetrain_losses: float = Field(..., description="Power lost in drivetrain")
    total_power_required: float = Field(..., description="Total power required from rider")


class PowerValidation(BaseModel):
    """Validation of power requirements against typical ranges."""
    is_extreme: bool = Field(..., description="Whether power requirement is extreme (>500W)")
    is_very_high: bool = Field(..., description="Whether power requirement is very high (>400W)")
    is_high: bool = Field(..., description="Whether power requirement is high (>300W)")
    is_moderate: bool = Field(..., description="Whether power requirement is moderate (200-300W)")
    is_low: bool = Field(..., description="Whether power requirement is low (<200W)")
    rider_category_estimate: str = Field(..., description="Estimated rider category based on power")
    sustainability_assessment: str = Field(..., description="Assessment of power sustainability")


class PowerCalculatorOutput(ToolOutput):
    """Output schema for power calculations."""
    power_breakdown: PowerBreakdown = Field(..., description="Detailed power breakdown")
    power_validation: PowerValidation = Field(..., description="Power requirement validation")
    effective_power: float = Field(..., description="Power to use for component selection (user-provided or calculated)")
    calculation_notes: List[str] = Field(default_factory=list, description="Additional calculation notes")
    recommendations: List[str] = Field(default_factory=list, description="Component selection recommendations")


class PowerCalculator(BaseTool[PowerCalculatorInput, PowerCalculatorOutput]):
    """Tool for calculating power requirements based on riding conditions."""
    
    @property
    def name(self) -> str:
        return "power_calculator"
    
    @property
    def description(self) -> str:
        return "Calculate power requirements based on rider weight, gradient, wind resistance, and target speed"
    
    async def execute(self, input_data: PowerCalculatorInput) -> PowerCalculatorOutput:
        """
        Calculate power requirements for the given riding conditions.
        
        Algorithm:
        1. Calculate gravitational power (climbing/descending)
        2. Calculate rolling resistance power
        3. Calculate air resistance power
        4. Sum components and account for drivetrain losses
        5. Validate against typical power ranges
        6. Generate component selection recommendations
        """
        notes = []
        
        # Convert units
        speed_ms = input_data.speed_kph / 3.6
        wind_speed_ms = input_data.wind_speed / 3.6
        total_weight = input_data.rider_weight + input_data.bike_weight
        gradient_radians = math.atan(input_data.gradient / 100)
        
        # Effective air speed (speed relative to air)
        effective_air_speed = speed_ms + wind_speed_ms  # Positive wind_speed = headwind
        
        # Calculate power components
        gravitational_power = self._calculate_gravitational_power(
            total_weight, gradient_radians, speed_ms
        )
        
        rolling_resistance_power = self._calculate_rolling_resistance_power(
            total_weight, gradient_radians, speed_ms, input_data.rolling_resistance
        )
        
        air_resistance_power = self._calculate_air_resistance_power(
            input_data.air_density, input_data.drag_coefficient, effective_air_speed, speed_ms
        )
        
        # Total power at wheel
        total_power_at_wheel = gravitational_power + rolling_resistance_power + air_resistance_power
        
        # Account for drivetrain losses
        drivetrain_losses = total_power_at_wheel * (1 - input_data.drivetrain_efficiency)
        total_power_required = total_power_at_wheel / input_data.drivetrain_efficiency
        
        # Create power breakdown
        power_breakdown = PowerBreakdown(
            gravitational_power=gravitational_power,
            rolling_resistance_power=rolling_resistance_power,
            air_resistance_power=air_resistance_power,
            total_power_at_wheel=total_power_at_wheel,
            drivetrain_losses=drivetrain_losses,
            total_power_required=total_power_required
        )
        
        # Validate power requirements
        power_validation = self._validate_power_requirements(total_power_required, input_data.gradient)
        
        # Determine effective power for component selection
        if input_data.user_provided_power is not None:
            effective_power = input_data.user_provided_power
            notes.append(
                f"Using user-provided power output ({effective_power:.0f}W) instead of "
                f"calculated requirement ({total_power_required:.0f}W)"
            )
            
            # Compare user power to calculated requirement
            power_difference = abs(effective_power - total_power_required)
            if power_difference > 50:
                if effective_power < total_power_required:
                    notes.append(
                        f"Warning: User power ({effective_power:.0f}W) is {power_difference:.0f}W "
                        f"below calculated requirement. Target speed may not be achievable."
                    )
                else:
                    notes.append(
                        f"User power ({effective_power:.0f}W) exceeds calculated requirement by "
                        f"{power_difference:.0f}W. Higher speeds may be possible."
                    )
        else:
            effective_power = total_power_required
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            power_breakdown, power_validation, effective_power, input_data
        )
        
        # Add calculation notes
        if input_data.wind_speed != 0:
            wind_type = "headwind" if input_data.wind_speed > 0 else "tailwind"
            notes.append(f"Calculation includes {abs(input_data.wind_speed):.1f} kph {wind_type}")
        
        if input_data.gradient > 15:
            notes.append(
                f"Steep gradient ({input_data.gradient:.1f}%) - power requirement is dominated by climbing"
            )
        elif input_data.gradient < -5:
            notes.append(
                f"Descending ({input_data.gradient:.1f}%) - negative power indicates braking may be needed"
            )
        
        return PowerCalculatorOutput(
            power_breakdown=power_breakdown,
            power_validation=power_validation,
            effective_power=effective_power,
            calculation_notes=notes,
            recommendations=recommendations
        )
    
    def _calculate_gravitational_power(self, total_weight: float, gradient_radians: float, speed_ms: float) -> float:
        """
        Calculate power required to overcome gravity.
        
        P_gravity = m * g * sin(θ) * v
        
        Args:
            total_weight: Combined rider and bike weight in kg
            gradient_radians: Gradient in radians
            speed_ms: Speed in m/s
            
        Returns:
            Gravitational power in watts (positive for climbing, negative for descending)
        """
        return total_weight * 9.81 * math.sin(gradient_radians) * speed_ms
    
    def _calculate_rolling_resistance_power(self, total_weight: float, gradient_radians: float, 
                                          speed_ms: float, rolling_resistance: float) -> float:
        """
        Calculate power required to overcome rolling resistance.
        
        P_rolling = m * g * cos(θ) * Crr * v
        
        Args:
            total_weight: Combined rider and bike weight in kg
            gradient_radians: Gradient in radians
            speed_ms: Speed in m/s
            rolling_resistance: Rolling resistance coefficient
            
        Returns:
            Rolling resistance power in watts
        """
        normal_force = total_weight * 9.81 * math.cos(gradient_radians)
        return normal_force * rolling_resistance * speed_ms
    
    def _calculate_air_resistance_power(self, air_density: float, drag_coefficient: float, 
                                      air_speed: float, ground_speed: float) -> float:
        """
        Calculate power required to overcome air resistance.
        
        P_air = 0.5 * ρ * CdA * v_air² * v_ground
        
        Args:
            air_density: Air density in kg/m³
            drag_coefficient: Drag coefficient * frontal area (CdA)
            air_speed: Speed relative to air in m/s
            ground_speed: Speed relative to ground in m/s
            
        Returns:
            Air resistance power in watts
        """
        if air_speed <= 0:
            # Tailwind stronger than ground speed - no air resistance
            return 0.0
        
        return 0.5 * air_density * drag_coefficient * (air_speed ** 2) * ground_speed
    
    def _validate_power_requirements(self, power_watts: float, gradient: float) -> PowerValidation:
        """
        Validate power requirements against typical cycling ranges.
        
        Args:
            power_watts: Required power in watts
            gradient: Gradient percentage
            
        Returns:
            Power validation with categorization and sustainability assessment
        """
        is_extreme = power_watts > 500
        is_very_high = power_watts > 400
        is_high = power_watts > 300
        is_moderate = 200 <= power_watts <= 300
        is_low = power_watts < 200
        
        # Estimate rider category based on power
        if power_watts > 400:
            rider_category = "Elite/Professional (400W+)"
        elif power_watts > 300:
            rider_category = "Competitive/Strong recreational (300-400W)"
        elif power_watts > 250:
            rider_category = "Recreational/Fitness (250-300W)"
        elif power_watts > 150:
            rider_category = "Casual/Beginner (150-250W)"
        else:
            rider_category = "Very light effort (<150W)"
        
        # Assess sustainability
        if is_extreme:
            if gradient > 10:
                sustainability = "Unsustainable for most riders - consider lower target speed or different route"
            else:
                sustainability = "Very demanding - sustainable only for elite riders for short periods"
        elif is_very_high:
            sustainability = "High intensity - sustainable for 20-60 minutes by trained riders"
        elif is_high:
            sustainability = "Moderate-high intensity - sustainable for 1-3 hours by fit riders"
        elif is_moderate:
            sustainability = "Moderate intensity - sustainable for several hours by recreational riders"
        else:
            sustainability = "Low intensity - sustainable for extended periods by most riders"
        
        return PowerValidation(
            is_extreme=is_extreme,
            is_very_high=is_very_high,
            is_high=is_high,
            is_moderate=is_moderate,
            is_low=is_low,
            rider_category_estimate=rider_category,
            sustainability_assessment=sustainability
        )
    
    def _generate_recommendations(self, power_breakdown: PowerBreakdown, 
                                power_validation: PowerValidation, effective_power: float,
                                input_data: PowerCalculatorInput) -> List[str]:
        """
        Generate component selection recommendations based on power analysis.
        
        Args:
            power_breakdown: Detailed power breakdown
            power_validation: Power validation results
            effective_power: Effective power for component selection
            input_data: Original input parameters
            
        Returns:
            List of recommendation strings
        """
        recommendations = []
        
        # Frame and drivetrain recommendations based on power
        if effective_power > 400:
            recommendations.append(
                "High power output detected - prioritize stiff frame materials (carbon fiber) "
                "and high-end drivetrain components for efficient power transfer"
            )
        elif effective_power > 300:
            recommendations.append(
                "Moderate-high power output - consider stiff frame and quality drivetrain "
                "components for good power transfer efficiency"
            )
        elif effective_power < 150:
            recommendations.append(
                "Lower power output - comfort and efficiency more important than stiffness. "
                "Consider endurance geometry and comfortable components"
            )
        
        # Wheel recommendations based on power and conditions
        if power_breakdown.air_resistance_power > power_breakdown.gravitational_power * 2:
            recommendations.append(
                "Air resistance is dominant - consider aerodynamic wheels and position optimization"
            )
        elif power_breakdown.gravitational_power > power_breakdown.air_resistance_power * 2:
            recommendations.append(
                "Climbing power is dominant - prioritize lightweight wheels and components"
            )
        
        # Gearing recommendations based on power and gradient
        if input_data.gradient > 15 and effective_power < 300:
            recommendations.append(
                "Steep climbing with moderate power - ensure adequate low gearing (consider compact "
                "or sub-compact chainrings with wide-range cassette)"
            )
        elif input_data.gradient < 5 and effective_power > 350:
            recommendations.append(
                "High power on flat terrain - consider larger chainrings for efficient high-speed riding"
            )
        
        # Sustainability warnings
        if power_validation.is_extreme:
            recommendations.append(
                "⚠️  Power requirement is extreme - consider reducing target speed, "
                "choosing easier routes, or accepting that this effort is only sustainable briefly"
            )
        elif power_validation.is_very_high and input_data.gradient > 10:
            recommendations.append(
                "High power requirement for climbing - ensure adequate nutrition and pacing strategy"
            )
        
        # Efficiency recommendations
        if power_breakdown.drivetrain_losses > 20:
            recommendations.append(
                "Significant drivetrain losses - ensure proper chain maintenance and "
                "consider high-quality drivetrain components"
            )
        
        return recommendations
    
    def validate_input(self, input_data: Dict[str, Any]) -> PowerCalculatorInput:
        """Validate and parse input data."""
        return PowerCalculatorInput(**input_data)