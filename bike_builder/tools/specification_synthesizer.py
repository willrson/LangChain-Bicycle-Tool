"""Specification synthesizer tool for generating complete bike specifications with reasoning."""

from typing import Dict, List, Optional, Any, Tuple
from pydantic import BaseModel, Field
from datetime import datetime

from .base import BaseTool, ToolInput, ToolOutput
from ..models.bike_specification import BikeSpecification
from ..models.components import Component, ComponentCategory
from ..models.user_requirements import RiderCategory


class SpecificationSynthesizerInput(ToolInput):
    """Input schema for specification synthesis."""
    rider_profile: Dict[str, Any] = Field(..., description="Rider profile information")
    requirements: Dict[str, Any] = Field(..., description="User requirements and constraints")
    calculations: Dict[str, Any] = Field(..., description="Calculation results (gearing, cadence, power)")
    optimization_results: Dict[str, Any] = Field(..., description="Component optimization results")
    compatibility_results: Optional[Dict[str, Any]] = Field(None, description="Compatibility check results")
    categorization_results: Optional[Dict[str, Any]] = Field(None, description="Rider categorization results")


class BuildOption(BaseModel):
    """A complete bike build option with components and analysis."""
    name: str = Field(..., description="Build option name")
    components: Dict[str, Component] = Field(..., description="Selected components by category")
    total_cost: float = Field(..., description="Total build cost")
    total_weight: float = Field(..., description="Total build weight in grams")
    performance_scores: Dict[str, float] = Field(..., description="Performance scores")
    reasoning: Dict[str, str] = Field(..., description="Component selection reasoning")
    undocumented_compatibility: List[Tuple[str, str]] = Field(
        default_factory=list, 
        description="Component pairs using undocumented compatibility"
    )
    suitability_score: float = Field(..., description="Overall suitability score for user requirements")
    pros: List[str] = Field(default_factory=list, description="Advantages of this build")
    cons: List[str] = Field(default_factory=list, description="Disadvantages of this build")


class SpecificationSynthesizerOutput(ToolOutput):
    """Output schema for specification synthesis."""
    primary_specification: BikeSpecification = Field(..., description="Primary recommended bike specification")
    alternative_builds: List[BuildOption] = Field(default_factory=list, description="Alternative build options")
    cost_analysis: Dict[str, Any] = Field(..., description="Detailed cost breakdown and analysis")
    weight_analysis: Dict[str, Any] = Field(..., description="Weight distribution and analysis")
    performance_analysis: Dict[str, Any] = Field(..., description="Performance characteristics analysis")
    compatibility_warnings: List[str] = Field(default_factory=list, description="Compatibility warnings")
    recommendations: List[str] = Field(default_factory=list, description="Additional recommendations")
    synthesis_summary: str = Field(..., description="Executive summary of the specification")


