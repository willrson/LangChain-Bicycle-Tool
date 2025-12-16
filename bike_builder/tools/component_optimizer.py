"""Component optimizer tool for selecting optimal bike components based on rider category and priorities."""

from typing import Dict, List, Optional, Any, Tuple
from pydantic import BaseModel, Field
import math

from .base import BaseTool, ToolInput, ToolOutput
from ..models.components import Component, ComponentCategory
from ..models.user_requirements import RiderCategory
from ..models.rider_categorization import RiderCategoryPriorities
from ..database.base import ComponentRepository


class ComponentOptimizationInput(ToolInput):
    """Input schema for component optimization."""
    rider_category: RiderCategory = Field(..., description="Rider category for optimization")
    available_components: Dict[str, List[Component]] = Field(..., description="Available components by category")
    budget: Optional[float] = Field(None, description="Budget constraint in USD", ge=0)
    efficiency_priority: float = Field(0.5, description="Efficiency priority weight 0.0-1.0", ge=0, le=1)
    power_priority: float = Field(0.5, description="Power priority weight 0.0-1.0", ge=0, le=1)
    required_categories: List[ComponentCategory] = Field(
        default_factory=lambda: [
            ComponentCategory.FRAME,
            ComponentCategory.CHAINRING,
            ComponentCategory.CASSETTE,
            ComponentCategory.CHAIN,
            ComponentCategory.DERAILLEUR,
            ComponentCategory.WHEELS,
            ComponentCategory.TIRES,
            ComponentCategory.BRAKES
        ],
        description="Required component categories"
    )
    weight_limit: Optional[float] = Field(None, description="Total weight limit in grams", ge=0)


class ComponentScore(BaseModel):
    """Score and reasoning for a component."""
    component: Component = Field(..., description="The component being scored")
    total_score: float = Field(..., description="Total weighted score 0.0-1.0")
    category_score: float = Field(..., description="Category-specific score 0.0-1.0")
    efficiency_score: float = Field(..., description="Efficiency score 0.0-1.0")
    power_score: float = Field(..., description="Power score 0.0-1.0")
    value_score: float = Field(..., description="Value (price/performance) score 0.0-1.0")
    weight_score: float = Field(..., description="Weight score 0.0-1.0")
    reasoning: str = Field(..., description="Explanation of scoring")


class ComponentRecommendation(BaseModel):
    """Component recommendation with alternatives."""
    primary: ComponentScore = Field(..., description="Primary recommendation")
    alternatives: List[ComponentScore] = Field(default_factory=list, description="Alternative options")
    category: ComponentCategory = Field(..., description="Component category")


class ComponentOptimizationOutput(ToolOutput):
    """Output schema for component optimization."""
    recommendations: Dict[str, ComponentRecommendation] = Field(..., description="Recommendations by category")
    total_cost: float = Field(..., description="Total cost of primary recommendations")
    total_weight: float = Field(..., description="Total weight of primary recommendations in grams")
    budget_utilization: float = Field(..., description="Percentage of budget used 0.0-1.0")
    optimization_summary: str = Field(..., description="Summary of optimization decisions")
    budget_exceeded: bool = Field(False, description="Whether budget was exceeded")
    weight_exceeded: bool = Field(False, description="Whether weight limit was exceeded")
    highest_impact_upgrades: List[Tuple[str, float]] = Field(
        default_factory=list, 
        description="Highest impact upgrades if budget allows"
    )


