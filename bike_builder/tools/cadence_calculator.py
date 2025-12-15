"""Cadence calculator tool for bike specifications."""

import math
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, field_validator, ValidationInfo

from .base import BaseTool, ToolInput, ToolOutput


class CadenceCalculatorInput(ToolInput):
    """Input schema for cadence calculations."""
    wheel_diameter: float = Field(0.7, description="Wheel diameter in meters", gt=0, le=1.0)
    chainring_teeth: int = Field(..., description="Chainring size in teeth", ge=20, le=60)
    cassette_cogs: List[int] = Field(..., description="Cassette cog sizes in teeth")
    target_speeds: List[float] = Field(..., description="Target speeds in kph")
    optimal_cadence: Optional[int] = Field(80, description="User's optimal cadence in RPM", ge=30, le=150)
    climbing_cadence: Optional[int] = Field(None, description="User's climbing cadence in RPM", ge=30, le=150)
    cadence_range_min: int = Field(70, description="Minimum preferred cadence", ge=30, le=150)
    cadence_range_max: int = Field(100, description="Maximum preferred cadence", ge=30, le=150)

    @field_validator('cassette_cogs')
    @classmethod
    def validate_cassette_cogs(cls, v):
        """Ensure cassette cogs are valid and sorted."""
        if not v:
            raise ValueError("Cassette cogs cannot be empty")
        
        for cog in v:
            if not isinstance(cog, int) or cog < 8 or cog > 60:
                raise ValueError("Cassette cogs must be integers between 8 and 60 teeth")
        
        return sorted(v)

    @field_validator('target_speeds')
    @classmethod
    def validate_target_speeds(cls, v):
        """Ensure target speeds are valid."""
        if not v:
            raise ValueError("Target speeds cannot be empty")
        
        for speed in v:
            if speed <= 0 or speed > 100:
                raise ValueError("Target speeds must be between 0 and 100 kph")
        
        return sorted(v)

    @field_validator('cadence_range_max')
    @classmethod
    def validate_cadence_range(cls, v, info: ValidationInfo):
        """Ensure cadence range is valid."""
        if info.data and 'cadence_range_min' in info.data and v <= info.data['cadence_range_min']:
            raise ValueError("Maximum cadence must be greater than minimum cadence")
        return v

    @field_validator('climbing_cadence')
    @classmethod
    def set_climbing_cadence_default(cls, v, info: ValidationInfo):
        """Set climbing cadence to optimal cadence if not specified."""
        if v is None and info.data and 'optimal_cadence' in info.data:
            return info.data['optimal_cadence']
        return v


class CadenceEntry(BaseModel):
    """Individual cadence table entry."""
    gear_number: int = Field(..., description="Gear number (1 = easiest)")
    chainring_teeth: int = Field(..., description="Chainring teeth")
    cassette_teeth: int = Field(..., description="Cassette teeth")
    gear_ratio: float = Field(..., description="Gear ratio")
    speed_kph: float = Field(..., description="Speed in kph")
    cadence_rpm: float = Field(..., description="Cadence in RPM")
    in_preferred_range: bool = Field(..., description="Whether cadence is in user's preferred range")
    is_optimal_gear: bool = Field(..., description="Whether this is the optimal gear for this speed")


class GearSummary(BaseModel):
    """Summary information for a gear."""
    gear_number: int = Field(..., description="Gear number (1 = easiest)")
    chainring_teeth: int = Field(..., description="Chainring teeth")
    cassette_teeth: int = Field(..., description="Cassette teeth")
    gear_ratio: float = Field(..., description="Gear ratio")
    development: float = Field(..., description="Gear development in meters")
    usable_speed_range: Dict[str, float] = Field(..., description="Speed range where cadence is in preferred range")
    recommended_use: str = Field(..., description="Recommended use case for this gear")


class CadenceCalculatorOutput(ToolOutput):
    """Output schema for cadence calculations."""
    cadence_table: List[CadenceEntry] = Field(..., description="Complete cadence table")
    gear_summaries: List[GearSummary] = Field(..., description="Summary of each gear")
    optimal_gears_by_speed: Dict[str, int] = Field(..., description="Optimal gear number for each target speed")
    climbing_gear_analysis: Dict[str, Any] = Field(..., description="Analysis of climbing gear suitability")
    coverage_analysis: Dict[str, Any] = Field(..., description="Analysis of cadence range coverage")
    recommendations: List[str] = Field(default_factory=list, description="Gearing recommendations")


