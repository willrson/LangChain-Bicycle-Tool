"""Rider categorization logic and category-specific priority mappings."""

from typing import Dict, Any
from .user_requirements import RiderCategory


class RiderCategoryPriorities:
    """Category-specific priority mappings for component selection."""
    
    # Component priority weights for each rider category
    # Higher values indicate higher priority for that attribute
    CATEGORY_PRIORITIES: Dict[RiderCategory, Dict[str, float]] = {
        RiderCategory.SPRINTER: {
            "power_transfer": 0.9,      # High stiffness for power transfer
            "aerodynamics": 0.8,        # Important for speed
            "weight": 0.3,              # Less critical than power/aero
            "comfort": 0.2,             # Lowest priority
            "durability": 0.6,          # Moderate importance
            "responsiveness": 0.9,      # Critical for sprint efforts
            "gear_range": 0.4,          # Narrow range, high gears preferred
        },
        
        RiderCategory.PURSUITER: {
            "power_transfer": 0.9,      # Maximum stiffness needed
            "aerodynamics": 0.9,        # Critical for track performance
            "weight": 0.4,              # Moderate importance
            "comfort": 0.2,             # Minimal importance
            "durability": 0.7,          # Track bikes need reliability
            "responsiveness": 0.8,      # Important for acceleration
            "gear_range": 0.3,          # Very narrow range needed
        },
        
        RiderCategory.TIME_TRIALLIST: {
            "power_transfer": 0.8,      # Important but not highest
            "aerodynamics": 1.0,        # Maximum priority
            "weight": 0.5,              # Moderate importance
            "comfort": 0.6,             # Sustained position comfort
            "durability": 0.7,          # Reliability important
            "responsiveness": 0.6,      # Less critical than aero
            "gear_range": 0.5,          # Moderate range for varied terrain
        },
        
        RiderCategory.CLIMBER: {
            "power_transfer": 0.7,      # Important but not maximum
            "aerodynamics": 0.4,        # Less important at climbing speeds
            "weight": 1.0,              # Maximum priority
            "comfort": 0.7,             # Long climbs require comfort
            "durability": 0.6,          # Moderate importance
            "responsiveness": 0.8,      # Important for steep sections
            "gear_range": 0.9,          # Wide range essential for gradients
        },
        
        RiderCategory.ROULEUR: {
            "power_transfer": 0.6,      # Balanced approach
            "aerodynamics": 0.6,        # Moderate importance
            "weight": 0.6,              # Balanced consideration
            "comfort": 0.9,             # High priority for long distances
            "durability": 0.9,          # Critical for varied conditions
            "responsiveness": 0.5,      # Less critical than comfort
            "gear_range": 0.8,          # Wide range for varied terrain
        }
    }
    
    # Gearing preferences for each category
    GEARING_PREFERENCES: Dict[RiderCategory, Dict[str, Any]] = {
        RiderCategory.SPRINTER: {
            "preferred_chainring_size": "large",  # 53T+ for high speeds
            "cassette_range": "narrow",           # 11-25T typical
            "gear_spacing": "close",              # Tight ratios for fine-tuning
            "climbing_priority": "low",           # Focus on flat/rolling terrain
        },
        
        RiderCategory.PURSUITER: {
            "preferred_chainring_size": "large",  # 54T+ for track
            "cassette_range": "very_narrow",      # 11-21T or fixed gear
            "gear_spacing": "very_close",         # Minimal gaps
            "climbing_priority": "none",          # Track/flat only
        },
        
        RiderCategory.TIME_TRIALLIST: {
            "preferred_chainring_size": "large",  # 54-56T for sustained power
            "cassette_range": "narrow_medium",    # 11-28T for varied TT courses
            "gear_spacing": "close",              # Efficient power delivery
            "climbing_priority": "medium",        # Some TTs have climbs
        },
        
        RiderCategory.CLIMBER: {
            "preferred_chainring_size": "compact", # 50/34T or smaller
            "cassette_range": "wide",             # 11-32T or wider
            "gear_spacing": "wide",               # Bigger jumps acceptable
            "climbing_priority": "maximum",       # Optimize for gradients
        },
        
        RiderCategory.ROULEUR: {
            "preferred_chainring_size": "standard", # 52/36T balanced
            "cassette_range": "medium_wide",       # 11-30T versatile
            "gear_spacing": "medium",              # Balanced approach
            "climbing_priority": "high",           # Handle varied terrain
        }
    }
    
    @classmethod
    def get_priorities(cls, category: RiderCategory) -> Dict[str, float]:
        """Get component priorities for a rider category."""
        return cls.CATEGORY_PRIORITIES.get(category, cls.CATEGORY_PRIORITIES[RiderCategory.ROULEUR])
    
    @classmethod
    def get_gearing_preferences(cls, category: RiderCategory) -> Dict[str, Any]:
        """Get gearing preferences for a rider category."""
        return cls.GEARING_PREFERENCES.get(category, cls.GEARING_PREFERENCES[RiderCategory.ROULEUR])
    
    @classmethod
    def calculate_component_score(cls, category: RiderCategory, component_attributes: Dict[str, float]) -> float:
        """
        Calculate a weighted score for a component based on rider category priorities.
        
        Args:
            category: The rider category
            component_attributes: Dict of component attributes with values 0.0-1.0
            
        Returns:
            Weighted score between 0.0 and 1.0
        """
        priorities = cls.get_priorities(category)
        total_score = 0.0
        total_weight = 0.0
        
        for attribute, value in component_attributes.items():
            if attribute in priorities:
                weight = priorities[attribute]
                total_score += value * weight
                total_weight += weight
        
        # Return normalized score
        return total_score / total_weight if total_weight > 0 else 0.0
    
    @classmethod
    def get_category_description(cls, category: RiderCategory) -> str:
        """Get a description of the rider category and its characteristics."""
        descriptions = {
            RiderCategory.SPRINTER: (
                "Sprinters focus on explosive power and speed on flat terrain. "
                "They prioritize stiff, responsive components that maximize power transfer "
                "and aerodynamics for short, high-intensity efforts."
            ),
            RiderCategory.PURSUITER: (
                "Pursuiters are track specialists who need maximum aerodynamics and power transfer. "
                "They use very specific gearing optimized for sustained high speeds on smooth surfaces."
            ),
            RiderCategory.TIME_TRIALLIST: (
                "Time triallists prioritize aerodynamics above all else for sustained solo efforts. "
                "They need components that minimize drag while maintaining comfort for longer efforts."
            ),
            RiderCategory.CLIMBER: (
                "Climbers prioritize lightweight components and wide-range gearing to tackle steep gradients. "
                "They need efficient power transfer at lower speeds and cadences."
            ),
            RiderCategory.ROULEUR: (
                "Rouleurs are all-around riders who handle varied terrain and conditions. "
                "They need balanced, comfortable, and durable components for long-distance versatility."
            )
        }
        return descriptions.get(category, "Unknown rider category")


