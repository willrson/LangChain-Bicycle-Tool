"""Gearing calculator tool for bike specifications."""

import math
from typing import List, Optional, Dict, Any, Tuple
from pydantic import BaseModel, Field, field_validator, ValidationInfo

from .base import BaseTool, ToolInput, ToolOutput
from ..database.base import ComponentRepository
from ..config import config


class GearingCalculatorInput(ToolInput):
    """Input schema for gearing calculations."""
    peak_gradient: float = Field(..., description="Peak gradient as percentage", ge=0, le=100)
    rider_weight: float = Field(..., description="Rider weight in kg", gt=0, le=200)
    power_output: float = Field(..., description="Rider power output in watts", gt=0, le=2000)
    optimal_cadence: Optional[int] = Field(80, description="Optimal cadence in RPM", ge=30, le=150)
    climbing_cadence: Optional[int] = Field(None, description="Climbing cadence in RPM", ge=30, le=150)
    wheel_diameter: float = Field(0.7, description="Wheel diameter in meters", gt=0, le=1.0)
    target_speed: float = Field(15.0, description="Target climbing speed in kph", gt=0, le=50)
    bike_weight: float = Field(10.0, description="Bike weight in kg", gt=0, le=50)

    @field_validator('climbing_cadence')
    @classmethod
    def validate_climbing_cadence(cls, v, info: ValidationInfo):
        """Set climbing cadence to optimal cadence if not specified."""
        if v is None and info.data and 'optimal_cadence' in info.data:
            return info.data['optimal_cadence']
        return v


class GearRatio(BaseModel):
    """Individual gear ratio with metadata."""
    chainring_teeth: int = Field(..., description="Number of chainring teeth")
    cassette_teeth: int = Field(..., description="Number of cassette teeth")
    ratio: float = Field(..., description="Gear ratio (chainring/cassette)")
    development: float = Field(..., description="Gear development in meters")
    cadence_at_target_speed: float = Field(..., description="Cadence at target speed in RPM")


class CassetteRecommendation(BaseModel):
    """Cassette recommendation with compatibility info."""
    component_id: str = Field(..., description="Component ID")
    name: str = Field(..., description="Cassette name")
    manufacturer: str = Field(..., description="Manufacturer")
    teeth_range: str = Field(..., description="Teeth range (e.g., '11-36T')")
    cogs: List[int] = Field(..., description="Individual cog sizes")
    largest_cog: int = Field(..., description="Largest cog size")
    smallest_cog: int = Field(..., description="Smallest cog size")
    gear_spacing_score: float = Field(..., description="Gear spacing quality score 0.0-1.0")
    meets_climbing_requirement: bool = Field(..., description="Whether it meets climbing gear requirement")
    climbing_gear_ratio: Optional[float] = Field(None, description="Lowest gear ratio available")


class GearingCalculatorOutput(ToolOutput):
    """Output schema for gearing calculations."""
    required_climbing_ratio: float = Field(..., description="Required gear ratio for climbing")
    recommended_cassettes: List[CassetteRecommendation] = Field(..., description="Recommended cassettes")
    gear_ratios: List[GearRatio] = Field(..., description="Available gear ratios")
    chainring_size: int = Field(..., description="Recommended chainring size")
    calculation_notes: List[str] = Field(default_factory=list, description="Additional calculation notes")