class SpecificationSynthesizerTool(BaseTool[SpecificationSynthesizerInput, SpecificationSynthesizerOutput]):
    """Tool for synthesizing complete bike specifications with detailed reasoning."""
    
    @property
    def name(self) -> str:
        return "specification_synthesizer"
    
    @property
    def description(self) -> str:
        return "Synthesizes complete bike specifications with cost analysis, reasoning, and multiple build options"
    
    def validate_input(self, input_data: Dict[str, Any]) -> SpecificationSynthesizerInput:
        """Validate and parse input data."""
        return SpecificationSynthesizerInput(**input_data)
    
    async def execute(self, input_data: SpecificationSynthesizerInput) -> SpecificationSynthesizerOutput:
        """Execute specification synthesis."""
        
        # Extract key information from inputs
        rider_category = input_data.rider_profile.get("category")
        budget = input_data.requirements.get("budget")
        priorities = input_data.requirements.get("priorities", {})
        optimization_results = input_data.optimization_results
        
        # Generate primary specification
        primary_spec = self._create_primary_specification(
            input_data.rider_profile,
            input_data.requirements,
            input_data.calculations,
            optimization_results
        )
        
        # Generate alternative build options
        alternative_builds = self._generate_alternative_builds(
            input_data.rider_profile,
            input_data.requirements,
            optimization_results,
            budget
        )
        
        # Perform cost analysis
        cost_analysis = self._analyze_costs(
            primary_spec,
            alternative_builds,
            budget
        )
        
        # Perform weight analysis
        weight_analysis = self._analyze_weight(
            primary_spec,
            alternative_builds,
            rider_category
        )
        
        # Perform performance analysis
        performance_analysis = self._analyze_performance(
            primary_spec,
            input_data.calculations,
            rider_category,
            priorities
        )
        
        # Generate compatibility warnings
        compatibility_warnings = self._generate_compatibility_warnings(
            primary_spec,
            input_data.compatibility_results
        )
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            primary_spec,
            input_data.rider_profile,
            input_data.requirements,
            cost_analysis,
            weight_analysis
        )
        
        # Create synthesis summary
        synthesis_summary = self._create_synthesis_summary(
            primary_spec,
            rider_category,
            cost_analysis,
            weight_analysis,
            performance_analysis
        )
        
        return SpecificationSynthesizerOutput(
            primary_specification=primary_spec,
            alternative_builds=alternative_builds,
            cost_analysis=cost_analysis,
            weight_analysis=weight_analysis,
            performance_analysis=performance_analysis,
            compatibility_warnings=compatibility_warnings,
            recommendations=recommendations,
            synthesis_summary=synthesis_summary
        )
    
    def _create_primary_specification(
        self,
        rider_profile: Dict[str, Any],
        requirements: Dict[str, Any],
        calculations: Dict[str, Any],
        optimization_results: Dict[str, Any]
    ) -> BikeSpecification:
        """Create the primary bike specification from optimization results."""
        
        # Extract recommended components from optimization results
        recommended_components = optimization_results.get("recommended_components", [])
        
        # Create component dictionary
        components = {}
        component_reasoning = {}
        
        # Map optimization results to BikeSpecification components
        for comp_data in recommended_components:
            if isinstance(comp_data, dict):
                component = Component(**comp_data)
                category_name = component.category.value
                
                # Map to BikeSpecification field names
                field_mapping = {
                    "frame": "frame",
                    "chainring": "chainring", 
                    "cassette": "cassette",
                    "chain": "chain",
                    "derailleur": "derailleur",
                    "wheels": "wheels",
                    "tires": "tires",
                    "brakes": "brakes"
                }
                
                if category_name in field_mapping:
                    components[field_mapping[category_name]] = component
                    component_reasoning[field_mapping[category_name]] = self._generate_component_reasoning(
                        component, rider_profile, requirements
                    )
        
        # Fill in missing components with defaults if needed
        self._fill_missing_components(components, component_reasoning)
        
        # Calculate totals
        total_cost = optimization_results.get("total_cost", 0.0)
        total_weight = optimization_results.get("total_weight", 0.0)
        
        # Get gear ratios and cadence table
        gear_ratios = calculations.get("gear_ratios", [])
        cadence_table = calculations.get("cadence_table", {})
        
        # Get performance scores
        performance_scores = optimization_results.get("performance_scores", {})
        
        # Create BikeSpecification
        spec = BikeSpecification(
            frame=components["frame"],
            chainring=components["chainring"],
            cassette=components["cassette"],
            chain=components["chain"],
            derailleur=components["derailleur"],
            wheels=components["wheels"],
            tires=components["tires"],
            brakes=components["brakes"],
            total_weight=total_weight,
            total_cost=total_cost,
            gear_ratios=gear_ratios,
            cadence_table=cadence_table,
            reasoning=component_reasoning,
            performance_scores=performance_scores
        )
        
        # Recalculate totals from actual components to ensure accuracy
        spec.calculate_totals()
        
        return spec
    
    def _fill_missing_components(self, components: Dict[str, Component], reasoning: Dict[str, str]) -> None:
        """Fill in any missing components with reasonable defaults."""
        
        default_components = {
            "frame": Component(
                id="default_frame",
                name="Aluminum Road Frame",
                manufacturer="Generic",
                category=ComponentCategory.FRAME,
                specifications={"material": "aluminum", "geometry": "endurance"},
                weight=1500.0,
                price=400.0,
                efficiency_rating=0.7,
                power_rating=300
            ),
            "chainring": Component(
                id="default_chainring",
                name="50T Chainring",
                manufacturer="Generic",
                category=ComponentCategory.CHAINRING,
                specifications={"teeth": 50, "bcd": 110},
                weight=120.0,
                price=80.0,
                efficiency_rating=0.8,
                power_rating=400
            ),
            "cassette": Component(
                id="default_cassette",
                name="11-28T Cassette",
                manufacturer="Generic",
                category=ComponentCategory.CASSETTE,
                specifications={"cogs": [11, 12, 13, 14, 15, 16, 17, 19, 21, 24, 28], "speeds": 11},
                weight=250.0,
                price=120.0,
                efficiency_rating=0.85,
                power_rating=350
            ),
            "chain": Component(
                id="default_chain",
                name="11-Speed Chain",
                manufacturer="Generic",
                category=ComponentCategory.CHAIN,
                specifications={"speeds": 11, "links": 116},
                weight=250.0,
                price=40.0,
                efficiency_rating=0.9,
                power_rating=400
            ),
            "derailleur": Component(
                id="default_derailleur",
                name="Road Rear Derailleur",
                manufacturer="Generic",
                category=ComponentCategory.DERAILLEUR,
                specifications={"max_cog": 28, "cage": "short"},
                weight=200.0,
                price=150.0,
                efficiency_rating=0.8,
                power_rating=350
            ),
            "wheels": Component(
                id="default_wheels",
                name="Aluminum Clincher Wheelset",
                manufacturer="Generic",
                category=ComponentCategory.WHEELS,
                specifications={"rim_depth": 30, "width": 25, "type": "clincher"},
                weight=1800.0,
                price=300.0,
                efficiency_rating=0.75,
                power_rating=300
            ),
            "tires": Component(
                id="default_tires",
                name="25mm Road Tires",
                manufacturer="Generic",
                category=ComponentCategory.TIRES,
                specifications={"width": 25, "tread": "slick", "compound": "dual"},
                weight=240.0,
                price=60.0,
                efficiency_rating=0.8,
                power_rating=250
            ),
            "brakes": Component(
                id="default_brakes",
                name="Rim Brakes",
                manufacturer="Generic",
                category=ComponentCategory.BRAKES,
                specifications={"type": "rim", "material": "aluminum"},
                weight=300.0,
                price=100.0,
                efficiency_rating=0.7,
                power_rating=200
            )
        }
        
        for component_name, default_component in default_components.items():
            if component_name not in components:
                components[component_name] = default_component
                reasoning[component_name] = f"Default {component_name} selected due to missing optimization data"
    
    def _generate_component_reasoning(
        self,
        component: Component,
        rider_profile: Dict[str, Any],
        requirements: Dict[str, Any]
    ) -> str:
        """Generate reasoning for why a component was selected."""
        
        reasons = []
        rider_category = rider_profile.get("category")
        budget = requirements.get("budget")
        priorities = requirements.get("priorities", {})
        
        # Category-specific reasoning
        if rider_category:
            category_reasons = {
                RiderCategory.SPRINTER: "optimized for power transfer and acceleration",
                RiderCategory.CLIMBER: "lightweight design for climbing performance", 
                RiderCategory.TIME_TRIALLIST: "aerodynamic properties for time trial efficiency",
                RiderCategory.PURSUITER: "balanced power and aerodynamics for track performance",
                RiderCategory.ROULEUR: "versatile design for varied terrain and conditions"
            }
            if rider_category in category_reasons:
                reasons.append(category_reasons[rider_category])
        
        # Performance reasoning
        if component.efficiency_rating and component.efficiency_rating > 0.8:
            reasons.append("high efficiency rating")
        if component.power_rating and component.power_rating > 350:
            reasons.append("excellent power handling")
        
        # Weight reasoning
        if component.weight:
            category_weight_thresholds = {
                ComponentCategory.FRAME: 1200,
                ComponentCategory.WHEELS: 1500,
                ComponentCategory.CHAINRING: 100,
                ComponentCategory.CASSETTE: 200,
                ComponentCategory.CHAIN: 230,
                ComponentCategory.DERAILLEUR: 180
            }
            threshold = category_weight_thresholds.get(component.category, 500)
            if component.weight < threshold:
                reasons.append("lightweight construction")
        
        # Budget reasoning
        if budget and component.price:
            if component.price < budget * 0.1:  # Less than 10% of budget
                reasons.append("cost-effective choice")
            elif component.price > budget * 0.3:  # More than 30% of budget
                reasons.append("premium component investment")
        
        # Priority-based reasoning
        efficiency_priority = priorities.get("efficiency", 0.5)
        power_priority = priorities.get("power", 0.5)
        
        if efficiency_priority > 0.7 and component.efficiency_rating and component.efficiency_rating > 0.75:
            reasons.append("matches efficiency priority")
        if power_priority > 0.7 and component.power_rating and component.power_rating > 300:
            reasons.append("supports power-focused requirements")
        
        if not reasons:
            reasons.append("suitable for requirements")
        
        return f"Selected for {', '.join(reasons)}"
    
    def _generate_alternative_builds(
        self,
        rider_profile: Dict[str, Any],
        requirements: Dict[str, Any],
        optimization_results: Dict[str, Any],
        budget: Optional[float]
    ) -> List[BuildOption]:
        """Generate alternative build options with different priorities."""
        
        alternatives = []
        
        # Budget-focused build (if budget specified)
        if budget:
            budget_build = self._create_budget_build(rider_profile, requirements, budget)
            if budget_build:
                alternatives.append(budget_build)
        
        # Performance-focused build
        performance_build = self._create_performance_build(rider_profile, requirements)
        if performance_build:
            alternatives.append(performance_build)
        
        # Weight-focused build (for climbers or weight-conscious riders)
        weight_build = self._create_weight_focused_build(rider_profile, requirements)
        if weight_build:
            alternatives.append(weight_build)
        
        return alternatives[:3]  # Limit to top 3 alternatives
    
    def _create_budget_build(
        self,
        rider_profile: Dict[str, Any],
        requirements: Dict[str, Any],
        budget: float
    ) -> Optional[BuildOption]:
        """Create a budget-focused build option."""
        
        # Create budget-optimized components (simplified for now)
        budget_components = self._get_budget_components()
        
        total_cost = sum(comp.price or 0 for comp in budget_components.values())
        total_weight = sum(comp.weight or 0 for comp in budget_components.values())
        
        if total_cost > budget:
            return None  # Can't create budget build within constraints
        
        reasoning = {
            name: f"Budget-optimized {name} providing good value for money"
            for name in budget_components.keys()
        }
        
        return BuildOption(
            name="Budget Build",
            components=budget_components,
            total_cost=total_cost,
            total_weight=total_weight,
            performance_scores={"efficiency": 0.6, "power": 0.6, "value": 0.9},
            reasoning=reasoning,
            suitability_score=0.7,
            pros=["Cost-effective", "Good value for money", "Reliable components"],
            cons=["Lower performance", "Heavier weight", "Basic features"]
        )
    
    def _create_performance_build(
        self,
        rider_profile: Dict[str, Any],
        requirements: Dict[str, Any]
    ) -> Optional[BuildOption]:
        """Create a performance-focused build option."""
        
        # Create performance-optimized components (simplified for now)
        performance_components = self._get_performance_components()
        
        total_cost = sum(comp.price or 0 for comp in performance_components.values())
        total_weight = sum(comp.weight or 0 for comp in performance_components.values())
        
        reasoning = {
            name: f"High-performance {name} optimized for maximum efficiency and power"
            for name in performance_components.keys()
        }
        
        return BuildOption(
            name="Performance Build",
            components=performance_components,
            total_cost=total_cost,
            total_weight=total_weight,
            performance_scores={"efficiency": 0.9, "power": 0.9, "value": 0.5},
            reasoning=reasoning,
            suitability_score=0.9,
            pros=["Maximum performance", "Latest technology", "Race-ready"],
            cons=["High cost", "May exceed budget", "Requires maintenance"]
        )
    
    def _create_weight_focused_build(
        self,
        rider_profile: Dict[str, Any],
        requirements: Dict[str, Any]
    ) -> Optional[BuildOption]:
        """Create a weight-focused build option."""
        
        # Create weight-optimized components (simplified for now)
        weight_components = self._get_lightweight_components()
        
        total_cost = sum(comp.price or 0 for comp in weight_components.values())
        total_weight = sum(comp.weight or 0 for comp in weight_components.values())
        
        reasoning = {
            name: f"Lightweight {name} optimized for minimal weight"
            for name in weight_components.keys()
        }
        
        return BuildOption(
            name="Lightweight Build",
            components=weight_components,
            total_cost=total_cost,
            total_weight=total_weight,
            performance_scores={"efficiency": 0.8, "power": 0.7, "weight": 0.95},
            reasoning=reasoning,
            suitability_score=0.8,
            pros=["Minimal weight", "Excellent climbing", "Responsive handling"],
            cons=["Premium pricing", "May sacrifice durability", "Specialized use"]
        )
    
    def _get_budget_components(self) -> Dict[str, Component]:
        """Get budget-optimized component set."""
        return {
            "frame": Component(
                id="budget_frame", name="Entry-Level Aluminum Frame", manufacturer="Budget Brand",
                category=ComponentCategory.FRAME, weight=1800.0, price=250.0,
                efficiency_rating=0.6, power_rating=250
            ),
            "chainring": Component(
                id="budget_chainring", name="Basic 50T Chainring", manufacturer="Budget Brand",
                category=ComponentCategory.CHAINRING, weight=150.0, price=50.0,
                efficiency_rating=0.7, power_rating=300
            ),
            "cassette": Component(
                id="budget_cassette", name="Basic 11-28T Cassette", manufacturer="Budget Brand",
                category=ComponentCategory.CASSETTE, weight=300.0, price=80.0,
                efficiency_rating=0.75, power_rating=300
            ),
            "chain": Component(
                id="budget_chain", name="Basic Chain", manufacturer="Budget Brand",
                category=ComponentCategory.CHAIN, weight=280.0, price=25.0,
                efficiency_rating=0.8, power_rating=350
            ),
            "derailleur": Component(
                id="budget_derailleur", name="Basic Derailleur", manufacturer="Budget Brand",
                category=ComponentCategory.DERAILLEUR, weight=250.0, price=100.0,
                efficiency_rating=0.7, power_rating=300
            ),
            "wheels": Component(
                id="budget_wheels", name="Basic Wheelset", manufacturer="Budget Brand",
                category=ComponentCategory.WHEELS, weight=2200.0, price=200.0,
                efficiency_rating=0.65, power_rating=250
            ),
            "tires": Component(
                id="budget_tires", name="Basic Tires", manufacturer="Budget Brand",
                category=ComponentCategory.TIRES, weight=280.0, price=40.0,
                efficiency_rating=0.7, power_rating=200
            ),
            "brakes": Component(
                id="budget_brakes", name="Basic Brakes", manufacturer="Budget Brand",
                category=ComponentCategory.BRAKES, weight=350.0, price=70.0,
                efficiency_rating=0.6, power_rating=180
            )
        }
    
    def _get_performance_components(self) -> Dict[str, Component]:
        """Get performance-optimized component set."""
        return {
            "frame": Component(
                id="perf_frame", name="Carbon Aero Frame", manufacturer="Premium Brand",
                category=ComponentCategory.FRAME, weight=1000.0, price=2000.0,
                efficiency_rating=0.95, power_rating=500
            ),
            "chainring": Component(
                id="perf_chainring", name="Carbon 52T Chainring", manufacturer="Premium Brand",
                category=ComponentCategory.CHAINRING, weight=80.0, price=200.0,
                efficiency_rating=0.95, power_rating=500
            ),
            "cassette": Component(
                id="perf_cassette", name="Titanium 11-28T Cassette", manufacturer="Premium Brand",
                category=ComponentCategory.CASSETTE, weight=180.0, price=300.0,
                efficiency_rating=0.95, power_rating=450
            ),
            "chain": Component(
                id="perf_chain", name="Premium Chain", manufacturer="Premium Brand",
                category=ComponentCategory.CHAIN, weight=220.0, price=80.0,
                efficiency_rating=0.95, power_rating=500
            ),
            "derailleur": Component(
                id="perf_derailleur", name="Electronic Derailleur", manufacturer="Premium Brand",
                category=ComponentCategory.DERAILLEUR, weight=150.0, price=400.0,
                efficiency_rating=0.95, power_rating=450
            ),
            "wheels": Component(
                id="perf_wheels", name="Carbon Aero Wheelset", manufacturer="Premium Brand",
                category=ComponentCategory.WHEELS, weight=1300.0, price=1500.0,
                efficiency_rating=0.95, power_rating=400
            ),
            "tires": Component(
                id="perf_tires", name="Racing Tires", manufacturer="Premium Brand",
                category=ComponentCategory.TIRES, weight=200.0, price=100.0,
                efficiency_rating=0.9, power_rating=300
            ),
            "brakes": Component(
                id="perf_brakes", name="Carbon Brakes", manufacturer="Premium Brand",
                category=ComponentCategory.BRAKES, weight=200.0, price=300.0,
                efficiency_rating=0.9, power_rating=350
            )
        }
    
    def _get_lightweight_components(self) -> Dict[str, Component]:
        """Get weight-optimized component set."""
        return {
            "frame": Component(
                id="light_frame", name="Ultra-Light Carbon Frame", manufacturer="Lightweight Brand",
                category=ComponentCategory.FRAME, weight=800.0, price=3000.0,
                efficiency_rating=0.9, power_rating=400
            ),
            "chainring": Component(
                id="light_chainring", name="Titanium 50T Chainring", manufacturer="Lightweight Brand",
                category=ComponentCategory.CHAINRING, weight=60.0, price=300.0,
                efficiency_rating=0.9, power_rating=450
            ),
            "cassette": Component(
                id="light_cassette", name="Titanium 11-25T Cassette", manufacturer="Lightweight Brand",
                category=ComponentCategory.CASSETTE, weight=150.0, price=400.0,
                efficiency_rating=0.9, power_rating=400
            ),
            "chain": Component(
                id="light_chain", name="Lightweight Chain", manufacturer="Lightweight Brand",
                category=ComponentCategory.CHAIN, weight=200.0, price=100.0,
                efficiency_rating=0.9, power_rating=450
            ),
            "derailleur": Component(
                id="light_derailleur", name="Carbon Derailleur", manufacturer="Lightweight Brand",
                category=ComponentCategory.DERAILLEUR, weight=120.0, price=500.0,
                efficiency_rating=0.9, power_rating=400
            ),
            "wheels": Component(
                id="light_wheels", name="Ultra-Light Wheelset", manufacturer="Lightweight Brand",
                category=ComponentCategory.WHEELS, weight=1100.0, price=2000.0,
                efficiency_rating=0.85, power_rating=350
            ),
            "tires": Component(
                id="light_tires", name="Lightweight Tires", manufacturer="Lightweight Brand",
                category=ComponentCategory.TIRES, weight=180.0, price=120.0,
                efficiency_rating=0.85, power_rating=280
            ),
            "brakes": Component(
                id="light_brakes", name="Lightweight Brakes", manufacturer="Lightweight Brand",
                category=ComponentCategory.BRAKES, weight=180.0, price=400.0,
                efficiency_rating=0.85, power_rating=300
            )
        }
    
    def _analyze_costs(
        self,
        primary_spec: BikeSpecification,
        alternative_builds: List[BuildOption],
        budget: Optional[float]
    ) -> Dict[str, Any]:
        """Analyze costs across all build options."""
        
        cost_breakdown = {}
        
        # Primary specification cost breakdown
        primary_breakdown = {
            "frame": primary_spec.frame.price or 0,
            "chainring": primary_spec.chainring.price or 0,
            "cassette": primary_spec.cassette.price or 0,
            "chain": primary_spec.chain.price or 0,
            "derailleur": primary_spec.derailleur.price or 0,
            "wheels": primary_spec.wheels.price or 0,
            "tires": primary_spec.tires.price or 0,
            "brakes": primary_spec.brakes.price or 0
        }
        
        cost_analysis = {
            "primary_total": primary_spec.total_cost,
            "primary_breakdown": primary_breakdown,
            "budget": budget,
            "budget_utilization": (primary_spec.total_cost / budget * 100) if budget else None,
            "budget_exceeded": (primary_spec.total_cost > budget) if budget else False,
            "alternative_costs": [build.total_cost for build in alternative_builds],
            "cost_range": {
                "min": min([primary_spec.total_cost] + [build.total_cost for build in alternative_builds]),
                "max": max([primary_spec.total_cost] + [build.total_cost for build in alternative_builds])
            },
            "highest_cost_components": sorted(
                primary_breakdown.items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:3]
        }
        
        return cost_analysis
    
    def _analyze_weight(
        self,
        primary_spec: BikeSpecification,
        alternative_builds: List[BuildOption],
        rider_category: Optional[str]
    ) -> Dict[str, Any]:
        """Analyze weight distribution across build options."""
        
        # Primary specification weight breakdown
        primary_breakdown = {
            "frame": primary_spec.frame.weight or 0,
            "chainring": primary_spec.chainring.weight or 0,
            "cassette": primary_spec.cassette.weight or 0,
            "chain": primary_spec.chain.weight or 0,
            "derailleur": primary_spec.derailleur.weight or 0,
            "wheels": primary_spec.wheels.weight or 0,
            "tires": primary_spec.tires.weight or 0,
            "brakes": primary_spec.brakes.weight or 0
        }
        
        # Weight targets by rider category
        weight_targets = {
            RiderCategory.CLIMBER: 7000,  # 7kg target for climbers
            RiderCategory.TIME_TRIALLIST: 8000,  # 8kg for TT (aero over weight)
            RiderCategory.SPRINTER: 8500,  # 8.5kg for sprinters (power over weight)
            RiderCategory.PURSUITER: 8000,  # 8kg for track
            RiderCategory.ROULEUR: 8200   # 8.2kg for all-rounders
        }
        
        target_weight = weight_targets.get(rider_category, 8000) if rider_category else 8000
        
        weight_analysis = {
            "primary_total": primary_spec.total_weight,
            "primary_breakdown": primary_breakdown,
            "target_weight": target_weight,
            "weight_vs_target": primary_spec.total_weight - target_weight,
            "alternative_weights": [build.total_weight for build in alternative_builds],
            "weight_range": {
                "min": min([primary_spec.total_weight] + [build.total_weight for build in alternative_builds]),
                "max": max([primary_spec.total_weight] + [build.total_weight for build in alternative_builds])
            },
            "heaviest_components": sorted(
                primary_breakdown.items(),
                key=lambda x: x[1],
                reverse=True
            )[:3],
            "weight_category": self._categorize_weight(primary_spec.total_weight)
        }
        
        return weight_analysis
    
    def _categorize_weight(self, weight: float) -> str:
        """Categorize bike weight."""
        if weight < 6500:
            return "Ultra-lightweight"
        elif weight < 7500:
            return "Lightweight"
        elif weight < 8500:
            return "Standard"
        elif weight < 9500:
            return "Heavy"
        else:
            return "Very Heavy"
    
    def _analyze_performance(
        self,
        primary_spec: BikeSpecification,
        calculations: Dict[str, Any],
        rider_category: Optional[str],
        priorities: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze performance characteristics of the specification."""
        
        # Calculate overall performance scores
        efficiency_score = sum([
            primary_spec.frame.efficiency_rating or 0.5,
            primary_spec.chainring.efficiency_rating or 0.5,
            primary_spec.cassette.efficiency_rating or 0.5,
            primary_spec.chain.efficiency_rating or 0.5,
            primary_spec.derailleur.efficiency_rating or 0.5,
            primary_spec.wheels.efficiency_rating or 0.5,
            primary_spec.tires.efficiency_rating or 0.5
        ]) / 7
        
        power_score = sum([
            (primary_spec.frame.power_rating or 250) / 500,
            (primary_spec.chainring.power_rating or 250) / 500,
            (primary_spec.cassette.power_rating or 250) / 500,
            (primary_spec.chain.power_rating or 250) / 500,
            (primary_spec.derailleur.power_rating or 250) / 500,
            (primary_spec.wheels.power_rating or 250) / 500
        ]) / 6
        
        # Analyze gearing performance
        gear_ratios = calculations.get("gear_ratios", [])
        gearing_analysis = {
            "gear_range": max(gear_ratios) - min(gear_ratios) if gear_ratios else 0,
            "climbing_gear": min(gear_ratios) if gear_ratios else 0,
            "top_gear": max(gear_ratios) if gear_ratios else 0,
            "gear_steps": len(gear_ratios) if gear_ratios else 0
        }
        
        # Category-specific performance assessment
        category_fit_score = self._assess_category_fit(primary_spec, rider_category)
        
        performance_analysis = {
            "overall_efficiency": efficiency_score,
            "overall_power": power_score,
            "category_fit": category_fit_score,
            "gearing_analysis": gearing_analysis,
            "strengths": self._identify_strengths(primary_spec, efficiency_score, power_score),
            "weaknesses": self._identify_weaknesses(primary_spec, efficiency_score, power_score),
            "performance_rating": self._calculate_performance_rating(
                efficiency_score, power_score, category_fit_score
            )
        }
        
        return performance_analysis
    
    def _assess_category_fit(self, spec: BikeSpecification, rider_category: Optional[str]) -> float:
        """Assess how well the specification fits the rider category."""
        if not rider_category:
            return 0.7  # Default neutral score
        
        # Category-specific assessment criteria
        if rider_category == RiderCategory.CLIMBER:
            # Prioritize weight and gearing
            weight_score = max(0, (9000 - spec.total_weight) / 2000)  # Better score for lighter bikes
            return min(1.0, weight_score)
        
        elif rider_category == RiderCategory.SPRINTER:
            # Prioritize power transfer and stiffness
            power_score = (spec.frame.power_rating or 250) / 500
            return min(1.0, power_score)
        
        elif rider_category == RiderCategory.TIME_TRIALLIST:
            # Prioritize aerodynamics
            aero_score = spec.wheels.specifications.get("aerodynamics", 0.5)
            return aero_score
        
        else:
            # Balanced assessment for other categories
            return 0.75
    
    def _identify_strengths(self, spec: BikeSpecification, efficiency: float, power: float) -> List[str]:
        """Identify specification strengths."""
        strengths = []
        
        if efficiency > 0.8:
            strengths.append("High efficiency components")
        if power > 0.8:
            strengths.append("Excellent power transfer")
        if spec.total_weight < 7500:
            strengths.append("Lightweight construction")
        if len(spec.gear_ratios) > 10:
            strengths.append("Wide gear range")
        
        return strengths or ["Balanced performance"]
    
    def _identify_weaknesses(self, spec: BikeSpecification, efficiency: float, power: float) -> List[str]:
        """Identify specification weaknesses."""
        weaknesses = []
        
        if efficiency < 0.6:
            weaknesses.append("Lower efficiency components")
        if power < 0.6:
            weaknesses.append("Limited power handling")
        if spec.total_weight > 9000:
            weaknesses.append("Heavy weight")
        if spec.total_cost > 5000:
            weaknesses.append("High cost")
        
        return weaknesses
    
    def _calculate_performance_rating(self, efficiency: float, power: float, category_fit: float) -> str:
        """Calculate overall performance rating."""
        overall_score = (efficiency + power + category_fit) / 3
        
        if overall_score >= 0.9:
            return "Excellent"
        elif overall_score >= 0.8:
            return "Very Good"
        elif overall_score >= 0.7:
            return "Good"
        elif overall_score >= 0.6:
            return "Fair"
        else:
            return "Needs Improvement"
    
    def _generate_compatibility_warnings(
        self,
        spec: BikeSpecification,
        compatibility_results: Optional[Dict[str, Any]]
    ) -> List[str]:
        """Generate compatibility warnings for the specification."""
        warnings = []
        
        # Check for undocumented compatibility usage
        if spec.undocumented_compatibility_used:
            for comp_a, comp_b in spec.undocumented_compatibility_used:
                warnings.append(
                    f"Using undocumented compatibility between {comp_a} and {comp_b}. "
                    "This combination is not officially supported but has been reported to work."
                )
        
        # Check for potential compatibility issues
        if compatibility_results:
            issues = compatibility_results.get("potential_issues", [])
            for issue in issues:
                warnings.append(f"Potential compatibility concern: {issue}")
        
        return warnings
    
    def _generate_recommendations(
        self,
        spec: BikeSpecification,
        rider_profile: Dict[str, Any],
        requirements: Dict[str, Any],
        cost_analysis: Dict[str, Any],
        weight_analysis: Dict[str, Any]
    ) -> List[str]:
        """Generate additional recommendations for the user."""
        recommendations = []
        
        # Budget recommendations
        budget = requirements.get("budget")
        if budget and cost_analysis.get("budget_exceeded"):
            recommendations.append(
                f"Consider the budget build option to stay within ${budget:.0f} budget"
            )
        
        # Weight recommendations
        rider_category = rider_profile.get("category")
        if rider_category == RiderCategory.CLIMBER and spec.total_weight > 8000:
            recommendations.append(
                "Consider the lightweight build option for better climbing performance"
            )
        
        # Performance recommendations
        priorities = requirements.get("priorities", {})
        if priorities.get("efficiency", 0) > 0.8:
            recommendations.append(
                "Focus on aerodynamic accessories like aero bars and deep-section wheels"
            )
        
        # Maintenance recommendations
        recommendations.append(
            "Regular maintenance of drivetrain components will ensure optimal performance"
        )
        
        # Upgrade path recommendations
        if cost_analysis.get("primary_total", 0) < (budget or 10000) * 0.8:
            recommendations.append(
                "Consider upgrading wheels first for the biggest performance improvement"
            )
        
        return recommendations
    
    def _create_synthesis_summary(
        self,
        spec: BikeSpecification,
        rider_category: Optional[str],
        cost_analysis: Dict[str, Any],
        weight_analysis: Dict[str, Any],
        performance_analysis: Dict[str, Any]
    ) -> str:
        """Create an executive summary of the specification."""
        
        summary_parts = []
        
        # Category and suitability
        if rider_category:
            summary_parts.append(f"Optimized for {rider_category} with {performance_analysis['category_fit']:.1%} category fit")
        
        # Cost summary
        total_cost = cost_analysis["primary_total"]
        budget = cost_analysis.get("budget")
        if budget:
            if cost_analysis.get("budget_exceeded"):
                summary_parts.append(f"${total_cost:.0f} total cost (${total_cost - budget:.0f} over budget)")
            else:
                utilization = cost_analysis.get("budget_utilization", 0)
                summary_parts.append(f"${total_cost:.0f} total cost ({utilization:.0f}% of budget)")
        else:
            summary_parts.append(f"${total_cost:.0f} total cost")
        
        # Weight summary
        total_weight = weight_analysis["primary_total"]
        weight_category = weight_analysis["weight_category"]
        summary_parts.append(f"{total_weight:.0f}g total weight ({weight_category.lower()})")
        
        # Performance summary
        performance_rating = performance_analysis["performance_rating"]
        summary_parts.append(f"{performance_rating.lower()} overall performance rating")
        
        # Key strengths
        strengths = performance_analysis.get("strengths", [])
        if strengths:
            summary_parts.append(f"Key strengths: {', '.join(strengths[:2]).lower()}")
        
        return ". ".join(summary_parts) + "."


# Create a singleton instance for easy access
specification_synthesizer_tool = SpecificationSynthesizerTool()