class CadenceCalculator(BaseTool[CadenceCalculatorInput, CadenceCalculatorOutput]):
    """Tool for calculating cadence across speed ranges and gear combinations."""
    
    @property
    def name(self) -> str:
        return "cadence_calculator"
    
    @property
    def description(self) -> str:
        return "Calculate cadence tables showing RPM for each gear at different speeds, with preferred range highlighting"
    
    async def execute(self, input_data: CadenceCalculatorInput) -> CadenceCalculatorOutput:
        """
        Calculate comprehensive cadence information.
        
        Algorithm:
        1. Calculate cadence for each gear at each target speed
        2. Identify optimal gears for each speed (closest to user's optimal cadence)
        3. Analyze climbing gear suitability
        4. Assess coverage of user's preferred cadence range
        5. Generate recommendations for gearing improvements
        """
        wheel_circumference = math.pi * input_data.wheel_diameter
        
        # Generate complete cadence table
        cadence_table = []
        gear_summaries = []
        
        for i, cassette_teeth in enumerate(input_data.cassette_cogs):
            gear_number = i + 1
            gear_ratio = input_data.chainring_teeth / cassette_teeth
            development = gear_ratio * wheel_circumference
            
            # Calculate cadence for each target speed
            gear_entries = []
            usable_speeds = []
            
            for speed_kph in input_data.target_speeds:
                speed_ms = speed_kph / 3.6
                cadence_rpm = (speed_ms * 60) / development
                
                in_preferred_range = (
                    input_data.cadence_range_min <= cadence_rpm <= input_data.cadence_range_max
                )
                
                if in_preferred_range:
                    usable_speeds.append(speed_kph)
                
                entry = CadenceEntry(
                    gear_number=gear_number,
                    chainring_teeth=input_data.chainring_teeth,
                    cassette_teeth=cassette_teeth,
                    gear_ratio=gear_ratio,
                    speed_kph=speed_kph,
                    cadence_rpm=cadence_rpm,
                    in_preferred_range=in_preferred_range,
                    is_optimal_gear=False  # Will be set later
                )
                
                cadence_table.append(entry)
                gear_entries.append(entry)
            
            # Create gear summary
            usable_range = {
                "min_speed": min(usable_speeds) if usable_speeds else 0,
                "max_speed": max(usable_speeds) if usable_speeds else 0,
                "speed_count": len(usable_speeds)
            }
            
            recommended_use = self._determine_gear_use_case(
                gear_ratio, development, usable_range, len(input_data.cassette_cogs)
            )
            
            gear_summary = GearSummary(
                gear_number=gear_number,
                chainring_teeth=input_data.chainring_teeth,
                cassette_teeth=cassette_teeth,
                gear_ratio=gear_ratio,
                development=development,
                usable_speed_range=usable_range,
                recommended_use=recommended_use
            )
            
            gear_summaries.append(gear_summary)
        
        # Find optimal gear for each speed
        optimal_gears_by_speed = {}
        for speed_kph in input_data.target_speeds:
            optimal_gear = self._find_optimal_gear_for_speed(
                cadence_table, speed_kph, input_data.optimal_cadence
            )
            optimal_gears_by_speed[str(speed_kph)] = optimal_gear
            
            # Mark optimal gears in cadence table
            for entry in cadence_table:
                if entry.speed_kph == speed_kph and entry.gear_number == optimal_gear:
                    entry.is_optimal_gear = True
        
        # Analyze climbing gear suitability
        climbing_analysis = self._analyze_climbing_gear(
            input_data.cassette_cogs, input_data.chainring_teeth, 
            input_data.climbing_cadence, wheel_circumference
        )
        
        # Analyze cadence range coverage
        coverage_analysis = self._analyze_cadence_coverage(
            cadence_table, input_data.target_speeds, 
            input_data.cadence_range_min, input_data.cadence_range_max
        )
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            gear_summaries, climbing_analysis, coverage_analysis, input_data
        )
        
        return CadenceCalculatorOutput(
            cadence_table=cadence_table,
            gear_summaries=gear_summaries,
            optimal_gears_by_speed=optimal_gears_by_speed,
            climbing_gear_analysis=climbing_analysis,
            coverage_analysis=coverage_analysis,
            recommendations=recommendations
        )
    
    def _determine_gear_use_case(self, gear_ratio: float, development: float, 
                                usable_range: Dict[str, float], total_gears: int) -> str:
        """
        Determine the recommended use case for a gear based on its characteristics.
        
        Args:
            gear_ratio: Gear ratio (chainring/cassette)
            development: Gear development in meters
            usable_range: Speed range where cadence is in preferred range
            total_gears: Total number of gears available
            
        Returns:
            Recommended use case description
        """
        if gear_ratio < 1.5:
            return "Steep climbing, very low speeds"
        elif gear_ratio < 2.0:
            return "Moderate climbing, hills"
        elif gear_ratio < 2.5:
            return "Rolling terrain, moderate speeds"
        elif gear_ratio < 3.0:
            return "Flat roads, higher speeds"
        elif gear_ratio < 3.5:
            return "Fast riding, tailwinds"
        else:
            return "Sprinting, maximum speed"
    
    def _find_optimal_gear_for_speed(self, cadence_table: List[CadenceEntry], 
                                   target_speed: float, optimal_cadence: int) -> int:
        """
        Find the gear that produces cadence closest to the user's optimal cadence.
        
        Args:
            cadence_table: Complete cadence table
            target_speed: Target speed in kph
            optimal_cadence: User's optimal cadence in RPM
            
        Returns:
            Gear number (1-based) that is optimal for the target speed
        """
        speed_entries = [entry for entry in cadence_table if entry.speed_kph == target_speed]
        
        if not speed_entries:
            return 1
        
        # Find gear with cadence closest to optimal
        best_gear = min(
            speed_entries,
            key=lambda entry: abs(entry.cadence_rpm - optimal_cadence)
        )
        
        return best_gear.gear_number
    
    def _analyze_climbing_gear(self, cassette_cogs: List[int], chainring_teeth: int,
                             climbing_cadence: int, wheel_circumference: float) -> Dict[str, Any]:
        """
        Analyze the suitability of the lowest gear for climbing.
        
        Args:
            cassette_cogs: List of cassette cog sizes
            chainring_teeth: Chainring size
            climbing_cadence: User's preferred climbing cadence
            wheel_circumference: Wheel circumference in meters
            
        Returns:
            Dictionary with climbing gear analysis
        """
        largest_cog = max(cassette_cogs)
        lowest_gear_ratio = chainring_teeth / largest_cog
        development = lowest_gear_ratio * wheel_circumference
        
        # Calculate climbing speed at preferred climbing cadence
        if climbing_cadence is None:
            climbing_cadence = 70  # Default climbing cadence
        climbing_speed_ms = (climbing_cadence * development) / 60
        climbing_speed_kph = climbing_speed_ms * 3.6
        
        # Analyze suitability for different gradients
        gradient_analysis = {}
        for gradient in [5, 10, 15, 20, 25]:
            # Estimate sustainable climbing speed for gradient
            # This is a rough approximation - actual speed depends on power, weight, etc.
            estimated_speed = max(5, 15 - (gradient * 0.4))  # Very rough estimate
            
            required_cadence = (estimated_speed / 3.6 * 60) / development
            
            gradient_analysis[f"{gradient}%"] = {
                "estimated_climbing_speed_kph": estimated_speed,
                "required_cadence_rpm": required_cadence,
                "cadence_reasonable": 40 <= required_cadence <= 120
            }
        
        return {
            "lowest_gear_ratio": lowest_gear_ratio,
            "largest_cassette_cog": largest_cog,
            "climbing_speed_at_preferred_cadence_kph": climbing_speed_kph,
            "gradient_suitability": gradient_analysis,
            "overall_climbing_suitability": self._assess_climbing_suitability(gradient_analysis)
        }
    
    def _assess_climbing_suitability(self, gradient_analysis: Dict[str, Dict[str, Any]]) -> str:
        """
        Assess overall climbing suitability based on gradient analysis.
        
        Args:
            gradient_analysis: Analysis of cadence requirements for different gradients
            
        Returns:
            Overall suitability assessment
        """
        reasonable_gradients = [
            gradient for gradient, data in gradient_analysis.items()
            if data["cadence_reasonable"]
        ]
        
        if len(reasonable_gradients) >= 4:
            return "Excellent - suitable for steep climbing"
        elif len(reasonable_gradients) >= 3:
            return "Good - suitable for moderate climbing"
        elif len(reasonable_gradients) >= 2:
            return "Fair - suitable for gentle hills only"
        else:
            return "Poor - may struggle on significant climbs"
    
    def _analyze_cadence_coverage(self, cadence_table: List[CadenceEntry], 
                                target_speeds: List[float], min_cadence: int, 
                                max_cadence: int) -> Dict[str, Any]:
        """
        Analyze how well the gearing covers the user's preferred cadence range.
        
        Args:
            cadence_table: Complete cadence table
            target_speeds: Target speeds to analyze
            min_cadence: Minimum preferred cadence
            max_cadence: Maximum preferred cadence
            
        Returns:
            Dictionary with coverage analysis
        """
        coverage_by_speed = {}
        total_coverage = 0
        
        for speed in target_speeds:
            speed_entries = [entry for entry in cadence_table if entry.speed_kph == speed]
            in_range_count = sum(1 for entry in speed_entries if entry.in_preferred_range)
            
            coverage_percentage = (in_range_count / len(speed_entries)) * 100 if speed_entries else 0
            
            coverage_by_speed[str(speed)] = {
                "total_gears": len(speed_entries),
                "gears_in_range": in_range_count,
                "coverage_percentage": coverage_percentage
            }
            
            total_coverage += coverage_percentage
        
        average_coverage = total_coverage / len(target_speeds) if target_speeds else 0
        
        # Find gaps in coverage
        gaps = []
        for speed in target_speeds:
            if coverage_by_speed[str(speed)]["coverage_percentage"] < 50:
                gaps.append(f"{speed} kph ({coverage_by_speed[str(speed)]['coverage_percentage']:.0f}% coverage)")
        
        return {
            "coverage_by_speed": coverage_by_speed,
            "average_coverage_percentage": average_coverage,
            "coverage_quality": self._assess_coverage_quality(average_coverage),
            "coverage_gaps": gaps
        }
    
    def _assess_coverage_quality(self, average_coverage: float) -> str:
        """
        Assess the quality of cadence range coverage.
        
        Args:
            average_coverage: Average coverage percentage across all speeds
            
        Returns:
            Coverage quality assessment
        """
        if average_coverage >= 80:
            return "Excellent"
        elif average_coverage >= 60:
            return "Good"
        elif average_coverage >= 40:
            return "Fair"
        else:
            return "Poor"
    
    def _generate_recommendations(self, gear_summaries: List[GearSummary],
                                climbing_analysis: Dict[str, Any],
                                coverage_analysis: Dict[str, Any],
                                input_data: CadenceCalculatorInput) -> List[str]:
        """
        Generate recommendations for improving the gearing setup.
        
        Args:
            gear_summaries: Summary of each gear
            climbing_analysis: Climbing gear analysis
            coverage_analysis: Cadence coverage analysis
            input_data: Original input parameters
            
        Returns:
            List of recommendation strings
        """
        recommendations = []
        
        # Check climbing gear adequacy
        climbing_suitability = climbing_analysis["overall_climbing_suitability"]
        if "Poor" in climbing_suitability or "Fair" in climbing_suitability:
            largest_cog = climbing_analysis["largest_cassette_cog"]
            recommendations.append(
                f"Consider a cassette with a larger climbing gear (current: {largest_cog}T). "
                f"A cassette with 36T+ would improve climbing performance."
            )
        
        # Check cadence coverage
        average_coverage = coverage_analysis["average_coverage_percentage"]
        if average_coverage < 60:
            recommendations.append(
                f"Cadence coverage is {average_coverage:.0f}% - consider a cassette with "
                f"more evenly spaced gears or adjust your preferred cadence range."
            )
        
        # Check for gaps in coverage
        gaps = coverage_analysis["coverage_gaps"]
        if gaps:
            recommendations.append(
                f"Limited gear options at: {', '.join(gaps)}. "
                f"Consider a different cassette or chainring size."
            )
        
        # Check gear distribution
        usable_gears = sum(1 for gear in gear_summaries if gear.usable_speed_range["speed_count"] > 0)
        total_gears = len(gear_summaries)
        
        if usable_gears < total_gears * 0.7:
            recommendations.append(
                f"Only {usable_gears}/{total_gears} gears are useful in your preferred cadence range. "
                f"Consider adjusting chainring size or cadence preferences."
            )
        
        # Provide positive feedback if setup is good
        if not recommendations:
            recommendations.append(
                "Your gearing setup provides good cadence coverage across your target speeds. "
                "The gear ratios are well-suited to your riding preferences."
            )
        
        return recommendations
    
    def validate_input(self, input_data: Dict[str, Any]) -> CadenceCalculatorInput:
        """Validate and parse input data."""
        return CadenceCalculatorInput(**input_data)