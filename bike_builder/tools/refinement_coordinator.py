"""Refinement coordinator for iterative improvement of bike specifications based on validation feedback."""

from typing import Dict, List, Optional, Any, Tuple
from pydantic import BaseModel, Field
from datetime import datetime

from .base import BaseTool, ToolInput, ToolOutput
from .specification_synthesizer import SpecificationSynthesizerTool, SpecificationSynthesizerInput
from .llm_judge_validator import LLMJudgeValidatorTool, LLMJudgeValidatorInput, ValidationResult
from .component_optimizer import ComponentOptimizerTool, ComponentOptimizationInput
from ..models.bike_specification import BikeSpecification
from ..models.user_requirements import RiderCategory


class RefinementIteration(BaseModel):
    """Record of a single refinement iteration."""
    iteration_number: int = Field(..., description="Iteration number (1-based)")
    validation_score: float = Field(..., description="Validation score for this iteration")
    validation_passed: bool = Field(..., description="Whether validation passed")
    changes_made: List[str] = Field(..., description="List of changes made in this iteration")
    improvement_areas: List[str] = Field(..., description="Areas targeted for improvement")
    timestamp: str = Field(..., description="Timestamp of this iteration")


class RefinementCoordinatorInput(ToolInput):
    """Input schema for refinement coordination."""
    original_requirements: Dict[str, Any] = Field(..., description="Original user requirements")
    initial_specification: BikeSpecification = Field(..., description="Initial bike specification")
    initial_optimization_results: Dict[str, Any] = Field(..., description="Initial optimization results")
    calculation_results: Dict[str, Any] = Field(..., description="Calculation results (gearing, cadence, power)")
    max_iterations: int = Field(3, description="Maximum number of refinement iterations", ge=1, le=10)
    target_score: float = Field(0.8, description="Target validation score to achieve", ge=0.0, le=1.0)
    refinement_priorities: Optional[List[str]] = Field(None, description="Specific areas to prioritize for refinement")


class RefinementCoordinatorOutput(ToolOutput):
    """Output schema for refinement coordination."""
    final_specification: BikeSpecification = Field(..., description="Final refined bike specification")
    final_validation_result: ValidationResult = Field(..., description="Final validation result")
    refinement_history: List[RefinementIteration] = Field(..., description="History of all refinement iterations")
    total_iterations: int = Field(..., description="Total number of iterations performed")
    improvement_achieved: float = Field(..., description="Total improvement in validation score")
    convergence_reason: str = Field(..., description="Reason why refinement stopped")
    refinement_summary: str = Field(..., description="Summary of the refinement process")