class ComponentOptimizerTool(BaseTool[ComponentOptimizationInput, ComponentOptimizationOutput]):
    """Tool for optimizing component selection based on rider category and constraints."""
    
    @property
    def name(self) -> str:
        return "component_optimizer"
    
    @property
    def description(self) -> str:
        return "Optimizes component selection using multi-criteria decision analysis with category-specific weighting"
    
    def validate_input(self, input_data: Dict[str, Any]) -> ComponentOptimizationInput:
        """Validate and parse input data."""
        return ComponentOptimizationInput(**input_data)
    
    async def execute(self, input_data: ComponentOptimizationInput) -> ComponentOptimizationOutput:
        """Execute component optimization."""
        
        # Get category-specific priorities
        category_priorities = RiderCategoryPriorities.get_priorities(input_data.rider_category)
        
        # Score all components in each category
        recommendations = {}
        total_cost = 0.0
        total_weight = 0.0
        
        for category in input_data.required_categories:
            category_name = category.value
            
            if category_name not in input_data.available_components:
                continue
                
            components = input_data.available_components[category_name]
            if not components:
                continue
            
            # Score all components in this category
            scored_components = []
            for component in components:
                score = self._score_component(
                    component=component,
                    rider_category=input_data.rider_category,
                    category_priorities=category_priorities,
                    efficiency_priority=input_data.efficiency_priority,
                    power_priority=input_data.power_priority
                )
                scored_components.append(score)
            
            # Sort by total score (descending)
            scored_components.sort(key=lambda x: x.total_score, reverse=True)
            
            # Create recommendation
            primary = scored_components[0]
            alternatives = scored_components[1:4]  # Top 3 alternatives
            
            recommendations[category_name] = ComponentRecommendation(
                primary=primary,
                alternatives=alternatives,
                category=category
            )
            
            # Add to totals
            if primary.component.price:
                total_cost += primary.component.price
            if primary.component.weight:
                total_weight += primary.component.weight
        
        # Check budget constraints
        budget_exceeded = False
        budget_utilization = 0.0
        if input_data.budget:
            budget_utilization = min(1.0, total_cost / input_data.budget)
            budget_exceeded = total_cost > input_data.budget
            
            # If budget exceeded, decide whether to optimize within budget based on priorities
            if budget_exceeded:
                # If efficiency or power priority is very high (>0.9), allow small budget overrun
                # to maintain performance-focused selection
                max_overrun_allowed = 0.0
                if input_data.efficiency_priority > 0.9 or input_data.power_priority > 0.9:
                    max_overrun_allowed = 0.05  # Allow 5% budget overrun for high priority
                
                overrun_percentage = (total_cost - input_data.budget) / input_data.budget
                
                if overrun_percentage > max_overrun_allowed:
                    # Optimize within budget, but consider user priorities
                    recommendations = self._optimize_within_budget(
                        recommendations=recommendations,
                        budget=input_data.budget,
                        rider_category=input_data.rider_category,
                        efficiency_priority=input_data.efficiency_priority,
                        power_priority=input_data.power_priority
                    )
                    # Recalculate totals
                    total_cost = sum(
                        rec.primary.component.price or 0 
                        for rec in recommendations.values()
                    )
                    total_weight = sum(
                        rec.primary.component.weight or 0 
                        for rec in recommendations.values()
                    )
                    budget_utilization = min(1.0, total_cost / input_data.budget)
                    budget_exceeded = total_cost > input_data.budget
        
        # Check weight constraints
        weight_exceeded = False
        if input_data.weight_limit:
            weight_exceeded = total_weight > input_data.weight_limit
        
        # Generate optimization summary
        optimization_summary = self._generate_optimization_summary(
            rider_category=input_data.rider_category,
            total_cost=total_cost,
            total_weight=total_weight,
            budget=input_data.budget,
            weight_limit=input_data.weight_limit,
            budget_exceeded=budget_exceeded,
            weight_exceeded=weight_exceeded
        )
        
        # Calculate highest impact upgrades
        highest_impact_upgrades = self._calculate_highest_impact_upgrades(
            recommendations=recommendations,
            budget=input_data.budget,
            remaining_budget=max(0, (input_data.budget or float('inf')) - total_cost)
        )
        
        return ComponentOptimizationOutput(
            recommendations=recommendations,
            total_cost=total_cost,
            total_weight=total_weight,
            budget_utilization=budget_utilization,
            optimization_summary=optimization_summary,
            budget_exceeded=budget_exceeded,
            weight_exceeded=weight_exceeded,
            highest_impact_upgrades=highest_impact_upgrades
        )
    
    def _score_component(
        self,
        component: Component,
        rider_category: RiderCategory,
        category_priorities: Dict[str, float],
        efficiency_priority: float,
        power_priority: float
    ) -> ComponentScore:
        """Score a component based on rider category and priorities."""
        
        # Normalize component attributes to 0.0-1.0 scale
        component_attributes = self._normalize_component_attributes(component)
        
        # Calculate category-specific score using rider category priorities
        category_score = RiderCategoryPriorities.calculate_component_score(
            category=rider_category,
            component_attributes=component_attributes
        )
        
        # Calculate individual scores
        efficiency_score = component_attributes.get('efficiency', 0.5)
        power_score = component_attributes.get('power_transfer', 0.5)
        weight_score = component_attributes.get('weight', 0.5)
        value_score = component_attributes.get('value', 0.5)
        
        # Calculate weighted total score with dynamic weighting based on priorities
        # When efficiency or power priority is very high, give it more influence
        base_category_weight = 0.3
        base_efficiency_weight = 0.35
        base_power_weight = 0.35
        
        # Adjust weights based on user priorities
        if efficiency_priority > 0.8:  # High efficiency priority
            efficiency_weight = 0.5
            category_weight = 0.25
            power_weight = 0.25
        elif power_priority > 0.8:  # High power priority
            power_weight = 0.5
            category_weight = 0.25
            efficiency_weight = 0.25
        else:  # Balanced priorities
            efficiency_weight = base_efficiency_weight
            power_weight = base_power_weight
            category_weight = base_category_weight
        
        total_score = (
            category_score * category_weight +
            efficiency_score * efficiency_priority * efficiency_weight +
            power_score * power_priority * power_weight
        )
        
        # Generate reasoning
        reasoning = self._generate_component_reasoning(
            component=component,
            category_score=category_score,
            efficiency_score=efficiency_score,
            power_score=power_score,
            rider_category=rider_category
        )
        
        return ComponentScore(
            component=component,
            total_score=total_score,
            category_score=category_score,
            efficiency_score=efficiency_score,
            power_score=power_score,
            value_score=value_score,
            weight_score=weight_score,
            reasoning=reasoning
        )
    
    def _normalize_component_attributes(self, component: Component) -> Dict[str, float]:
        """Normalize component attributes to 0.0-1.0 scale."""
        attributes = {}
        
        # Weight (lower is better, normalize to typical ranges)
        if component.weight:
            # Typical component weights (grams): frame 1000-2000, wheels 1500-2500, etc.
            typical_ranges = {
                ComponentCategory.FRAME: (800, 2500),
                ComponentCategory.WHEELS: (1200, 3000),
                ComponentCategory.CHAINRING: (50, 200),
                ComponentCategory.CASSETTE: (150, 500),
                ComponentCategory.CHAIN: (200, 400),
                ComponentCategory.DERAILLEUR: (150, 400),
                ComponentCategory.TIRES: (150, 800),
                ComponentCategory.BRAKES: (100, 500)
            }
            
            min_weight, max_weight = typical_ranges.get(component.category, (100, 1000))
            # Invert weight score (lighter is better)
            weight_normalized = max(0, min(1, (max_weight - component.weight) / (max_weight - min_weight)))
            attributes['weight'] = weight_normalized
        else:
            attributes['weight'] = 0.5  # Default if no weight data
        
        # Price/Value (lower price is better value, but normalize to typical ranges)
        if component.price:
            typical_price_ranges = {
                ComponentCategory.FRAME: (200, 3000),
                ComponentCategory.WHEELS: (300, 2500),
                ComponentCategory.CHAINRING: (30, 300),
                ComponentCategory.CASSETTE: (50, 400),
                ComponentCategory.CHAIN: (15, 100),
                ComponentCategory.DERAILLEUR: (50, 800),
                ComponentCategory.TIRES: (20, 150),
                ComponentCategory.BRAKES: (50, 500)
            }
            
            min_price, max_price = typical_price_ranges.get(component.category, (50, 500))
            # Invert price for value score (lower price = higher value)
            value_normalized = max(0, min(1, (max_price - component.price) / (max_price - min_price)))
            attributes['value'] = value_normalized
        else:
            attributes['value'] = 0.5  # Default if no price data
        
        # Use provided ratings or defaults
        attributes['efficiency'] = component.efficiency_rating if component.efficiency_rating is not None else 0.5
        attributes['power_transfer'] = (component.power_rating if component.power_rating is not None else 250) / 500  # Normalize to 0-1
        attributes['aerodynamics'] = component.specifications.get('aerodynamics', 0.5)
        attributes['comfort'] = component.specifications.get('comfort', 0.5)
        attributes['durability'] = component.specifications.get('durability', 0.5)
        attributes['responsiveness'] = component.specifications.get('responsiveness', 0.5)
        
        return attributes
    
    def _generate_component_reasoning(
        self,
        component: Component,
        category_score: float,
        efficiency_score: float,
        power_score: float,
        rider_category: RiderCategory
    ) -> str:
        """Generate reasoning for component scoring."""
        
        reasons = []
        
        # Category-specific reasoning
        if category_score > 0.7:
            reasons.append(f"excellent match for {rider_category.value} priorities")
        elif category_score > 0.5:
            reasons.append(f"good fit for {rider_category.value} needs")
        else:
            reasons.append(f"adequate for {rider_category.value} requirements")
        
        # Performance reasoning
        if efficiency_score > 0.7:
            reasons.append("high efficiency rating")
        if power_score > 0.7:
            reasons.append("excellent power transfer")
        
        # Weight reasoning
        if component.weight:
            if component.weight < 500:  # Light component
                reasons.append("lightweight design")
            elif component.weight > 1500:  # Heavy component
                reasons.append("robust construction")
        
        # Price reasoning
        if component.price:
            if component.price < 100:
                reasons.append("budget-friendly option")
            elif component.price > 500:
                reasons.append("premium component")
        
        return f"{component.name}: " + "; ".join(reasons)
    
    def _optimize_within_budget(
        self,
        recommendations: Dict[str, ComponentRecommendation],
        budget: float,
        rider_category: RiderCategory,
        efficiency_priority: float = 0.5,
        power_priority: float = 0.5
    ) -> Dict[str, ComponentRecommendation]:
        """Optimize component selection to fit within budget."""
        
        # Get category priorities for this rider type
        category_priorities = RiderCategoryPriorities.get_priorities(rider_category)
        
        # Calculate impact scores for each category (how important it is to spend money here)
        category_impacts = {}
        for category_name, rec in recommendations.items():
            # Use the category priority as impact score
            category_key = category_name.replace('_', '')  # Convert category name to priority key
            impact = category_priorities.get(category_key, 0.5)
            category_impacts[category_name] = impact
        
        # Sort categories by impact (highest first)
        sorted_categories = sorted(category_impacts.keys(), key=lambda x: category_impacts[x], reverse=True)
        
        # Allocate budget starting with highest impact categories
        optimized_recommendations = {}
        remaining_budget = budget
        
        for category_name in sorted_categories:
            rec = recommendations[category_name]
            
            # Try primary recommendation first
            primary_cost = rec.primary.component.price or 0
            if primary_cost <= remaining_budget:
                optimized_recommendations[category_name] = rec
                remaining_budget -= primary_cost
            else:
                # Try alternatives, but prefer higher-scoring ones when priorities are high
                best_alternative = None
                if efficiency_priority > 0.9 or power_priority > 0.9:
                    # For high priority cases, select the best scoring affordable alternative
                    affordable_alternatives = [
                        alt for alt in rec.alternatives 
                        if (alt.component.price or 0) <= remaining_budget
                    ]
                    if affordable_alternatives:
                        best_alternative = max(affordable_alternatives, key=lambda x: x.total_score)
                else:
                    # For balanced priorities, select first affordable alternative
                    for alt in rec.alternatives:
                        alt_cost = alt.component.price or 0
                        if alt_cost <= remaining_budget:
                            best_alternative = alt
                            break
                
                if best_alternative:
                    # Create new recommendation with alternative as primary
                    optimized_recommendations[category_name] = ComponentRecommendation(
                        primary=best_alternative,
                        alternatives=[rec.primary] + [a for a in rec.alternatives if a != best_alternative],
                        category=rec.category
                    )
                    remaining_budget -= (best_alternative.component.price or 0)
                else:
                    # Skip this category if no affordable options
                    continue
        
        return optimized_recommendations
    
    def _generate_optimization_summary(
        self,
        rider_category: RiderCategory,
        total_cost: float,
        total_weight: float,
        budget: Optional[float],
        weight_limit: Optional[float],
        budget_exceeded: bool,
        weight_exceeded: bool
    ) -> str:
        """Generate a summary of optimization decisions."""
        
        summary_parts = []
        
        # Category-specific summary
        category_desc = RiderCategoryPriorities.get_category_description(rider_category)
        summary_parts.append(f"Optimized for {rider_category.value}: {category_desc}")
        
        # Cost summary
        if budget:
            if budget_exceeded:
                summary_parts.append(f"Budget exceeded: ${total_cost:.2f} vs ${budget:.2f} budget")
            else:
                utilization = (total_cost / budget) * 100
                summary_parts.append(f"Budget utilization: {utilization:.1f}% (${total_cost:.2f} of ${budget:.2f})")
        else:
            summary_parts.append(f"Total cost: ${total_cost:.2f}")
        
        # Weight summary
        if weight_limit:
            if weight_exceeded:
                summary_parts.append(f"Weight limit exceeded: {total_weight:.0f}g vs {weight_limit:.0f}g limit")
            else:
                utilization = (total_weight / weight_limit) * 100
                summary_parts.append(f"Weight: {total_weight:.0f}g ({utilization:.1f}% of {weight_limit:.0f}g limit)")
        else:
            summary_parts.append(f"Total weight: {total_weight:.0f}g")
        
        return ". ".join(summary_parts) + "."
    
    def _calculate_highest_impact_upgrades(
        self,
        recommendations: Dict[str, ComponentRecommendation],
        budget: Optional[float],
        remaining_budget: float
    ) -> List[Tuple[str, float]]:
        """Calculate highest impact upgrades within remaining budget."""
        
        if not budget or remaining_budget <= 0:
            return []
        
        upgrades = []
        
        for category_name, rec in recommendations.items():
            current_cost = rec.primary.component.price or 0
            
            # Check alternatives for potential upgrades
            for alt in rec.alternatives:
                alt_cost = alt.component.price or 0
                upgrade_cost = alt_cost - current_cost
                
                if 0 < upgrade_cost <= remaining_budget:
                    # Calculate impact as score difference per dollar
                    score_improvement = alt.total_score - rec.primary.total_score
                    impact = score_improvement / upgrade_cost if upgrade_cost > 0 else 0
                    
                    upgrades.append((
                        f"{category_name}: {alt.component.name} (+${upgrade_cost:.2f})",
                        impact
                    ))
        
        # Sort by impact (highest first) and return top 3
        upgrades.sort(key=lambda x: x[1], reverse=True)
        return upgrades[:3]


# Create a singleton instance for easy access
component_optimizer_tool = ComponentOptimizerTool()