class GearingCalculator(BaseTool[GearingCalculatorInput, GearingCalculatorOutput]):
    """Tool for calculating optimal gearing based on peak gradient and rider characteristics."""
    
    def __init__(self):
        self.repository = ComponentRepository(config.database)
    
    @property
    def name(self) -> str:
        return "gearing_calculator"
    
    @property
    def description(self) -> str:
        return "Calculate optimal gearing ratios based on peak gradient, rider weight, power output, and cadence preferences"
    
    async def execute(self, input_data: GearingCalculatorInput) -> GearingCalculatorOutput:
        """
        Calculate optimal gearing for the given parameters.
        
        Algorithm:
        1. Calculate required power to climb at target speed
        2. Determine required gear ratio to maintain climbing cadence
        3. Find suitable cassettes that provide the required ratio
        4. Rank cassettes by gear spacing quality
        5. Generate gear ratio table for recommended setup
        """
        try:
            await self.repository.initialize()
        except Exception as e:
            # Database connection failed, use fallback calculations
            notes = [f"Database unavailable, using fallback calculations: {str(e)}"]
            return self._calculate_fallback_gearing(input_data, notes)
        
        notes = []
        
        # Calculate required climbing power
        climbing_power = self._calculate_climbing_power(
            input_data.rider_weight + input_data.bike_weight,
            input_data.peak_gradient,
            input_data.target_speed
        )
        
        if climbing_power > input_data.power_output * 1.1:  # Allow 10% margin
            notes.append(
                f"Warning: Calculated climbing power ({climbing_power:.0f}W) exceeds "
                f"rider power output ({input_data.power_output:.0f}W). "
                f"Consider reducing target climbing speed or accepting lower cadence."
            )
        
        # Calculate required gear ratio for climbing
        climbing_cadence = input_data.climbing_cadence or input_data.optimal_cadence
        required_ratio = self._calculate_required_gear_ratio(
            input_data.target_speed,
            climbing_cadence,
            input_data.wheel_diameter
        )
        
        # Determine optimal chainring size based on riding style and power
        chainring_size = self._determine_chainring_size(input_data.power_output, required_ratio)
        
        # Find suitable cassettes
        cassettes = await self._find_suitable_cassettes(required_ratio, chainring_size)
        
        if not cassettes:
            notes.append(
                f"No cassettes found that provide the required gear ratio of {required_ratio:.2f}. "
                f"Consider a smaller chainring or accept a slightly higher climbing cadence."
            )
            # Fallback: find cassettes with largest available cogs
            cassettes = await self._find_fallback_cassettes(chainring_size)
        
        # Generate gear ratios for the best cassette
        gear_ratios = []
        if cassettes:
            best_cassette = cassettes[0]
            gear_ratios = self._generate_gear_ratios(
                chainring_size,
                best_cassette.cogs,
                input_data.wheel_diameter,
                input_data.target_speed
            )
        
        return GearingCalculatorOutput(
            required_climbing_ratio=required_ratio,
            recommended_cassettes=cassettes,
            gear_ratios=gear_ratios,
            chainring_size=chainring_size,
            calculation_notes=notes
        )
    
    def _calculate_climbing_power(self, total_weight: float, gradient: float, speed_kph: float) -> float:
        """
        Calculate power required to climb at given speed.
        
        Uses simplified climbing power formula:
        P = (m * g * sin(θ) * v) + rolling_resistance + air_resistance
        
        Args:
            total_weight: Combined rider and bike weight in kg
            gradient: Gradient as percentage
            speed_kph: Speed in km/h
            
        Returns:
            Required power in watts
        """
        speed_ms = speed_kph / 3.6  # Convert to m/s
        gradient_radians = math.atan(gradient / 100)
        
        # Gravitational power (dominant factor in climbing)
        gravity_power = total_weight * 9.81 * math.sin(gradient_radians) * speed_ms
        
        # Rolling resistance (Crr ≈ 0.005 for road tires)
        rolling_resistance = total_weight * 9.81 * math.cos(gradient_radians) * 0.005 * speed_ms
        
        # Air resistance (simplified, assumes upright position)
        # P_air = 0.5 * ρ * Cd * A * v³
        # Using typical values: ρ=1.225 kg/m³, Cd*A≈0.4 m²
        air_resistance = 0.5 * 1.225 * 0.4 * (speed_ms ** 3)
        
        total_power = gravity_power + rolling_resistance + air_resistance
        
        # Add 10% for drivetrain losses
        return total_power * 1.1
    
    def _calculate_required_gear_ratio(self, speed_kph: float, cadence_rpm: int, wheel_diameter: float) -> float:
        """
        Calculate the gear ratio needed to achieve target speed at target cadence.
        
        Formula: ratio = (speed * 60) / (cadence * wheel_circumference * 3.6)
        
        Args:
            speed_kph: Target speed in km/h
            cadence_rpm: Target cadence in RPM
            wheel_diameter: Wheel diameter in meters
            
        Returns:
            Required gear ratio (chainring teeth / cassette teeth)
        """
        wheel_circumference = math.pi * wheel_diameter
        speed_ms = speed_kph / 3.6
        
        # Distance per pedal revolution at target cadence
        distance_per_rev = speed_ms * 60 / cadence_rpm
        
        # Gear ratio = distance per crank revolution / wheel circumference
        gear_ratio = distance_per_rev / wheel_circumference
        
        return gear_ratio
    
    def _calculate_required_climbing_ratio(self, gradient: float, total_weight: float, 
                                         cadence: int, target_speed: float, wheel_diameter: float) -> float:
        """
        Calculate the required gear ratio for climbing at target speed and cadence.
        
        Args:
            gradient: Gradient as percentage (e.g., 8.0 for 8%)
            total_weight: Total weight (rider + bike) in kg
            cadence: Target climbing cadence in RPM
            target_speed: Target climbing speed in kph
            wheel_diameter: Wheel diameter in meters
            
        Returns:
            Required gear ratio for climbing
        """
        # Calculate gear ratio needed for target speed at target cadence
        required_ratio = self._calculate_required_gear_ratio(
            target_speed, cadence, wheel_diameter
        )
        
        return required_ratio
    
    def _determine_chainring_size(self, power_output: float, required_ratio: float) -> int:
        """
        Determine optimal chainring size based on power output and required gear ratio.
        
        Strategy:
        - Higher power riders can handle larger chainrings (better efficiency)
        - Ensure the required climbing ratio is achievable with available cassettes
        
        Args:
            power_output: Rider power output in watts
            required_ratio: Required climbing gear ratio
            
        Returns:
            Recommended chainring size in teeth
        """
        # Base chainring size on power output
        if power_output >= 300:
            base_chainring = 53  # Racing/high power
        elif power_output >= 250:
            base_chainring = 50  # Sport/competitive
        elif power_output >= 200:
            base_chainring = 46  # Recreational/fitness
        else:
            base_chainring = 42  # Touring/low power
        
        # Check if base chainring can achieve required ratio with largest available cassette (50T)
        max_available_ratio = base_chainring / 50
        
        if max_available_ratio < required_ratio:
            # Need smaller chainring to achieve required climbing ratio
            target_chainring = int(required_ratio * 50)
            # Round down to common chainring sizes
            common_sizes = [30, 32, 34, 36, 38, 39, 42, 44, 46, 48, 50, 52, 53, 54, 56]
            chainring = max([size for size in common_sizes if size <= target_chainring], default=30)
        else:
            chainring = base_chainring
        
        return chainring
    
    async def _find_suitable_cassettes(self, required_ratio: float, chainring_size: int) -> List[CassetteRecommendation]:
        """
        Find cassettes that can provide the required gear ratio.
        
        Args:
            required_ratio: Required climbing gear ratio
            chainring_size: Chainring size in teeth
            
        Returns:
            List of suitable cassettes, ranked by gear spacing quality
        """
        # Get all cassettes from database
        query = """
            SELECT id, name, manufacturer, specifications
            FROM components
            WHERE category = 'cassette'
            ORDER BY name
        """
        
        try:
            cassette_rows = await self.repository.db.fetchall(query)
        except Exception as e:
            notes.append(f"Database query failed: {str(e)}")
            return self._calculate_fallback_gearing(input_data, notes)
            
        suitable_cassettes = []
        
        for row in cassette_rows:
            specs = row["specifications"]
            
            # Handle case where specifications is a JSON string
            import json
            if isinstance(specs, str):
                try:
                    specs_dict = json.loads(specs)
                except (json.JSONDecodeError, TypeError):
                    specs_dict = {}
            else:
                specs_dict = specs if isinstance(specs, dict) else {}
            
            cogs = self._parse_cassette_cogs(specs)
            
            if not cogs:
                continue
            
            largest_cog = max(cogs)
            smallest_cog = min(cogs)
            
            # Check if this cassette can provide the required ratio
            lowest_ratio = chainring_size / largest_cog
            meets_requirement = lowest_ratio <= required_ratio
            
            # Calculate gear spacing score
            spacing_score = self._calculate_gear_spacing_score(cogs)
            
            cassette_rec = CassetteRecommendation(
                component_id=row["id"],
                name=row["name"],
                manufacturer=row["manufacturer"],
                teeth_range=specs_dict.get("teeth_range", f"{smallest_cog}-{largest_cog}T"),
                cogs=sorted(cogs),
                largest_cog=largest_cog,
                smallest_cog=smallest_cog,
                gear_spacing_score=spacing_score,
                meets_climbing_requirement=meets_requirement,
                climbing_gear_ratio=lowest_ratio
            )
            
            if meets_requirement:
                suitable_cassettes.append(cassette_rec)
        
        # Sort by: 1) meets requirement, 2) gear spacing score, 3) name
        suitable_cassettes.sort(
            key=lambda x: (-int(x.meets_climbing_requirement), -x.gear_spacing_score, x.name)
        )
        
        return suitable_cassettes[:5]  # Return top 5 recommendations
    
    async def _find_fallback_cassettes(self, chainring_size: int) -> List[CassetteRecommendation]:
        """
        Find cassettes with the largest available cogs as fallback options.
        
        Args:
            chainring_size: Chainring size in teeth
            
        Returns:
            List of cassettes with largest cogs available
        """
        query = """
            SELECT id, name, manufacturer, specifications
            FROM components
            WHERE category = 'cassette'
            ORDER BY name
        """
        
        try:
            cassette_rows = await self.repository.db.fetchall(query)
        except Exception as e:
            # If database fails here too, return empty list
            return []
            
        fallback_cassettes = []
        
        for row in cassette_rows:
            specs = row["specifications"]
            
            # Handle case where specifications is a JSON string
            import json
            if isinstance(specs, str):
                try:
                    specs_dict = json.loads(specs)
                except (json.JSONDecodeError, TypeError):
                    specs_dict = {}
            else:
                specs_dict = specs if isinstance(specs, dict) else {}
            
            cogs = self._parse_cassette_cogs(specs)
            
            if not cogs:
                continue
            
            largest_cog = max(cogs)
            smallest_cog = min(cogs)
            spacing_score = self._calculate_gear_spacing_score(cogs)
            
            cassette_rec = CassetteRecommendation(
                component_id=row["id"],
                name=row["name"],
                manufacturer=row["manufacturer"],
                teeth_range=specs_dict.get("teeth_range", f"{smallest_cog}-{largest_cog}T"),
                cogs=sorted(cogs),
                largest_cog=largest_cog,
                smallest_cog=smallest_cog,
                gear_spacing_score=spacing_score,
                meets_climbing_requirement=False,
                climbing_gear_ratio=chainring_size / largest_cog
            )
            
            fallback_cassettes.append(cassette_rec)
        
        # Sort by largest cog (descending), then gear spacing score
        fallback_cassettes.sort(key=lambda x: (-x.largest_cog, -x.gear_spacing_score))
        
        return fallback_cassettes[:3]  # Return top 3 fallback options
    
    def _parse_cassette_cogs(self, specifications: Dict[str, Any]) -> List[int]:
        """
        Parse cassette cog sizes from specifications.
        
        Tries multiple methods:
        1. Direct 'cogs' array
        2. Parse from 'teeth_range' and generate standard progression
        
        Args:
            specifications: Cassette specifications dictionary or JSON string
            
        Returns:
            List of cog sizes in teeth
        """
        # Handle case where specifications is a JSON string
        import json
        if isinstance(specifications, str):
            try:
                specifications = json.loads(specifications)
            except (json.JSONDecodeError, TypeError):
                return []
        
        if not isinstance(specifications, dict):
            return []
        
        # Method 1: Direct cogs array
        cogs = specifications.get("cogs")
        if cogs and isinstance(cogs, list):
            try:
                return [int(cog) for cog in cogs]
            except (ValueError, TypeError):
                pass
        
        # Method 2: Parse from teeth_range and generate standard progression
        teeth_range = specifications.get("teeth_range")
        if teeth_range and isinstance(teeth_range, str):
            try:
                # Extract range like "11-36T"
                parts = teeth_range.replace("T", "").split("-")
                if len(parts) == 2:
                    min_teeth = int(parts[0])
                    max_teeth = int(parts[1])
                    
                    # Generate standard cassette progression
                    return self._generate_standard_cassette_progression(min_teeth, max_teeth)
            except (ValueError, IndexError):
                pass
        
        return []
    
    def _generate_standard_cassette_progression(self, min_teeth: int, max_teeth: int) -> List[int]:
        """
        Generate a standard cassette cog progression for a given range.
        
        Uses typical progression patterns based on range size.
        
        Args:
            min_teeth: Smallest cog size
            max_teeth: Largest cog size
            
        Returns:
            List of cog sizes representing a realistic cassette
        """
        range_size = max_teeth - min_teeth
        
        if range_size <= 17:  # Close ratio (e.g., 11-28)
            # 11-speed close ratio: 11,12,13,14,15,16,17,19,21,24,28
            progression = [11, 12, 13, 14, 15, 16, 17, 19, 21, 24, 28]
        elif range_size <= 25:  # Medium ratio (e.g., 11-36)
            # 11-speed medium ratio: 11,12,13,14,16,18,20,22,25,28,32,36
            progression = [11, 12, 13, 14, 16, 18, 20, 22, 25, 28, 32, 36]
        else:  # Wide ratio (e.g., 11-50)
            # 12-speed wide ratio: 10,12,14,16,18,21,24,28,32,36,42,50
            progression = [10, 12, 14, 16, 18, 21, 24, 28, 32, 36, 42, 50]
        
        # Filter to match the specified range
        filtered = [cog for cog in progression if min_teeth <= cog <= max_teeth]
        
        # Ensure we have min and max teeth
        if min_teeth not in filtered:
            filtered.insert(0, min_teeth)
        if max_teeth not in filtered:
            filtered.append(max_teeth)
        
        return sorted(filtered)
    
    def _calculate_gear_spacing_score(self, cogs: List[int]) -> float:
        """
        Calculate a score for gear spacing quality (0.0 to 1.0).
        
        Better spacing means more even percentage jumps between gears.
        
        Args:
            cogs: List of cog sizes in teeth
            
        Returns:
            Gear spacing quality score (higher is better)
        """
        if len(cogs) < 2:
            return 0.0
        
        # Calculate percentage jumps between adjacent gears
        jumps = []
        for i in range(len(cogs) - 1):
            smaller_cog = cogs[i]
            larger_cog = cogs[i + 1]
            # Percentage increase from smaller to larger gear
            jump = (larger_cog - smaller_cog) / smaller_cog * 100
            jumps.append(jump)
        
        if not jumps:
            return 0.0
        
        # Calculate coefficient of variation (lower is better for even spacing)
        mean_jump = sum(jumps) / len(jumps)
        variance = sum((jump - mean_jump) ** 2 for jump in jumps) / len(jumps)
        std_dev = math.sqrt(variance)
        
        if mean_jump == 0:
            return 0.0
        
        cv = std_dev / mean_jump
        
        # Convert to score (0.0 to 1.0, where 1.0 is perfect even spacing)
        # CV of 0.0 = perfect spacing (score 1.0)
        # CV of 1.0 or higher = poor spacing (score approaches 0.0)
        score = max(0.0, 1.0 - cv)
        
        return score
    
    def _generate_gear_ratios(self, chainring_teeth: int, cassette_cogs: List[int], 
                            wheel_diameter: float, target_speed: float) -> List[GearRatio]:
        """
        Generate gear ratio information for all available gears.
        
        Args:
            chainring_teeth: Chainring size in teeth
            cassette_cogs: List of cassette cog sizes
            wheel_diameter: Wheel diameter in meters
            target_speed: Target speed for cadence calculations
            
        Returns:
            List of gear ratios with metadata
        """
        wheel_circumference = math.pi * wheel_diameter
        gear_ratios = []
        
        for cog_teeth in sorted(cassette_cogs):
            ratio = chainring_teeth / cog_teeth
            development = ratio * wheel_circumference
            
            # Calculate cadence needed to achieve target speed with this gear
            speed_ms = target_speed / 3.6
            cadence = (speed_ms * 60) / development
            
            gear_ratio = GearRatio(
                chainring_teeth=chainring_teeth,
                cassette_teeth=cog_teeth,
                ratio=ratio,
                development=development,
                cadence_at_target_speed=cadence
            )
            
            gear_ratios.append(gear_ratio)
        
        return gear_ratios
    
    def validate_input(self, input_data: Dict[str, Any]) -> GearingCalculatorInput:
        """Validate and parse input data."""
        return GearingCalculatorInput(**input_data)
    def _calculate_fallback_gearing(self, input_data: GearingCalculatorInput, notes: List[str]) -> GearingCalculatorOutput:
        """
        Calculate gearing using fallback logic when database is unavailable.
        
        Uses standard cassette configurations and common chainring sizes.
        """
        # Calculate required climbing ratio
        climbing_power = self._calculate_climbing_power(
            input_data.rider_weight + input_data.bike_weight,
            input_data.peak_gradient,
            input_data.target_speed
        )
        
        # Determine chainring size based on rider type and power
        if input_data.power_output > 300:
            chainring_size = 52  # Strong rider
        elif input_data.power_output > 200:
            chainring_size = 50  # Average rider
        else:
            chainring_size = 48  # Recreational rider
        
        # Calculate required climbing ratio
        required_climbing_ratio = self._calculate_required_climbing_ratio(
            input_data.peak_gradient,
            input_data.rider_weight + input_data.bike_weight,
            input_data.climbing_cadence or input_data.optimal_cadence,
            input_data.target_speed,
            input_data.wheel_diameter
        )
        
        # Create fallback cassette recommendations
        fallback_cassettes = [
            CassetteRecommendation(
                component_id="fallback_11_28",
                name="11-28T Cassette (Standard)",
                manufacturer="Generic",
                teeth_range="11-28T",
                cogs=[11, 12, 13, 14, 15, 16, 17, 19, 21, 24, 28],
                largest_cog=28,
                smallest_cog=11,
                gear_spacing_score=0.8,
                meets_climbing_requirement=(chainring_size / 28) <= required_climbing_ratio * 1.1,
                climbing_gear_ratio=chainring_size / 28
            ),
            CassetteRecommendation(
                component_id="fallback_11_32",
                name="11-32T Cassette (Wide Range)",
                manufacturer="Generic", 
                teeth_range="11-32T",
                cogs=[11, 12, 13, 14, 16, 18, 20, 22, 25, 28, 32],
                largest_cog=32,
                smallest_cog=11,
                gear_spacing_score=0.75,
                meets_climbing_requirement=(chainring_size / 32) <= required_climbing_ratio * 1.1,
                climbing_gear_ratio=chainring_size / 32
            ),
            CassetteRecommendation(
                component_id="fallback_11_36",
                name="11-36T Cassette (Climbing)",
                manufacturer="Generic",
                teeth_range="11-36T", 
                cogs=[11, 12, 13, 14, 16, 18, 20, 22, 25, 28, 32, 36],
                largest_cog=36,
                smallest_cog=11,
                gear_spacing_score=0.7,
                meets_climbing_requirement=(chainring_size / 36) <= required_climbing_ratio * 1.1,
                climbing_gear_ratio=chainring_size / 36
            )
        ]
        
        # Select best cassette (prioritize meeting climbing requirement)
        suitable_cassettes = [c for c in fallback_cassettes if c.meets_climbing_requirement]
        if not suitable_cassettes:
            suitable_cassettes = fallback_cassettes  # Use all if none meet requirement
        
        # Sort by gear spacing score
        suitable_cassettes.sort(key=lambda x: x.gear_spacing_score, reverse=True)
        
        # Generate gear ratios for the best cassette
        best_cassette = suitable_cassettes[0]
        gear_ratios = self._generate_gear_ratios(
            chainring_size,
            best_cassette.cogs,
            input_data.wheel_diameter,
            input_data.target_speed
        )
        
        notes.append(f"Using fallback gearing calculations")
        notes.append(f"Recommended chainring: {chainring_size}T")
        notes.append(f"Required climbing ratio: {required_climbing_ratio:.2f}")
        
        return GearingCalculatorOutput(
            required_climbing_ratio=required_climbing_ratio,
            recommended_cassettes=suitable_cassettes,
            gear_ratios=gear_ratios,
            chainring_size=chainring_size,
            calculation_notes=notes
        )