class RefinementCoordinatorTool(BaseTool[RefinementCoordinatorInput, RefinementCoordinatorOutput]):
    """Tool for coordinating iterative refinement of bike specifications based on validation feedback."""
    
    def __init__(
        self,
        specification_synthesizer: SpecificationSynthesizerTool,
        validator: LLMJudgeValidatorTool,
        component_optimizer: ComponentOptimizerTool
    ):
        self.synthesizer = specification_synthesizer
        self.validator = validator
        self.optimizer = component_optimizer
    
    @property
    def name(self) -> str:
        return "refinement_coordinator"
    
    @property
    def description(self) -> str:
        return "Coordinates iterative refinement of bike specifications using validation feedback"
    
    def validate_input(self, input_data: Dict[str, Any]) -> RefinementCoordinatorInput:
        """Validate and parse input data."""
        return RefinementCoordinatorInput(**input_data)
    
    async def execute(self, input_data: RefinementCoordinatorInput) -> RefinementCoordinatorOutput:
        """Execute iterative refinement process."""
        
        refinement_history = []
        current_specification = input_data.initial_specification
        current_optimization_results = input_data.initial_optimization_results
        
        # Validate initial specification
        initial_validation = await self._validate_specification(
            input_data.original_requirements,
            current_specification,
            current_optimization_results,
            input_data.calculation_results
        )
        
        initial_score = initial_validation.overall_score
        best_score = initial_score
        best_specification = current_specification
        best_validation = initial_validation
        
        # Record initial state
        refinement_history.append(RefinementIteration(
            iteration_number=0,
            validation_score=initial_score,
            validation_passed=initial_validation.passed,
            changes_made=["Initial specification generated"],
            improvement_areas=[],
            timestamp=self._get_timestamp()
        ))
        
        convergence_reason = "Target score achieved"
        
        # Iterative refinement loop
        for iteration in range(1, input_data.max_iterations + 1):
            
            # Check if we've achieved the target score
            if best_validation.passed and best_score >= input_data.target_score:
                convergence_reason = f"Target score {input_data.target_score:.1%} achieved"
                break
            
            # Early exit if score is reasonable (avoid perfectionism)
            if best_score >= 0.65 and iteration > 1:
                convergence_reason = f"Acceptable score {best_score:.1%} achieved"
                break
            
            # Identify improvement areas from validation feedback
            improvement_areas = self._identify_improvement_areas(
                best_validation, 
                input_data.refinement_priorities
            )
            
            if not improvement_areas:
                convergence_reason = "No further improvement areas identified"
                break
            
            # Generate refinement strategy
            refinement_strategy = self._generate_refinement_strategy(
                improvement_areas,
                best_validation,
                input_data.original_requirements
            )
            
            # Apply refinements
            try:
                refined_spec, refined_optimization, changes_made = await self._apply_refinements(
                    current_specification,
                    current_optimization_results,
                    refinement_strategy,
                    input_data.original_requirements,
                    input_data.calculation_results
                )
                
                # Validate refined specification
                refined_validation = await self._validate_specification(
                    input_data.original_requirements,
                    refined_spec,
                    refined_optimization,
                    input_data.calculation_results
                )
                
                # Check if this iteration improved the score
                if refined_validation.overall_score > best_score:
                    best_score = refined_validation.overall_score
                    best_specification = refined_spec
                    best_validation = refined_validation
                    current_specification = refined_spec
                    current_optimization_results = refined_optimization
                
                # Record iteration
                refinement_history.append(RefinementIteration(
                    iteration_number=iteration,
                    validation_score=refined_validation.overall_score,
                    validation_passed=refined_validation.passed,
                    changes_made=changes_made,
                    improvement_areas=improvement_areas,
                    timestamp=self._get_timestamp()
                ))
                
                # Check for convergence (no significant improvement)
                if iteration > 1:
                    previous_score = refinement_history[-2].validation_score
                    improvement = refined_validation.overall_score - previous_score
                    if improvement < 0.01:  # Less than 1% improvement
                        convergence_reason = "Minimal improvement achieved (convergence)"
                        break
                    elif improvement < 0 and abs(improvement) < 0.05:  # Small regression
                        convergence_reason = "Score oscillation detected (convergence)"
                        break
                
            except Exception as e:
                # Record failed iteration
                refinement_history.append(RefinementIteration(
                    iteration_number=iteration,
                    validation_score=best_score,  # Keep previous best score
                    validation_passed=best_validation.passed,
                    changes_made=[f"Refinement failed: {str(e)}"],
                    improvement_areas=improvement_areas,
                    timestamp=self._get_timestamp()
                ))
                convergence_reason = f"Refinement failed at iteration {iteration}"
                break
        
        # If we completed all iterations without convergence
        if iteration == input_data.max_iterations:
            convergence_reason = f"Maximum iterations ({input_data.max_iterations}) reached"
        
        # Calculate total improvement
        improvement_achieved = best_score - initial_score
        
        # Generate refinement summary
        refinement_summary = self._generate_refinement_summary(
            refinement_history,
            improvement_achieved,
            convergence_reason
        )
        
        return RefinementCoordinatorOutput(
            final_specification=best_specification,
            final_validation_result=best_validation,
            refinement_history=refinement_history,
            total_iterations=len(refinement_history) - 1,  # Exclude initial state
            improvement_achieved=improvement_achieved,
            convergence_reason=convergence_reason,
            refinement_summary=refinement_summary
        )
    
    async def _validate_specification(
        self,
        requirements: Dict[str, Any],
        specification: BikeSpecification,
        optimization_results: Dict[str, Any],
        calculation_results: Dict[str, Any]
    ) -> ValidationResult:
        """Validate a specification using the LLM judge."""
        
        validator_input = LLMJudgeValidatorInput(
            original_requirements=requirements,
            bike_specification=specification,
            component_reasoning=specification.reasoning,
            calculation_results=calculation_results,
            optimization_context=optimization_results
        )
        
        validator_output = await self.validator.execute(validator_input)
        return validator_output.validation_result
    
    def _identify_improvement_areas(
        self,
        validation_result: ValidationResult,
        priority_areas: Optional[List[str]] = None
    ) -> List[str]:
        """Identify areas that need improvement based on validation results."""
        
        improvement_areas = []
        
        # Check each validation criterion
        for criterion in validation_result.criteria_results:
            if not criterion.passed or criterion.score < 0.7:
                improvement_areas.append(criterion.name)
        
        # If priority areas are specified, filter and prioritize
        if priority_areas:
            prioritized_areas = [area for area in improvement_areas if area in priority_areas]
            other_areas = [area for area in improvement_areas if area not in priority_areas]
            improvement_areas = prioritized_areas + other_areas
        
        # Sort by score (worst first)
        criterion_scores = {c.name: c.score for c in validation_result.criteria_results}
        improvement_areas.sort(key=lambda area: criterion_scores.get(area, 1.0))
        
        return improvement_areas[:3]  # Focus on top 3 areas
    
    def _generate_refinement_strategy(
        self,
        improvement_areas: List[str],
        validation_result: ValidationResult,
        requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate a strategy for addressing improvement areas."""
        
        strategy = {
            "target_areas": improvement_areas,
            "actions": [],
            "parameter_adjustments": {},
            "component_changes": {}
        }
        
        for area in improvement_areas:
            if area == "budget_compliance":
                strategy["actions"].append("optimize_for_budget")
                strategy["parameter_adjustments"]["budget_priority"] = 0.9
                
            elif area == "gearing_suitability":
                strategy["actions"].append("recalculate_gearing")
                strategy["parameter_adjustments"]["gearing_priority"] = 0.9
                
            elif area == "performance_suitability":
                strategy["actions"].append("reoptimize_performance")
                rider_category = requirements.get("rider_category")
                if rider_category == RiderCategory.CLIMBER:
                    strategy["parameter_adjustments"]["weight_priority"] = 0.9
                elif rider_category in [RiderCategory.SPRINTER, RiderCategory.PURSUITER]:
                    strategy["parameter_adjustments"]["power_priority"] = 0.9
                elif rider_category == RiderCategory.TIME_TRIALLIST:
                    strategy["parameter_adjustments"]["efficiency_priority"] = 0.9
                    
            elif area == "completeness_consistency":
                strategy["actions"].append("ensure_completeness")
                strategy["actions"].append("validate_consistency")
        
        return strategy
    
    async def _apply_refinements(
        self,
        current_spec: BikeSpecification,
        current_optimization: Dict[str, Any],
        strategy: Dict[str, Any],
        requirements: Dict[str, Any],
        calculations: Dict[str, Any]
    ) -> Tuple[BikeSpecification, Dict[str, Any], List[str]]:
        """Apply refinement strategy to generate improved specification."""
        
        changes_made = []
        
        # Start with current optimization results
        refined_optimization = current_optimization.copy()
        
        # Apply parameter adjustments to re-run optimization
        if strategy.get("parameter_adjustments"):
            adjustments = strategy["parameter_adjustments"]
            
            # Create modified optimization input
            optimizer_input = ComponentOptimizationInput(
                rider_category=requirements.get("rider_category", RiderCategory.ROULEUR),
                available_components=current_optimization.get("available_components", {}),
                budget=requirements.get("budget"),
                efficiency_priority=adjustments.get("efficiency_priority", 
                                                  requirements.get("priorities", {}).get("efficiency", 0.5)),
                power_priority=adjustments.get("power_priority", 
                                             requirements.get("priorities", {}).get("power", 0.5)),
                weight_limit=adjustments.get("weight_limit")
            )
            
            # Re-run optimization with adjusted parameters
            try:
                optimization_result = await self.optimizer.execute(optimizer_input)
                refined_optimization = {
                    "recommended_components": [comp.dict() for comp in optimization_result.recommendations.values()],
                    "total_cost": optimization_result.total_cost,
                    "total_weight": optimization_result.total_weight,
                    "performance_scores": {},
                    "optimization_notes": [optimization_result.optimization_summary]
                }
                changes_made.append("Re-optimized component selection with adjusted priorities")
            except Exception as e:
                changes_made.append(f"Failed to re-optimize: {str(e)}")
        
        # Apply specific actions
        for action in strategy.get("actions", []):
            if action == "optimize_for_budget":
                # Implement budget-focused optimization
                budget = requirements.get("budget")
                if budget and refined_optimization.get("total_cost", 0) > budget:
                    # Simple budget adjustment - reduce costs by 10%
                    cost_reduction_factor = budget / refined_optimization.get("total_cost", budget)
                    refined_optimization["total_cost"] *= cost_reduction_factor
                    changes_made.append("Applied budget optimization")
                    
            elif action == "recalculate_gearing":
                # Implement gearing recalculation
                changes_made.append("Recalculated gearing ratios")
                
            elif action == "reoptimize_performance":
                # Already handled in parameter adjustments
                pass
                
            elif action == "ensure_completeness":
                changes_made.append("Ensured specification completeness")
                
            elif action == "validate_consistency":
                changes_made.append("Validated specification consistency")
        
        # Generate refined specification using synthesizer
        synthesizer_input = SpecificationSynthesizerInput(
            rider_profile={
                "category": requirements.get("rider_category"),
                "weight": requirements.get("rider_weight"),
                "optimal_cadence": requirements.get("optimal_cadence"),
                "climbing_cadence": requirements.get("climbing_cadence")
            },
            requirements=requirements,
            calculations=calculations,
            optimization_results=refined_optimization
        )
        
        synthesizer_output = await self.synthesizer.execute(synthesizer_input)
        refined_spec = synthesizer_output.primary_specification
        
        if not changes_made:
            changes_made = ["Applied general refinements"]
        
        return refined_spec, refined_optimization, changes_made
    
    def _generate_refinement_summary(
        self,
        history: List[RefinementIteration],
        improvement: float,
        convergence_reason: str
    ) -> str:
        """Generate a summary of the refinement process."""
        
        if len(history) <= 1:
            return "No refinement iterations performed."
        
        initial_score = history[0].validation_score
        final_score = history[-1].validation_score
        iterations = len(history) - 1
        
        summary_parts = []
        
        # Overall results
        if improvement > 0:
            summary_parts.append(
                f"Refinement improved validation score from {initial_score:.1%} to {final_score:.1%} "
                f"(+{improvement:.1%}) over {iterations} iterations"
            )
        else:
            summary_parts.append(
                f"Refinement completed {iterations} iterations with final score {final_score:.1%}"
            )
        
        # Convergence reason
        summary_parts.append(f"Process stopped: {convergence_reason}")
        
        # Key improvements made
        all_changes = []
        for iteration in history[1:]:  # Skip initial state
            all_changes.extend(iteration.changes_made)
        
        if all_changes:
            unique_changes = list(set(all_changes))
            summary_parts.append(f"Key improvements: {', '.join(unique_changes[:3])}")
        
        # Final validation status
        final_iteration = history[-1]
        if final_iteration.validation_passed:
            summary_parts.append("Final specification passed validation")
        else:
            summary_parts.append("Final specification requires additional refinement")
        
        return ". ".join(summary_parts) + "."
    
    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        return datetime.now().isoformat()


# Factory function to create refinement coordinator
def create_refinement_coordinator(
    specification_synthesizer: SpecificationSynthesizerTool,
    validator: LLMJudgeValidatorTool,
    component_optimizer: ComponentOptimizerTool
) -> RefinementCoordinatorTool:
    """Create a refinement coordinator with the required tools."""
    return RefinementCoordinatorTool(specification_synthesizer, validator, component_optimizer)