class RiderCategorizer:
    """Logic for categorizing riders based on their requirements and preferences."""
    
    @staticmethod
    def categorize_from_requirements(
        terrain_type: str,
        riding_style: str,
        peak_gradient: float = None,
        target_speeds: list = None,
        efficiency_priority: float = 0.5,
        power_priority: float = 0.5
    ) -> RiderCategory:
        """
        Categorize a rider based on their requirements.
        
        Args:
            terrain_type: Description of typical terrain
            riding_style: Description of riding style
            peak_gradient: Maximum gradient encountered
            target_speeds: List of target speeds
            efficiency_priority: Priority weight for efficiency (0.0-1.0)
            power_priority: Priority weight for power (0.0-1.0)
            
        Returns:
            Predicted rider category
        """
        terrain_lower = terrain_type.lower()
        style_lower = riding_style.lower()
        
        # Track/velodrome indicators
        if any(keyword in terrain_lower for keyword in ['track', 'velodrome', 'indoor']):
            if any(keyword in style_lower for keyword in ['pursuit', 'endurance']):
                return RiderCategory.PURSUITER
            else:
                return RiderCategory.SPRINTER
        
        # Time trial indicators
        if any(keyword in style_lower for keyword in ['time trial', 'tt', 'solo', 'aero']):
            return RiderCategory.TIME_TRIALLIST
        
        # Climbing indicators
        if peak_gradient and peak_gradient > 15:  # Steep gradients
            return RiderCategory.CLIMBER
        
        if any(keyword in terrain_lower for keyword in ['mountain', 'hill', 'climb']):
            return RiderCategory.CLIMBER
        
        # Sprint indicators
        if any(keyword in style_lower for keyword in ['sprint', 'crit', 'criterium']):
            return RiderCategory.SPRINTER
        
        # High speed focus
        if target_speeds and max(target_speeds) > 45:  # High target speeds
            if power_priority > 0.7:
                return RiderCategory.SPRINTER
            else:
                return RiderCategory.TIME_TRIALLIST
        
        # Default to rouleur for mixed/recreational riding
        return RiderCategory.ROULEUR
    
    @staticmethod
    def get_confidence_score(
        predicted_category: RiderCategory,
        terrain_type: str,
        riding_style: str,
        **kwargs
    ) -> float:
        """
        Calculate confidence score for the predicted category.
        
        Returns:
            Confidence score between 0.0 and 1.0
        """
        terrain_lower = terrain_type.lower()
        style_lower = riding_style.lower()
        
        # High confidence indicators
        high_confidence_keywords = {
            RiderCategory.PURSUITER: ['pursuit', 'track', 'velodrome'],
            RiderCategory.TIME_TRIALLIST: ['time trial', 'tt', 'aero'],
            RiderCategory.SPRINTER: ['sprint', 'crit', 'criterium'],
            RiderCategory.CLIMBER: ['mountain', 'climb', 'hill'],
        }
        
        category_keywords = high_confidence_keywords.get(predicted_category, [])
        
        # Check for strong keyword matches
        strong_matches = sum(1 for keyword in category_keywords 
                           if keyword in terrain_lower or keyword in style_lower)
        
        if strong_matches > 0:
            return min(0.9, 0.6 + (strong_matches * 0.15))
        
        # Medium confidence for rouleur (default category)
        if predicted_category == RiderCategory.ROULEUR:
            return 0.6
        
        # Lower confidence for categories without strong indicators
        return 0.4